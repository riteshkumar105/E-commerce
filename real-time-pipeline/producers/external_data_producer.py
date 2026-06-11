"""
External Data Producer
Publishes external signal events (weather, economic indicators, competitor prices,
social trends, inventory updates, promotions) to Kafka.
Supports scheduled polling, webhook ingestion, and DLQ routing.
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

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from config import (
    PRODUCER_CONFIG, TOPICS, DEFAULT_RETRY_POLICY, DEFAULT_DLQ_POLICY,
    KAFKA_BOOTSTRAP_SERVERS
)
from utils.pipeline_utils import (
    serialize_message, message_key, build_envelope,
    publish_to_dlq, with_retry, MESSAGES_PRODUCED, PROCESSING_LATENCY,
    start_metrics_server, PipelineLogger, KAFKA_AVAILABLE
)
from utils.schemas import ExternalDataEvent, ExternalDataType, validate_event

logger = PipelineLogger(__name__)
_log = logging.getLogger(__name__)

if KAFKA_AVAILABLE:
    from kafka import KafkaProducer


# ---------------------------------------------------------------------------
# Scheduled data source descriptor
# ---------------------------------------------------------------------------

class DataSource:
    """
    Represents a scheduled external data source.

    Args:
        name          : Unique source identifier
        data_type     : ExternalDataType enum value
        fetch_fn      : Callable() → Dict[str, Any] (the external fetch)
        interval_s    : Polling interval in seconds
        region        : Geographic region tag
        category      : Product category context (optional)
    """
    def __init__(
        self,
        name: str,
        data_type: ExternalDataType,
        fetch_fn: Callable[[], Dict[str, Any]],
        interval_s: float = 300.0,
        region: Optional[str] = None,
        category: Optional[str] = None,
    ):
        self.name       = name
        self.data_type  = data_type
        self.fetch_fn   = fetch_fn
        self.interval_s = interval_s
        self.region     = region
        self.category   = category
        self.last_run:  Optional[float] = None
        self.run_count: int = 0
        self.error_count: int = 0

    def is_due(self) -> bool:
        if self.last_run is None:
            return True
        return (time.monotonic() - self.last_run) >= self.interval_s


class ExternalDataProducer:
    """
    Kafka producer for external signal events.

    Features:
    - Register named data sources with configurable fetch functions
    - Scheduled polling thread: runs each source at its configured interval
    - One-shot publish for webhook / push ingestion
    - Schema validation + DLQ routing
    - Retry with exponential back-off
    - Prometheus metrics
    """

    def __init__(
        self,
        bootstrap_servers: str = KAFKA_BOOTSTRAP_SERVERS,
        topic: str = TOPICS["EXTERNAL_DATA"],
        dlq_topic: str = TOPICS["DLQ_EXTERNAL"],
        source_name: str = "external-data-producer",
        enable_metrics: bool = True,
        metrics_port: int = 9093,
    ):
        self.topic       = topic
        self.dlq_topic   = dlq_topic
        self.source_name = source_name
        self._bootstrap  = bootstrap_servers
        self._producer: Optional[Any] = None
        self._lock       = threading.Lock()
        self._running    = False
        self._poll_thread: Optional[threading.Thread] = None

        self._sources: Dict[str, DataSource] = {}
        self._retry   = DEFAULT_RETRY_POLICY
        self._dlq_pol = DEFAULT_DLQ_POLICY

        self._published  = 0
        self._failed     = 0
        self._dlq_count  = 0

        if enable_metrics:
            try:
                start_metrics_server(metrics_port)
            except Exception:
                pass

        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT,  self._handle_shutdown)
        _log.info(f"ExternalDataProducer initialised → topic={self.topic}")

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        if not KAFKA_AVAILABLE:
            _log.warning("Kafka not available – dry-run mode")
            self._running = True
            return False
        try:
            self._producer = KafkaProducer(
                **PRODUCER_CONFIG,
                value_serializer=serialize_message,
                key_serializer=lambda k: k.encode("utf-8") if isinstance(k, str) else k,
            )
            self._running = True
            logger.info("external_producer.connected", topic=self.topic)
            return True
        except Exception as exc:
            _log.error(f"Kafka connection failed: {exc}")
            return False

    def close(self):
        self._running = False
        if self._poll_thread:
            self._poll_thread.join(timeout=10)
        if self._producer:
            try:
                self._producer.flush(timeout=10)
                self._producer.close(timeout=5)
            except Exception:
                pass
        logger.info("external_producer.closed", published=self._published, failed=self._failed)

    def _handle_shutdown(self, signum, frame):
        self.close()
        sys.exit(0)

    # ------------------------------------------------------------------
    # Data source registration
    # ------------------------------------------------------------------

    def register_source(self, source: DataSource):
        """Register a named data source for scheduled polling."""
        self._sources[source.name] = source
        _log.info(f"Registered data source: {source.name} (every {source.interval_s}s)")

    def start_polling(self):
        """Start the background polling thread for registered sources."""
        self._poll_thread = threading.Thread(
            target=self._poll_loop, daemon=True, name="external-data-poller"
        )
        self._poll_thread.start()
        logger.info("external_producer.polling_started", sources=list(self._sources.keys()))

    def _poll_loop(self):
        while self._running:
            for name, source in list(self._sources.items()):
                if not self._running:
                    break
                if source.is_due():
                    self._fetch_and_publish(source)
            time.sleep(1.0)

    def _fetch_and_publish(self, source: DataSource):
        try:
            data = source.fetch_fn()
            if not data:
                _log.debug(f"Source {source.name} returned empty data – skipping")
                return

            event_dict = {
                "data_type":   source.data_type.value,
                "region":      source.region,
                "category":    source.category,
                "data":        data,
                "data_source": source.name,
            }
            success = self.publish_external(event_dict, validate=True)
            source.last_run = time.monotonic()
            source.run_count += 1
            if not success:
                source.error_count += 1
        except Exception as exc:
            source.error_count += 1
            source.last_run = time.monotonic()
            _log.error(f"Error fetching from source {source.name}: {exc}")

    # ------------------------------------------------------------------
    # Core publish
    # ------------------------------------------------------------------

    def publish_external(
        self,
        event: Dict[str, Any],
        validate: bool = True,
    ) -> bool:
        """
        Validate and publish a single external data event.

        Args:
            event    : Raw external data dict
            validate : Run schema + domain validation

        Returns:
            True on success, False on failure
        """
        raw_bytes = None
        try:
            if validate:
                result = validate_event(event, "external")
                if not result.is_valid:
                    _log.warning(f"External data validation failed: {result.errors}")
                    MESSAGES_PRODUCED.labels(topic=self.topic, status="validation_error").inc()
                    return False
                ext_event = result.event
            else:
                ext_event = ExternalDataEvent(**event)

            envelope = build_envelope(
                event_type=f"external.{ext_event.data_type.value}",
                payload=ext_event.model_dump() if hasattr(ext_event, "model_dump") else ext_event.dict(),
                source=self.source_name,
            )
            raw_bytes = serialize_message(envelope)
            key = (ext_event.region or "global").encode("utf-8")
            t0 = time.perf_counter()

            def _send():
                if self._producer:
                    return self._producer.send(
                        self.topic, value=envelope, key=key,
                        headers=[("data_type", ext_event.data_type.value.encode("utf-8"))]
                    ).get(timeout=10)
                _log.info(f"[DRY-RUN] external event {ext_event.data_type}")
                return True

            with self._lock:
                with_retry(
                    _send,
                    max_retries=self._retry.max_retries,
                    initial_delay=self._retry.initial_delay_s,
                    backoff_factor=self._retry.backoff_factor,
                    topic=self.topic,
                )

            PROCESSING_LATENCY.labels(topic=self.topic).observe(time.perf_counter() - t0)
            MESSAGES_PRODUCED.labels(topic=self.topic, status="success").inc()
            self._published += 1
            logger.info("external.published", data_type=ext_event.data_type.value, region=ext_event.region)
            return True

        except Exception as exc:
            self._failed += 1
            MESSAGES_PRODUCED.labels(topic=self.topic, status="error").inc()
            _log.error(f"Failed to publish external event: {exc}")
            if self._dlq_pol.enabled and self._producer:
                publish_to_dlq(self._producer, self.dlq_topic, self.topic, raw_bytes, exc)
                self._dlq_count += 1
            return False

    def publish_batch(self, events: List[Dict[str, Any]]) -> Dict[str, int]:
        ok = fail = 0
        for ev in events:
            if self.publish_external(ev):
                ok += 1
            else:
                fail += 1
        if self._producer:
            self._producer.flush(timeout=15)
        return {"published": ok, "failed": fail}

    def source_stats(self) -> List[Dict[str, Any]]:
        return [
            {
                "name":        s.name,
                "data_type":   s.data_type.value,
                "interval_s":  s.interval_s,
                "run_count":   s.run_count,
                "error_count": s.error_count,
                "last_run":    s.last_run,
            }
            for s in self._sources.values()
        ]

    def stats(self) -> Dict[str, Any]:
        return {
            "topic":     self.topic,
            "published": self._published,
            "failed":    self._failed,
            "dlq":       self._dlq_count,
            "sources":   self.source_stats(),
        }

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *_):
        self.close()


# ---------------------------------------------------------------------------
# Demo fetch functions
# ---------------------------------------------------------------------------

def _mock_weather_fetch() -> Dict[str, Any]:
    import random
    return {
        "temperature_c":  round(random.uniform(5, 40), 1),
        "humidity_pct":   round(random.uniform(20, 95), 1),
        "condition":      random.choice(["sunny", "cloudy", "rainy", "snowy"]),
        "fetched_at":     datetime.now(timezone.utc).isoformat(),
    }

def _mock_economic_fetch() -> Dict[str, Any]:
    import random
    return {
        "gdp_growth_pct":  round(random.uniform(-2, 5), 2),
        "inflation_pct":   round(random.uniform(1, 8), 2),
        "consumer_confidence": round(random.uniform(50, 120), 1),
        "fetched_at":     datetime.now(timezone.utc).isoformat(),
    }

def _mock_competitor_fetch() -> Dict[str, Any]:
    import random
    return {
        "competitor":     random.choice(["CompA", "CompB", "CompC"]),
        "avg_price_delta_pct": round(random.uniform(-15, 15), 2),
        "products_sampled": random.randint(50, 500),
        "fetched_at":     datetime.now(timezone.utc).isoformat(),
    }


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
    )

    print("Starting ExternalDataProducer with demo sources …")
    with ExternalDataProducer() as producer:
        # Register demo sources
        producer.register_source(DataSource(
            name="weather-br-southeast",
            data_type=ExternalDataType.WEATHER,
            fetch_fn=_mock_weather_fetch,
            interval_s=60.0,
            region="BR-SE",
        ))
        producer.register_source(DataSource(
            name="economic-indicators-br",
            data_type=ExternalDataType.ECONOMIC,
            fetch_fn=_mock_economic_fetch,
            interval_s=300.0,
            region="BR",
        ))
        producer.register_source(DataSource(
            name="competitor-prices-electronics",
            data_type=ExternalDataType.COMPETITOR,
            fetch_fn=_mock_competitor_fetch,
            interval_s=120.0,
            category="electronics",
        ))
        producer.start_polling()

        # Keep alive
        while True:
            time.sleep(30)
            print(f"Stats: {producer.stats()}")
