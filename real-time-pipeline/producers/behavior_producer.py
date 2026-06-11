"""
Behavior Producer
Publishes user-behavior click-stream events to Kafka at high throughput.
Supports session buffering, deduplication, sampling, and DLQ routing.
"""

import json
import logging
import signal
import sys
import time
import threading
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
from datetime import datetime, timezone
import hashlib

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
from utils.schemas import BehaviorEvent, BehaviorType, validate_event

logger = PipelineLogger(__name__)
_log = logging.getLogger(__name__)

if KAFKA_AVAILABLE:
    from kafka import KafkaProducer
    from kafka.errors import KafkaError


class BehaviorProducer:
    """
    Kafka producer for user-behavior (click-stream) events.

    Features:
    - Schema validation via BehaviorEvent Pydantic model
    - Deduplication: optionally skip identical events within a TTL window
    - Session-level buffering with configurable flush size / interval
    - Sampling: publish only 1-in-N events for high-volume anonymous traffic
    - Exponential back-off retry + DLQ routing
    - Prometheus metrics: throughput, latency, duplicates, sample drop rate
    """

    def __init__(
        self,
        bootstrap_servers: str = KAFKA_BOOTSTRAP_SERVERS,
        topic: str = TOPICS["BEHAVIOR"],
        dlq_topic: str = TOPICS["DLQ_BEHAVIOR"],
        source_name: str = "behavior-producer",
        buffer_size: int = 200,
        flush_interval_s: float = 2.0,
        dedup_window_size: int = 10_000,
        sample_rate: float = 1.0,         # 1.0 = publish all; 0.1 = 10% sample
        enable_metrics: bool = True,
        metrics_port: int = 9092,
    ):
        self.topic            = topic
        self.dlq_topic        = dlq_topic
        self.source_name      = source_name
        self.buffer_size      = buffer_size
        self.flush_interval_s = flush_interval_s
        self.sample_rate      = max(0.0, min(1.0, sample_rate))
        self._bootstrap       = bootstrap_servers
        self._producer: Optional[Any] = None
        self._lock    = threading.Lock()
        self._buffer: List[Dict[str, Any]] = []
        self._running = False
        self._flush_thread: Optional[threading.Thread] = None

        # Deduplication set (rolling hash ring)
        self._dedup_cache: deque = deque(maxlen=dedup_window_size)
        self._dedup_set: Set[str] = set()

        self._retry   = DEFAULT_RETRY_POLICY
        self._dlq_pol = DEFAULT_DLQ_POLICY

        # Stats
        self._published   = 0
        self._failed      = 0
        self._dlq_count   = 0
        self._duplicates  = 0
        self._sampled_out = 0

        if enable_metrics:
            try:
                start_metrics_server(metrics_port)
            except Exception:
                pass

        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT,  self._handle_shutdown)
        _log.info(f"BehaviorProducer initialised → topic={self.topic}")

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        if not KAFKA_AVAILABLE:
            _log.warning("Kafka not available – dry-run mode")
            self._running = True
            self._start_flush_thread()
            return False
        try:
            self._producer = KafkaProducer(
                **PRODUCER_CONFIG,
                value_serializer=serialize_message,
                key_serializer=lambda k: k.encode("utf-8") if isinstance(k, str) else k,
            )
            self._running = True
            self._start_flush_thread()
            logger.info("behavior_producer.connected", topic=self.topic)
            return True
        except Exception as exc:
            _log.error(f"Kafka connection failed: {exc}")
            return False

    def close(self):
        self._running = False
        if self._flush_thread:
            self._flush_thread.join(timeout=10)
        self._flush_buffer()
        if self._producer:
            try:
                self._producer.flush(timeout=10)
                self._producer.close(timeout=5)
            except Exception:
                pass
        logger.info(
            "behavior_producer.closed",
            published=self._published, failed=self._failed,
            duplicates=self._duplicates, sampled_out=self._sampled_out,
        )

    def _handle_shutdown(self, signum, frame):
        self.close()
        sys.exit(0)

    def _start_flush_thread(self):
        self._flush_thread = threading.Thread(
            target=self._periodic_flush, daemon=True, name="behavior-flusher"
        )
        self._flush_thread.start()

    def _periodic_flush(self):
        while self._running:
            time.sleep(self.flush_interval_s)
            self._flush_buffer()

    # ------------------------------------------------------------------
    # Deduplication
    # ------------------------------------------------------------------

    def _event_fingerprint(self, event: BehaviorEvent) -> str:
        """Generate a short hash to detect duplicate events in the buffer window."""
        key_parts = [
            event.session_id,
            event.behavior_type.value,
            event.product_id or "",
            event.search_query or "",
            event.page_url or "",
        ]
        raw = "|".join(key_parts).encode("utf-8")
        return hashlib.md5(raw).hexdigest()

    def _is_duplicate(self, fingerprint: str) -> bool:
        if fingerprint in self._dedup_set:
            return True
        # Evict oldest entry if at capacity
        if len(self._dedup_cache) == self._dedup_cache.maxlen:
            old = self._dedup_cache[0]
            self._dedup_set.discard(old)
        self._dedup_cache.append(fingerprint)
        self._dedup_set.add(fingerprint)
        return False

    # ------------------------------------------------------------------
    # Sampling
    # ------------------------------------------------------------------

    def _should_sample(self) -> bool:
        if self.sample_rate >= 1.0:
            return True
        import random
        return random.random() < self.sample_rate

    # ------------------------------------------------------------------
    # Core publish
    # ------------------------------------------------------------------

    def publish_behavior(
        self,
        event: Dict[str, Any],
        validate: bool = True,
        deduplicate: bool = True,
    ) -> bool:
        """
        Validate and enqueue a single behavior event for publishing.

        Args:
            event       : Raw behavior dict
            validate    : Run schema + domain validation
            deduplicate : Skip duplicate events within the dedup window

        Returns:
            True if accepted (queued), False if rejected/dropped
        """
        try:
            if validate:
                result = validate_event(event, "behavior")
                if not result.is_valid:
                    _log.warning(f"Behavior validation failed: {result.errors}")
                    MESSAGES_PRODUCED.labels(topic=self.topic, status="validation_error").inc()
                    return False
                bev = result.event
            else:
                bev = BehaviorEvent(**event)

            # Sampling
            if not self._should_sample():
                self._sampled_out += 1
                return True   # intentional drop, not a failure

            # Deduplication
            if deduplicate:
                fp = self._event_fingerprint(bev)
                if self._is_duplicate(fp):
                    self._duplicates += 1
                    return True   # silently drop duplicate

            envelope = build_envelope(
                event_type=f"behavior.{bev.behavior_type.value}",
                payload=bev.model_dump() if hasattr(bev, "model_dump") else bev.dict(),
                source=self.source_name,
                correlation_id=bev.session_id,
            )

            with self._lock:
                self._buffer.append(envelope)
                if len(self._buffer) >= self.buffer_size:
                    self._flush_buffer_locked()

            return True

        except Exception as exc:
            self._failed += 1
            MESSAGES_PRODUCED.labels(topic=self.topic, status="error").inc()
            _log.error(f"Failed to enqueue behavior event: {exc}")
            return False

    def _flush_buffer(self):
        with self._lock:
            self._flush_buffer_locked()

    def _flush_buffer_locked(self):
        """Flush buffered events to Kafka (must hold self._lock)."""
        if not self._buffer:
            return

        batch = list(self._buffer)
        self._buffer.clear()

        for envelope in batch:
            raw_bytes = None
            try:
                payload = envelope.get("payload", {})
                key = (payload.get("customer_id") or payload.get("session_id") or "anon").encode("utf-8")
                raw_bytes = serialize_message(envelope)
                t0 = time.perf_counter()

                def _send(env=envelope, k=key):
                    if self._producer:
                        return self._producer.send(
                            self.topic, value=env, key=k,
                            headers=[("event_type", b"behavior")]
                        ).get(timeout=10)
                    _log.info(f"[DRY-RUN] behavior event {env.get('event_id')}")
                    return True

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

            except Exception as exc:
                self._failed += 1
                MESSAGES_PRODUCED.labels(topic=self.topic, status="error").inc()
                if self._dlq_pol.enabled and self._producer:
                    publish_to_dlq(
                        self._producer, self.dlq_topic, self.topic, raw_bytes, exc
                    )
                    self._dlq_count += 1

    def publish_session(self, events: List[Dict[str, Any]], validate: bool = True) -> int:
        """Publish an entire session's events. Returns count of accepted events."""
        accepted = 0
        for ev in events:
            if self.publish_behavior(ev, validate=validate):
                accepted += 1
        return accepted

    def stats(self) -> Dict[str, Any]:
        return {
            "topic":       self.topic,
            "published":   self._published,
            "failed":      self._failed,
            "dlq":         self._dlq_count,
            "duplicates":  self._duplicates,
            "sampled_out": self._sampled_out,
            "buffer_size": len(self._buffer),
        }

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *_):
        self.close()


# ---------------------------------------------------------------------------
# CLI simulation
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import random

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
    )

    behavior_types = [bt.value for bt in BehaviorType]

    def _random_event(i: int) -> Dict[str, Any]:
        session = f"SESS_{random.randint(1, 1000):04d}"
        btype   = random.choice(behavior_types)
        return {
            "session_id":    session,
            "customer_id":   f"CUST_{random.randint(1, 5000):04d}" if random.random() > 0.3 else None,
            "anonymous_id":  f"ANON_{random.randint(1, 99999)}" if random.random() > 0.7 else None,
            "behavior_type": btype,
            "product_id":    f"PROD_{random.randint(1000, 9999)}" if btype in ("product_view", "add_to_cart") else None,
            "search_query":  f"query_{i}" if btype == "search" else None,
            "page_url":      f"https://shop.example.com/page/{i}",
            "device_type":   random.choice(["mobile", "desktop", "tablet"]),
            "duration_s":    round(random.uniform(1, 300), 1),
        }

    print("Starting BehaviorProducer simulation …")
    with BehaviorProducer(sample_rate=1.0) as producer:
        for i in range(10000):
            producer.publish_behavior(_random_event(i))
            time.sleep(0.1)
