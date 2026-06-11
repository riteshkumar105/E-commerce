"""
Kafka Pipeline Utilities
Shared helpers: serialisation, retry logic, DLQ publishing,
schema validation, topic admin, and Prometheus metrics.
"""

import json
import time
import uuid
import logging
import random
import hashlib
import traceback
from typing import Any, Callable, Dict, Optional, Tuple
from datetime import datetime, timezone
from pathlib import Path
import sys

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Optional dependencies – graceful import guards
# ---------------------------------------------------------------------------
try:
    from kafka import KafkaProducer, KafkaAdminClient
    from kafka.admin import NewTopic
    from kafka.errors import KafkaError, TopicAlreadyExistsError
    KAFKA_AVAILABLE = True
except ImportError:
    KAFKA_AVAILABLE = False
    logger.warning("kafka-python not installed – Kafka functionality disabled")

try:
    from prometheus_client import Counter, Histogram, Gauge, start_http_server
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    logger.warning("prometheus_client not installed – metrics disabled")

# ---------------------------------------------------------------------------
# Prometheus metrics (no-ops if prometheus not installed)
# ---------------------------------------------------------------------------
if PROMETHEUS_AVAILABLE:
    MESSAGES_PRODUCED = Counter(
        "kafka_messages_produced_total",
        "Total Kafka messages produced",
        ["topic", "status"]
    )
    MESSAGES_CONSUMED = Counter(
        "kafka_messages_consumed_total",
        "Total Kafka messages consumed",
        ["topic", "status"]
    )
    MESSAGES_DLQ = Counter(
        "kafka_messages_dlq_total",
        "Total messages sent to dead-letter queue",
        ["topic"]
    )
    PROCESSING_LATENCY = Histogram(
        "kafka_processing_latency_seconds",
        "Message processing latency",
        ["topic"],
        buckets=[0.001, 0.01, 0.1, 0.5, 1.0, 5.0, 10.0]
    )
    CONSUMER_LAG = Gauge(
        "kafka_consumer_lag",
        "Consumer lag (messages behind)",
        ["topic", "group"]
    )
    RETRY_COUNTER = Counter(
        "kafka_retry_total",
        "Total retry attempts",
        ["topic"]
    )
else:
    class _Noop:
        def labels(self, **_): return self
        def inc(self, *_): pass
        def observe(self, *_): pass
        def set(self, *_): pass
        def __call__(self, *_, **__): return self

    MESSAGES_PRODUCED = _Noop()
    MESSAGES_CONSUMED = _Noop()
    MESSAGES_DLQ = _Noop()
    PROCESSING_LATENCY = _Noop()
    CONSUMER_LAG = _Noop()
    RETRY_COUNTER = _Noop()


# ---------------------------------------------------------------------------
# Serialisation helpers
# ---------------------------------------------------------------------------

def serialize_message(payload: Dict[str, Any]) -> bytes:
    """Serialise a dict to UTF-8 JSON bytes."""
    return json.dumps(payload, default=str, ensure_ascii=False).encode("utf-8")


def deserialize_message(raw: bytes) -> Dict[str, Any]:
    """Deserialise UTF-8 JSON bytes to a dict."""
    return json.loads(raw.decode("utf-8"))


def message_key(value: str) -> bytes:
    """Generate a stable partition key from a string (e.g. customer_id)."""
    return value.encode("utf-8")


# ---------------------------------------------------------------------------
# Envelope helpers
# ---------------------------------------------------------------------------

def build_envelope(
    event_type: str,
    payload: Dict[str, Any],
    source: str = "unknown",
    schema_version: str = "1.0",
    correlation_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Wrap a raw payload in a standard event envelope.

    Schema:
        {
          "event_id":       str,          # UUID4
          "event_type":     str,          # e.g. "order.created"
          "schema_version": str,          # "1.0"
          "source":         str,          # producer identity
          "correlation_id": str | null,
          "timestamp":      str,          # ISO-8601 UTC
          "payload":        {...}
        }
    """
    return {
        "event_id":       str(uuid.uuid4()),
        "event_type":     event_type,
        "schema_version": schema_version,
        "source":         source,
        "correlation_id": correlation_id,
        "timestamp":      datetime.now(timezone.utc).isoformat(),
        "payload":        payload,
    }


def extract_payload(envelope: Dict[str, Any]) -> Dict[str, Any]:
    """Extract the inner payload from an envelope."""
    return envelope.get("payload", envelope)


# ---------------------------------------------------------------------------
# Retry logic
# ---------------------------------------------------------------------------

def with_retry(
    fn: Callable,
    max_retries: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    max_delay: float = 60.0,
    jitter: bool = True,
    topic: str = "unknown",
    exceptions: Tuple = (Exception,),
) -> Any:
    """
    Execute fn with exponential back-off retry.

    Args:
        fn             : Callable to execute
        max_retries    : Maximum number of retry attempts
        initial_delay  : First retry delay in seconds
        backoff_factor : Multiplier applied to delay each attempt
        max_delay      : Ceiling on delay
        jitter         : Add random ±20% jitter to delay
        topic          : Topic name for metrics labels
        exceptions     : Exception types that trigger a retry

    Returns:
        Return value of fn on success

    Raises:
        Last exception if all retries exhausted
    """
    delay = initial_delay
    last_exc: Optional[Exception] = None

    for attempt in range(max_retries + 1):
        try:
            return fn()
        except exceptions as exc:
            last_exc = exc
            if attempt == max_retries:
                break
            RETRY_COUNTER.labels(topic=topic).inc()
            sleep_time = min(delay, max_delay)
            if jitter:
                sleep_time *= random.uniform(0.8, 1.2)
            logger.warning(
                f"Retry {attempt + 1}/{max_retries} for topic '{topic}' "
                f"after {sleep_time:.2f}s – {type(exc).__name__}: {exc}"
            )
            time.sleep(sleep_time)
            delay *= backoff_factor

    raise last_exc


# ---------------------------------------------------------------------------
# Dead-letter queue publisher
# ---------------------------------------------------------------------------

def publish_to_dlq(
    producer,                   # KafkaProducer instance
    dlq_topic: str,
    original_topic: str,
    raw_message: Optional[bytes],
    error: Exception,
    include_stack_trace: bool = True,
    max_payload_bytes: int = 1_048_576,
) -> bool:
    """
    Send a failed message to the dead-letter queue.

    The DLQ message envelope adds:
        - original_topic
        - error_type / error_message / stack_trace
        - failed_at timestamp
        - raw_payload (truncated if > max_payload_bytes)

    Returns:
        True if successfully published, False otherwise
    """
    if producer is None:
        logger.error("DLQ publish skipped – no producer provided")
        return False

    try:
        raw_str = ""
        if raw_message:
            if len(raw_message) <= max_payload_bytes:
                raw_str = raw_message.decode("utf-8", errors="replace")
            else:
                raw_str = raw_message[:max_payload_bytes].decode("utf-8", errors="replace") + "…[TRUNCATED]"

        dlq_payload = {
            "dlq_event_id":     str(uuid.uuid4()),
            "original_topic":   original_topic,
            "failed_at":        datetime.now(timezone.utc).isoformat(),
            "error_type":       type(error).__name__,
            "error_message":    str(error),
            "stack_trace":      traceback.format_exc() if include_stack_trace else None,
            "raw_payload":      raw_str,
        }
        producer.send(dlq_topic, value=serialize_message(dlq_payload))
        producer.flush(timeout=5)
        MESSAGES_DLQ.labels(topic=original_topic).inc()
        logger.warning(f"Message sent to DLQ '{dlq_topic}': {type(error).__name__}: {error}")
        return True
    except Exception as e:
        logger.error(f"Failed to publish to DLQ '{dlq_topic}': {e}")
        return False


# ---------------------------------------------------------------------------
# Kafka Admin – topic provisioning
# ---------------------------------------------------------------------------

def ensure_topics(
    bootstrap_servers: str,
    topic_configs: Dict[str, Dict[str, Any]],
    timeout_ms: int = 15_000,
) -> Dict[str, bool]:
    """
    Create Kafka topics if they do not already exist.

    Args:
        bootstrap_servers : Kafka broker address(es)
        topic_configs     : {topic_name: {"num_partitions": N, "replication_factor": M}}
        timeout_ms        : Admin client timeout

    Returns:
        {topic_name: True if created / already exists}
    """
    if not KAFKA_AVAILABLE:
        logger.warning("Kafka not available – skipping topic creation")
        return {t: False for t in topic_configs}

    results: Dict[str, bool] = {}
    try:
        admin = KafkaAdminClient(
            bootstrap_servers=bootstrap_servers,
            client_id="ecom-topic-provisioner",
            request_timeout_ms=timeout_ms,
        )
        new_topics = [
            NewTopic(
                name=name,
                num_partitions=cfg.get("num_partitions", 3),
                replication_factor=cfg.get("replication_factor", 1),
            )
            for name, cfg in topic_configs.items()
        ]
        try:
            admin.create_topics(new_topics, validate_only=False)
            for t in topic_configs:
                results[t] = True
                logger.info(f"Topic created: {t}")
        except TopicAlreadyExistsError:
            for t in topic_configs:
                results[t] = True
        finally:
            admin.close()
    except Exception as e:
        logger.error(f"Topic provisioning failed: {e}")
        results = {t: False for t in topic_configs}
    return results


# ---------------------------------------------------------------------------
# Checksum helper (optional message integrity)
# ---------------------------------------------------------------------------

def compute_checksum(payload: Dict[str, Any]) -> str:
    """Return a SHA-256 hex digest of the JSON-serialised payload."""
    raw = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def verify_checksum(payload: Dict[str, Any], checksum: str) -> bool:
    """Verify a payload against its stored checksum."""
    return compute_checksum(payload) == checksum


# ---------------------------------------------------------------------------
# Metrics server
# ---------------------------------------------------------------------------

def start_metrics_server(port: int = 9090):
    """Start the Prometheus metrics HTTP server (idempotent)."""
    if not PROMETHEUS_AVAILABLE:
        logger.info("Prometheus not available – metrics server not started")
        return
    try:
        start_http_server(port)
        logger.info(f"Prometheus metrics server started on port {port}")
    except OSError:
        logger.info(f"Metrics server already running on port {port}")


# ---------------------------------------------------------------------------
# Structured logger helper
# ---------------------------------------------------------------------------

class PipelineLogger:
    """Structured JSON logger for pipeline events."""

    def __init__(self, name: str):
        self._log = logging.getLogger(name)

    def _emit(self, level: int, event: str, **kwargs):
        record = {
            "event":     event,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **kwargs,
        }
        self._log.log(level, json.dumps(record))

    def info(self, event: str, **kwargs):
        self._emit(logging.INFO, event, **kwargs)

    def warning(self, event: str, **kwargs):
        self._emit(logging.WARNING, event, **kwargs)

    def error(self, event: str, **kwargs):
        self._emit(logging.ERROR, event, **kwargs)

    def debug(self, event: str, **kwargs):
        self._emit(logging.DEBUG, event, **kwargs)
