"""
Order Producer
Publishes order lifecycle events to Kafka in real time.
Supports single-event publish, bulk batch from CSV/DataFrame,
exactly-once semantics, retry with back-off, and DLQ routing.
"""

import json
import logging
import signal
import sys
import time
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone

# ---------------------------------------------------------------------------
# Project path
# ---------------------------------------------------------------------------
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
from utils.schemas import OrderEvent, OrderItem, OrderStatus, validate_event

logger = PipelineLogger(__name__)
_log = logging.getLogger(__name__)

if KAFKA_AVAILABLE:
    from kafka import KafkaProducer
    from kafka.errors import KafkaError


# ---------------------------------------------------------------------------
# OrderProducer
# ---------------------------------------------------------------------------

class OrderProducer:
    """
    Kafka producer for order events.

    Features:
    - Validates each order against OrderEvent schema before publishing
    - Wraps payloads in standard event envelope (event_id, timestamp, etc.)
    - Exponential back-off retry on transient Kafka errors
    - Dead-letter queue routing for permanently failed messages
    - Prometheus metrics: produced count, latency, DLQ count
    - Graceful shutdown via SIGTERM / SIGINT
    - Thread-safe batch publishing
    """

    def __init__(
        self,
        bootstrap_servers: str = KAFKA_BOOTSTRAP_SERVERS,
        topic: str = TOPICS["ORDERS"],
        dlq_topic: str = TOPICS["DLQ_ORDERS"],
        source_name: str = "order-producer",
        enable_metrics: bool = True,
        metrics_port: int = 9091,
    ):
        self.topic       = topic
        self.dlq_topic   = dlq_topic
        self.source_name = source_name
        self._producer: Optional[Any] = None
        self._lock = threading.Lock()
        self._running = False
        self._published = 0
        self._failed    = 0
        self._dlq_count = 0

        self._bootstrap = bootstrap_servers
        self._retry     = DEFAULT_RETRY_POLICY
        self._dlq_pol   = DEFAULT_DLQ_POLICY

        if enable_metrics:
            try:
                start_metrics_server(metrics_port)
            except Exception:
                pass

        # Graceful shutdown
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT,  self._handle_shutdown)

        _log.info(f"OrderProducer initialised → topic={self.topic}")

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        """Establish connection to Kafka brokers."""
        if not KAFKA_AVAILABLE:
            _log.warning("Kafka not available – running in dry-run mode")
            self._running = True
            return False

        try:
            self._producer = KafkaProducer(
                **PRODUCER_CONFIG,
                value_serializer=serialize_message,
                key_serializer=lambda k: k if isinstance(k, bytes) else k.encode("utf-8"),
            )
            self._running = True
            logger.info("order_producer.connected", bootstrap=self._bootstrap, topic=self.topic)
            return True
        except Exception as exc:
            _log.error(f"Failed to connect to Kafka: {exc}")
            return False

    def close(self):
        """Flush pending messages and close the producer."""
        if self._producer:
            try:
                self._producer.flush(timeout=10)
                self._producer.close(timeout=5)
            except Exception as exc:
                _log.warning(f"Error closing producer: {exc}")
        self._running = False
        logger.info(
            "order_producer.closed",
            published=self._published,
            failed=self._failed,
            dlq=self._dlq_count,
        )

    def _handle_shutdown(self, signum, frame):
        _log.info(f"Shutdown signal {signum} received")
        self.close()
        sys.exit(0)

    # ------------------------------------------------------------------
    # Core publish
    # ------------------------------------------------------------------

    def publish_order(
        self,
        order: Dict[str, Any],
        validate: bool = True,
    ) -> bool:
        """
        Validate and publish a single order event.

        Args:
            order    : Raw order dict (must contain order_id, customer_id, items)
            validate : Run schema + domain validation before publishing

        Returns:
            True if published successfully, False otherwise
        """
        raw_bytes = None
        try:
            # ---- Validation ----------------------------------------
            if validate:
                result = validate_event(order, "order")
                if not result.is_valid:
                    _log.error(f"Order validation failed: {result.errors}")
                    MESSAGES_PRODUCED.labels(topic=self.topic, status="validation_error").inc()
                    return False
                order_event = result.event
            else:
                order_event = OrderEvent(**order)

            # ---- Envelope ------------------------------------------
            envelope = build_envelope(
                event_type="order.created",
                payload=order_event.model_dump() if hasattr(order_event, "model_dump") else order_event.dict(),
                source=self.source_name,
                correlation_id=order_event.order_id,
            )

            raw_bytes = serialize_message(envelope)
            key = message_key(order_event.customer_id)

            # ---- Publish with retry --------------------------------
            t0 = time.perf_counter()

            def _send():
                if self._producer:
                    future = self._producer.send(
                        self.topic,
                        value=envelope,
                        key=key,
                        headers=[
                            ("event_type", b"order.created"),
                            ("schema_version", b"1.0"),
                        ],
                    )
                    return future.get(timeout=10)
                # Dry-run
                _log.info(f"[DRY-RUN] Would publish order {order_event.order_id}")
                return True

            with self._lock:
                with_retry(
                    _send,
                    max_retries=self._retry.max_retries,
                    initial_delay=self._retry.initial_delay_s,
                    backoff_factor=self._retry.backoff_factor,
                    max_delay=self._retry.max_delay_s,
                    jitter=self._retry.jitter,
                    topic=self.topic,
                )

            elapsed = time.perf_counter() - t0
            PROCESSING_LATENCY.labels(topic=self.topic).observe(elapsed)
            MESSAGES_PRODUCED.labels(topic=self.topic, status="success").inc()
            self._published += 1

            logger.info(
                "order.published",
                order_id=order_event.order_id,
                customer_id=order_event.customer_id,
                total=order_event.order_total,
                latency_ms=round(elapsed * 1000, 2),
            )
            return True

        except Exception as exc:
            self._failed += 1
            MESSAGES_PRODUCED.labels(topic=self.topic, status="error").inc()
            _log.error(f"Failed to publish order: {exc}")

            # DLQ
            if self._dlq_pol.enabled and self._producer:
                if publish_to_dlq(
                    self._producer, self.dlq_topic, self.topic,
                    raw_bytes, exc,
                    include_stack_trace=self._dlq_pol.include_stack_trace,
                ):
                    self._dlq_count += 1
            return False

    def publish_batch(
        self,
        orders: List[Dict[str, Any]],
        validate: bool = True,
    ) -> Dict[str, int]:
        """
        Publish a list of orders.

        Returns:
            {"published": N, "failed": M, "dlq": K}
        """
        published = failed = 0
        for order in orders:
            if self.publish_order(order, validate=validate):
                published += 1
            else:
                failed += 1

        if self._producer:
            self._producer.flush(timeout=30)

        logger.info("order_batch.completed", published=published, failed=failed)
        return {"published": published, "failed": failed, "dlq": self._dlq_count}

    def publish_from_dataframe(self, df, validate: bool = True) -> Dict[str, int]:
        """Publish all rows of a pandas DataFrame as order events."""
        import pandas as pd
        orders = df.where(pd.notnull(df), None).to_dict(orient="records")
        return self.publish_batch(orders, validate=validate)

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    def stats(self) -> Dict[str, Any]:
        return {
            "topic":     self.topic,
            "published": self._published,
            "failed":    self._failed,
            "dlq":       self._dlq_count,
        }

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *_):
        self.close()


# ---------------------------------------------------------------------------
# CLI entry point – continuous order simulation
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import numpy as np

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
    )

    rng = np.random.default_rng(42)

    def _random_order(i: int) -> Dict[str, Any]:
        n_items = rng.integers(1, 4)
        items = [
            {
                "product_id":  f"PROD_{rng.integers(1000, 9999)}",
                "product_name": f"Product {i}-{j}",
                "category":    rng.choice(["electronics", "clothing", "home", "sports"]),
                "quantity":    int(rng.integers(1, 5)),
                "unit_price":  round(float(rng.uniform(10, 500)), 2),
                "discount":    round(float(rng.uniform(0, 0.3)), 2),
            }
            for j in range(n_items)
        ]
        return {
            "order_id":    f"ORD_{i:06d}",
            "customer_id": f"CUST_{rng.integers(1, 5000):04d}",
            "seller_id":   f"SELL_{rng.integers(1, 100):03d}",
            "status":      "created",
            "items":       items,
            "payment_method": rng.choice(["credit_card", "boleto", "debit_card"]),
            "payment_value":  None,
            "freight_value":  round(float(rng.uniform(5, 50)), 2),
        }

    print("Starting OrderProducer simulation (Ctrl+C to stop) …")
    with OrderProducer() as producer:
        i = 0
        while True:
            order = _random_order(i)
            producer.publish_order(order)
            i += 1
            time.sleep(0.5)   # 2 orders/s
