"""
Forecast Trigger Consumer
Consumes ForecastTriggerEvent messages from Kafka and invokes
the forecasting engine (ModelTrainer / ModelRetrainer) in response.
Integrates directly with ml-engine/app/models/forecasting.
"""

import json
import logging
import os
import signal
import sys
import time
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "ml-engine"))

from config import (
    CONSUMER_CONFIG, TOPICS, CONSUMER_GROUPS, DEFAULT_DLQ_POLICY,
    KAFKA_BOOTSTRAP_SERVERS,
)
from utils.pipeline_utils import (
    deserialize_message, extract_payload, serialize_message, build_envelope,
    publish_to_dlq, MESSAGES_CONSUMED, PROCESSING_LATENCY,
    start_metrics_server, PipelineLogger, KAFKA_AVAILABLE,
)
from utils.schemas import ForecastTriggerEvent, ForecastTriggerReason, validate_event

logger = PipelineLogger(__name__)
_log = logging.getLogger(__name__)

if KAFKA_AVAILABLE:
    from kafka import KafkaConsumer, KafkaProducer

# ---------------------------------------------------------------------------
# Lazy import of forecasting engine (graceful if not installed)
# ---------------------------------------------------------------------------
try:
    from app.models.forecasting.model_trainer import ModelTrainer
    from app.models.forecasting.retrainer import ModelRetrainer
    FORECASTING_AVAILABLE = True
except ImportError:
    FORECASTING_AVAILABLE = False
    _log.warning("Forecasting engine not importable – running in simulation mode")


class ForecastTriggerConsumer:
    """
    Kafka consumer that triggers forecast retraining in response to events.

    Responsibilities:
    - Consume from `ecom.forecast.trigger`
    - Validate ForecastTriggerEvent schema
    - Dispatch to the appropriate forecasting action based on trigger reason:
        * ORDER_VOLUME_THRESHOLD → retrain XGBoost / Prophet
        * DRIFT_DETECTED        → retrain + set new production model
        * SCHEDULED             → full model suite retrain
        * MANUAL                → user-specified retrain
    - Publish results to `ecom.forecast.results`
    - Route failures to DLQ
    - Debounce: ignore duplicate triggers within cooldown window
    - Manual offset commits
    """

    COOLDOWN_S: float = 300.0   # 5 minutes between retrains

    def __init__(
        self,
        bootstrap_servers: str = KAFKA_BOOTSTRAP_SERVERS,
        input_topic: str = TOPICS["FORECAST_TRIGGER"],
        output_topic: str = TOPICS["FORECAST_RESULTS"],
        dlq_topic: str = TOPICS["DLQ_FORECAST"],
        consumer_group: str = CONSUMER_GROUPS["FORECAST"],
        model_base_path: Optional[str] = None,
        cooldown_s: float = 300.0,
        enable_metrics: bool = True,
        metrics_port: int = 9097,
    ):
        self.input_topic  = input_topic
        self.output_topic = output_topic
        self.dlq_topic    = dlq_topic
        self.group_id     = consumer_group
        self.cooldown_s   = cooldown_s

        self._consumer: Optional[Any] = None
        self._producer: Optional[Any] = None
        self._running   = False
        self._dlq_pol   = DEFAULT_DLQ_POLICY

        # Forecasting engine
        self._model_base = str(model_base_path or PROJECT_ROOT)
        self._trainer: Optional[Any] = None
        self._retrainer: Optional[Any] = None

        # Debounce: {trigger_reason -> last_retrain_monotonic}
        self._last_retrain: Dict[str, float] = {}

        # Stats
        self._processed   = 0
        self._triggered   = 0
        self._debounced   = 0
        self._failed      = 0
        self._dlq_count   = 0

        if enable_metrics:
            try:
                start_metrics_server(metrics_port)
            except Exception:
                pass

        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT,  self._handle_shutdown)
        _log.info(f"ForecastTriggerConsumer initialised → topic={self.input_topic}")

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        if not KAFKA_AVAILABLE:
            _log.warning("Kafka not available – dry-run mode")
            return False

        cfg = dict(CONSUMER_CONFIG)
        cfg.update({
            "bootstrap_servers": KAFKA_BOOTSTRAP_SERVERS,
            "group_id":          self.group_id,
            "value_deserializer": lambda m: deserialize_message(m),
            "key_deserializer":   lambda k: k.decode("utf-8") if k else None,
        })
        try:
            self._consumer = KafkaConsumer(self.input_topic, **cfg)
            self._producer = KafkaProducer(
                **__import__("config", fromlist=["PRODUCER_CONFIG"]).PRODUCER_CONFIG,
                value_serializer=serialize_message,
                key_serializer=lambda k: k.encode("utf-8") if isinstance(k, str) else k,
            )
            self._running = True
            logger.info("forecast_consumer.connected", topic=self.input_topic)
            return True
        except Exception as exc:
            _log.error(f"Kafka connect failed: {exc}")
            return False

    def _init_forecasting_engine(self):
        """Lazy-init the ML forecasting engine."""
        if not FORECASTING_AVAILABLE:
            return
        try:
            if self._trainer is None:
                self._trainer = ModelTrainer(self._model_base)
                _log.info("ModelTrainer initialised")
            if self._retrainer is None:
                self._retrainer = ModelRetrainer(self._model_base)
                _log.info("ModelRetrainer initialised")
        except Exception as exc:
            _log.error(f"Failed to init forecasting engine: {exc}")

    def close(self):
        self._running = False
        if self._consumer:
            try:
                self._consumer.close()
            except Exception:
                pass
        if self._producer:
            try:
                self._producer.flush(timeout=10)
                self._producer.close()
            except Exception:
                pass
        logger.info(
            "forecast_consumer.closed",
            processed=self._processed, triggered=self._triggered,
            debounced=self._debounced, failed=self._failed,
        )

    def _handle_shutdown(self, signum, frame):
        self.close()
        sys.exit(0)

    # ------------------------------------------------------------------
    # Main consume loop
    # ------------------------------------------------------------------

    def consume(self, max_messages: Optional[int] = None):
        if not self._running and KAFKA_AVAILABLE:
            if not self.connect():
                return

        self._init_forecasting_engine()
        _log.info("Forecast trigger consumer loop started …")
        count = 0
        try:
            if self._consumer:
                for msg in self._consumer:
                    if not self._running:
                        break
                    self._process_message(msg)
                    count += 1
                    if max_messages and count >= max_messages:
                        break
            else:
                _log.info("[DRY-RUN] Simulating forecast trigger consumption")
                self._simulate_trigger()
        except Exception as exc:
            _log.error(f"Consumer loop error: {exc}", exc_info=True)
        finally:
            self.close()

    def _process_message(self, msg):
        t0 = time.perf_counter()
        raw_bytes = None
        try:
            envelope = msg.value if isinstance(msg.value, dict) else deserialize_message(msg.value)
            payload  = extract_payload(envelope)

            # Validate
            result = validate_event(payload, "forecast_trigger")
            if not result.is_valid:
                _log.warning(f"Invalid forecast trigger: {result.errors}")
                MESSAGES_CONSUMED.labels(topic=self.input_topic, status="invalid").inc()
                self._commit(msg)
                return

            trigger: ForecastTriggerEvent = result.event

            # Debounce
            if self._is_debounced(trigger.trigger_reason.value):
                self._debounced += 1
                _log.info(f"Forecast trigger debounced: {trigger.trigger_reason.value}")
                self._commit(msg)
                return

            logger.info(
                "forecast_trigger.received",
                reason=trigger.trigger_reason.value,
                product_count=len(trigger.product_ids) if trigger.product_ids else "all",
                new_order_count=trigger.new_order_count,
                priority=trigger.priority,
            )

            # Dispatch to forecasting engine
            result_payload = self._dispatch_forecast(trigger)

            # Publish result
            self._publish_result(trigger, result_payload)

            self._commit(msg)
            elapsed = time.perf_counter() - t0
            PROCESSING_LATENCY.labels(topic=self.input_topic).observe(elapsed)
            MESSAGES_CONSUMED.labels(topic=self.input_topic, status="success").inc()
            self._processed += 1

        except Exception as exc:
            self._failed += 1
            _log.error(f"Error processing forecast trigger: {exc}", exc_info=True)
            MESSAGES_CONSUMED.labels(topic=self.input_topic, status="error").inc()
            if self._dlq_pol.enabled and self._producer:
                publish_to_dlq(
                    self._producer, self.dlq_topic, self.input_topic, raw_bytes or b"", exc,
                )
                self._dlq_count += 1
            try:
                self._commit(msg)
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Debounce
    # ------------------------------------------------------------------

    def _is_debounced(self, reason: str) -> bool:
        last = self._last_retrain.get(reason)
        if last is None:
            return False
        return (time.monotonic() - last) < self.cooldown_s

    def _record_retrain(self, reason: str):
        self._last_retrain[reason] = time.monotonic()

    # ------------------------------------------------------------------
    # Forecast dispatch
    # ------------------------------------------------------------------

    def _dispatch_forecast(self, trigger: ForecastTriggerEvent) -> Dict[str, Any]:
        """
        Route the trigger to the appropriate forecasting action.

        Returns a result dict that is published to the results topic.
        """
        reason = trigger.trigger_reason

        if reason == ForecastTriggerReason.ORDER_VOLUME_THRESHOLD:
            return self._retrain_incremental(trigger)
        elif reason == ForecastTriggerReason.DRIFT_DETECTED:
            return self._retrain_drift(trigger)
        elif reason == ForecastTriggerReason.SCHEDULED:
            return self._retrain_full(trigger)
        elif reason == ForecastTriggerReason.MANUAL:
            return self._retrain_manual(trigger)
        else:
            return {"status": "no_action", "reason": f"unknown trigger reason: {reason}"}

    def _retrain_incremental(self, trigger: ForecastTriggerEvent) -> Dict[str, Any]:
        """Fast incremental retrain after order volume threshold."""
        _log.info("Dispatching incremental retrain (order volume threshold) …")
        self._triggered += 1
        self._record_retrain(trigger.trigger_reason.value)

        if not FORECASTING_AVAILABLE or self._retrainer is None:
            return self._simulate_retrain("incremental", trigger)

        try:
            df = self._load_recent_data(product_ids=trigger.product_ids)
            result = self._retrainer.retrain_model(
                model_name="demand_forecast_xgboost",
                df=df,
                target_col="demand",
                date_col="date",
                model_type="xgboost",
            )
            return {
                "status": result.get("status", "unknown"),
                "model_name": result.get("model_name"),
                "model_id":   result.get("model_id"),
                "metrics":    result.get("metrics", {}),
                "action":     "incremental_retrain",
            }
        except Exception as exc:
            _log.error(f"Incremental retrain failed: {exc}")
            return {"status": "failed", "error": str(exc), "action": "incremental_retrain"}

    def _retrain_drift(self, trigger: ForecastTriggerEvent) -> Dict[str, Any]:
        """Full retrain triggered by drift detection."""
        _log.info(f"Dispatching drift-based retrain (drift_score={trigger.drift_score}) …")
        self._triggered += 1
        self._record_retrain(trigger.trigger_reason.value)

        if not FORECASTING_AVAILABLE or self._retrainer is None:
            return self._simulate_retrain("drift_based", trigger)

        try:
            df = self._load_recent_data()
            result = self._retrainer.retrain_model(
                model_name="demand_forecast_xgboost",
                df=df,
                target_col="demand",
                date_col="date",
                model_type="xgboost",
            )
            return {
                "status":     result.get("status"),
                "model_id":   result.get("model_id"),
                "metrics":    result.get("metrics", {}),
                "action":     "drift_retrain",
                "drift_score": trigger.drift_score,
            }
        except Exception as exc:
            _log.error(f"Drift retrain failed: {exc}")
            return {"status": "failed", "error": str(exc), "action": "drift_retrain"}

    def _retrain_full(self, trigger: ForecastTriggerEvent) -> Dict[str, Any]:
        """Full scheduled retrain of all model types."""
        _log.info("Dispatching full scheduled retrain …")
        self._triggered += 1
        self._record_retrain(trigger.trigger_reason.value)

        if not FORECASTING_AVAILABLE or self._trainer is None:
            return self._simulate_retrain("scheduled_full", trigger)

        try:
            df = self._load_recent_data()
            results = self._trainer.train_all_models(
                df, target_col="demand", date_col="date", set_best_as_production=True
            )
            summary = {
                k: {"status": v.get("status"), "metrics": v.get("metrics", {})}
                for k, v in results.items()
            }
            return {"status": "success", "action": "full_retrain", "models": summary}
        except Exception as exc:
            _log.error(f"Full retrain failed: {exc}")
            return {"status": "failed", "error": str(exc), "action": "full_retrain"}

    def _retrain_manual(self, trigger: ForecastTriggerEvent) -> Dict[str, Any]:
        """Manual retrain – same as incremental but with max priority."""
        _log.info(f"Manual retrain requested by: {trigger.requested_by}")
        return self._retrain_incremental(trigger)

    def _simulate_retrain(self, action: str, trigger: ForecastTriggerEvent) -> Dict[str, Any]:
        """Return a simulated result when the forecasting engine is not available."""
        _log.info(f"[SIMULATION] Forecast retrain: {action}")
        time.sleep(0.5)   # simulate processing time
        return {
            "status": "simulated",
            "action": action,
            "trigger_reason": trigger.trigger_reason.value,
            "simulated_at": datetime.now(timezone.utc).isoformat(),
            "note": "Forecasting engine not available – this is a simulation",
        }

    def _simulate_trigger(self):
        """Simulate processing a trigger in dry-run mode."""
        trigger = ForecastTriggerEvent(
            trigger_reason=ForecastTriggerReason.MANUAL,
            new_order_count=150,
            priority=5,
            requested_by="simulation",
        )
        result = self._dispatch_forecast(trigger)
        _log.info(f"[DRY-RUN] Simulated forecast result: {result}")
        self._processed += 1

    # ------------------------------------------------------------------
    # Data loading helper
    # ------------------------------------------------------------------

    def _load_recent_data(self, product_ids: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Load recent order data for retraining.
        Falls back to synthetic data if no file is available.
        """
        data_paths = [
            PROJECT_ROOT / "data/processed/olist/merged_dataset.csv",
            PROJECT_ROOT / "data/features/forecast_features.csv",
        ]
        for path in data_paths:
            if path.exists():
                try:
                    df = pd.read_csv(path, low_memory=False)
                    if "demand" in df.columns or "quantity" in df.columns:
                        if "demand" not in df.columns:
                            df["demand"] = df["quantity"]
                        if product_ids:
                            pid_col = next((c for c in df.columns if "product" in c.lower()), None)
                            if pid_col:
                                df = df[df[pid_col].isin(product_ids)]
                        _log.info(f"Loaded {len(df)} rows from {path}")
                        return df
                except Exception as exc:
                    _log.warning(f"Could not load {path}: {exc}")

        # Synthetic fallback
        _log.info("Generating synthetic training data for forecast …")
        rng = np.random.default_rng(42)
        n = 2000
        dates = pd.date_range("2023-01-01", periods=n, freq="D")
        df = pd.DataFrame({
            "date":     dates,
            "demand":   np.maximum(0, rng.normal(100, 20, n) + 10 * np.sin(np.arange(n) * 2 * np.pi / 365)),
            "feature1": rng.normal(10, 2, n),
            "feature2": rng.normal(5, 1, n),
            "price":    rng.uniform(20, 300, n),
        })
        return df

    # ------------------------------------------------------------------
    # Result publishing
    # ------------------------------------------------------------------

    def _publish_result(self, trigger: ForecastTriggerEvent, result: Dict[str, Any]):
        if not self._producer:
            _log.info(f"[DRY-RUN] Forecast result: {result}")
            return
        try:
            result["trigger_event_id"] = trigger.event_id
            result["trigger_reason"]   = trigger.trigger_reason.value
            result["triggered_at"]     = datetime.now(timezone.utc).isoformat()
            envelope = build_envelope(
                event_type="forecast.result",
                payload=result,
                source="forecast-trigger-consumer",
            )
            self._producer.send(self.output_topic, value=envelope).get(timeout=5)
            logger.info("forecast_result.published", status=result.get("status"), action=result.get("action"))
        except Exception as exc:
            _log.error(f"Failed to publish forecast result: {exc}")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _commit(self, msg):
        if self._consumer:
            try:
                self._consumer.commit()
            except Exception as exc:
                _log.warning(f"Offset commit failed: {exc}")

    def stats(self) -> Dict[str, Any]:
        return {
            "input_topic": self.input_topic,
            "group_id":    self.group_id,
            "processed":   self._processed,
            "triggered":   self._triggered,
            "debounced":   self._debounced,
            "failed":      self._failed,
            "dlq":         self._dlq_count,
            "last_retrains": {k: datetime.fromtimestamp(v).isoformat() for k, v in self._last_retrain.items()},
        }

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *_):
        self.close()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
    )

    with ForecastTriggerConsumer(cooldown_s=60) as consumer:
        consumer.consume()
