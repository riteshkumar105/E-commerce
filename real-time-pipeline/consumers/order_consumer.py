"""
Order Consumer
Consumes order events from Kafka, validates, enriches, persists,
and optionally triggers downstream forecast events.
"""

import json
import logging
import signal
import sys
import time
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from datetime import datetime, timezone
from collections import defaultdict

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from config import (
    CONSUMER_CONFIG, TOPICS, CONSUMER_GROUPS, DEFAULT_RETRY_POLICY,
    DEFAULT_DLQ_POLICY, KAFKA_BOOTSTRAP_SERVERS,
    FORECAST_TRIGGER_THRESHOLDS,
)
from utils.pipeline_utils import (
    deserialize_message, extract_payload, serialize_message, build_envelope,
    publish_to_dlq, with_retry, MESSAGES_CONSUMED, PROCESSING_LATENCY,
    start_metrics_server, PipelineLogger, KAFKA_AVAILABLE,
)
from utils.schemas import OrderEvent, validate_event, ForecastTriggerEvent, ForecastTriggerReason

logger = PipelineLogger(__name__)
_log = logging.getLogger(__name__)

if KAFKA_AVAILABLE:
    from kafka import KafkaConsumer, KafkaProducer, TopicPartition
    from kafka.errors import KafkaError


class OrderConsumer:
    """
    Kafka consumer for order events.

    Responsibilities:
    - Consume from `ecom.orders.raw`
    - Validate each message against OrderEvent schema
    - Enrich events (compute totals, normalise fields)
    - Call registered handlers (e.g. DB write, cache update, analytics)
    - Publish to `ecom.orders.processed`
    - Accumulate order counters and trigger forecast when threshold is met
    - Route invalid / unprocessable messages to DLQ
    - Manual offset commits (at-least-once delivery)
    - Graceful shutdown with in-flight drain
    """

    def __init__(
        self,
        bootstrap_servers: str = KAFKA_BOOTSTRAP_SERVERS,
        input_topic: str = TOPICS["ORDERS"],
        output_topic: str = TOPICS["ORDERS_PROCESSED"],
        forecast_topic: str = TOPICS["FORECAST_TRIGGER"],
        dlq_topic: str = TOPICS["DLQ_ORDERS"],
        consumer_group: str = CONSUMER_GROUPS["ORDERS"],
        handlers: Optional[List[Callable[[Dict[str, Any]], None]]] = None,
        enable_forecast_trigger: bool = True,
        enable_metrics: bool = True,
        metrics_port: int = 9095,
    ):
        self.input_topic    = input_topic
        self.output_topic   = output_topic
        self.forecast_topic = forecast_topic
        self.dlq_topic      = dlq_topic
        self.group_id       = consumer_group
        self.handlers       = handlers or []
        self.enable_forecast_trigger = enable_forecast_trigger

        self._consumer: Optional[Any] = None
        self._producer: Optional[Any] = None   # for output + DLQ publishing
        self._running    = False
        self._retry      = DEFAULT_RETRY_POLICY
        self._dlq_pol    = DEFAULT_DLQ_POLICY

        # Metrics
        self._processed   = 0
        self._invalid     = 0
        self._dlq_count   = 0
        self._errors      = 0

        # Forecast trigger state
        self._order_counter  = 0
        self._last_trigger_t: float = 0.0
        self._trigger_threshold = FORECAST_TRIGGER_THRESHOLDS["min_new_orders_for_trigger"]
        self._trigger_min_gap  = FORECAST_TRIGGER_THRESHOLDS["min_trigger_interval_s"]

        # Per-product order accumulator (for forecast context)
        self._product_counts: Dict[str, int] = defaultdict(int)

        if enable_metrics:
            try:
                start_metrics_server(metrics_port)
            except Exception:
                pass

        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT,  self._handle_shutdown)
        _log.info(f"OrderConsumer initialised → topic={self.input_topic}, group={self.group_id}")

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
                **{k: v for k, v in __import__("config", fromlist=["PRODUCER_CONFIG"]).PRODUCER_CONFIG.items()},
                value_serializer=serialize_message,
                key_serializer=lambda k: k.encode("utf-8") if isinstance(k, str) else k,
            )
            self._running = True
            logger.info("order_consumer.connected", topic=self.input_topic, group=self.group_id)
            return True
        except Exception as exc:
            _log.error(f"Kafka connect failed: {exc}")
            return False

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
            "order_consumer.closed",
            processed=self._processed, invalid=self._invalid, dlq=self._dlq_count
        )

    def _handle_shutdown(self, signum, frame):
        _log.info(f"Shutdown signal {signum}")
        self.close()
        sys.exit(0)

    def add_handler(self, handler: Callable[[Dict[str, Any]], None]):
        """Register a handler called with the enriched order dict after processing."""
        self.handlers.append(handler)

    # ------------------------------------------------------------------
    # Main consume loop
    # ------------------------------------------------------------------

    def consume(self, max_messages: Optional[int] = None):
        """
        Start the consumer loop.

        Args:
            max_messages : Stop after consuming this many messages (None = forever).
                           Useful for testing.
        """
        if not self._running and KAFKA_AVAILABLE:
            if not self.connect():
                _log.error("Failed to connect – aborting consume loop")
                return

        _log.info("Order consumer loop started …")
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
                # Dry-run: simulate a few synthetic messages
                _log.info("[DRY-RUN] No Kafka – consuming synthetic order events")
                for i in range(max_messages or 5):
                    self._process_synthetic(i)
        except Exception as exc:
            _log.error(f"Consumer loop error: {exc}", exc_info=True)
        finally:
            self.close()

    def _process_message(self, msg):
        """Process a single Kafka ConsumerRecord."""
        raw_bytes = msg.value if isinstance(msg.value, bytes) else None
        t0 = time.perf_counter()
        try:
            # msg.value is already deserialised (by value_deserializer)
            envelope = msg.value if isinstance(msg.value, dict) else deserialize_message(msg.value)
            payload  = extract_payload(envelope)

            # Validate
            result = validate_event(payload, "order")
            if not result.is_valid:
                _log.warning(f"Invalid order message: {result.errors}")
                self._invalid += 1
                MESSAGES_CONSUMED.labels(topic=self.input_topic, status="invalid").inc()
                self._send_to_dlq(
                    raw_bytes or serialize_message(envelope),
                    ValueError(f"Validation: {result.errors}")
                )
                self._commit(msg)
                return

            order_event = result.event
            enriched = self._enrich(order_event, envelope)

            # Call handlers
            for handler in self.handlers:
                try:
                    handler(enriched)
                except Exception as hex_:
                    _log.error(f"Handler error: {hex_}")

            # Publish to processed topic
            self._publish_processed(enriched)

            # Forecast trigger accumulation
            if self.enable_forecast_trigger:
                self._accumulate_for_forecast(order_event)

            # Commit offset
            self._commit(msg)

            elapsed = time.perf_counter() - t0
            PROCESSING_LATENCY.labels(topic=self.input_topic).observe(elapsed)
            MESSAGES_CONSUMED.labels(topic=self.input_topic, status="success").inc()
            self._processed += 1

            logger.info(
                "order.processed",
                order_id=order_event.order_id,
                items=order_event.item_count,
                total=order_event.order_total,
                latency_ms=round(elapsed * 1000, 2),
            )

        except Exception as exc:
            self._errors += 1
            MESSAGES_CONSUMED.labels(topic=self.input_topic, status="error").inc()
            _log.error(f"Error processing order message: {exc}", exc_info=True)
            raw = raw_bytes or b""
            self._send_to_dlq(raw, exc)
            try:
                self._commit(msg)
            except Exception:
                pass

    def _process_synthetic(self, i: int):
        """Dry-run synthetic processing."""
        synthetic = {
            "order_id":    f"SYNTH_{i:04d}",
            "customer_id": f"CUST_{i % 100:04d}",
            "status":      "created",
            "items": [{"product_id": f"PROD_{i}", "quantity": 1, "unit_price": 99.0, "discount": 0.0}],
        }
        _log.info(f"[DRY-RUN] Processing synthetic order: {synthetic['order_id']}")
        self._processed += 1

    # ------------------------------------------------------------------
    # Enrichment
    # ------------------------------------------------------------------

    def _enrich(self, order: OrderEvent, original_envelope: Dict[str, Any]) -> Dict[str, Any]:
        """Add computed fields and metadata to the order event."""
        order_dict = order.model_dump() if hasattr(order, "model_dump") else order.dict()
        order_dict.update({
            "order_total":     order.order_total,
            "item_count":      order.item_count,
            "processed_at":    datetime.now(timezone.utc).isoformat(),
            "original_event_id": original_envelope.get("event_id"),
            "enrichment_version": "1.0",
        })
        # Normalise: fill payment_value from computed total if missing
        if order_dict.get("payment_value") is None:
            order_dict["payment_value"] = order.order_total
        return order_dict

    # ------------------------------------------------------------------
    # Forecast accumulation
    # ------------------------------------------------------------------

    def _accumulate_for_forecast(self, order: OrderEvent):
        """Track order volume and trigger forecast when threshold is met."""
        self._order_counter += 1
        for item in order.items:
            self._product_counts[item.product_id] += item.quantity

        now = time.monotonic()
        gap_ok = (now - self._last_trigger_t) >= self._trigger_min_gap

        if self._order_counter >= self._trigger_threshold and gap_ok:
            self._emit_forecast_trigger()
            self._order_counter = 0
            self._product_counts.clear()
            self._last_trigger_t = now

    def _emit_forecast_trigger(self):
        """Publish a forecast trigger event."""
        if not self._producer:
            _log.info(f"[DRY-RUN] Forecast trigger would fire after {self._trigger_threshold} orders")
            return

        top_products = sorted(self._product_counts, key=self._product_counts.get, reverse=True)[:20]
        trigger = ForecastTriggerEvent(
            trigger_reason=ForecastTriggerReason.ORDER_VOLUME_THRESHOLD,
            product_ids=top_products if top_products else None,
            new_order_count=self._order_counter,
            priority=7,
            requested_by="order-consumer",
        )
        envelope = build_envelope(
            event_type="forecast.trigger",
            payload=trigger.model_dump() if hasattr(trigger, "model_dump") else trigger.dict(),
            source="order-consumer",
        )
        try:
            self._producer.send(self.forecast_topic, value=envelope).get(timeout=5)
            logger.info(
                "forecast_trigger.emitted",
                reason="order_volume_threshold",
                order_count=self._order_counter,
                top_products=top_products[:5],
            )
        except Exception as exc:
            _log.error(f"Failed to emit forecast trigger: {exc}")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _publish_processed(self, enriched: Dict[str, Any]):
        """Publish enriched order to the processed topic."""
        if not self._producer:
            return
        try:
            envelope = build_envelope(
                event_type="order.processed",
                payload=enriched,
                source="order-consumer",
                correlation_id=enriched.get("order_id"),
            )
            key = (enriched.get("customer_id") or "unknown").encode("utf-8")
            self._producer.send(self.output_topic, value=envelope, key=key)
        except Exception as exc:
            _log.warning(f"Failed to publish to processed topic: {exc}")

    def _send_to_dlq(self, raw: bytes, exc: Exception):
        if self._dlq_pol.enabled and self._producer:
            publish_to_dlq(
                self._producer, self.dlq_topic, self.input_topic, raw, exc,
                include_stack_trace=self._dlq_pol.include_stack_trace,
            )
            self._dlq_count += 1

    def _commit(self, msg):
        if self._consumer:
            try:
                self._consumer.commit()
            except Exception as exc:
                _log.warning(f"Offset commit failed: {exc}")

    def stats(self) -> Dict[str, Any]:
        return {
            "input_topic":  self.input_topic,
            "group_id":     self.group_id,
            "processed":    self._processed,
            "invalid":      self._invalid,
            "errors":       self._errors,
            "dlq":          self._dlq_count,
            "order_counter_since_last_trigger": self._order_counter,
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

    def _print_handler(order: Dict[str, Any]):
        print(f"  ✓ Order processed: {order['order_id']} | total=£{order['order_total']}")

    with OrderConsumer(handlers=[_print_handler]) as consumer:
        consumer.consume()
