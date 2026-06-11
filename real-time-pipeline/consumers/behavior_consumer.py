"""
Behavior Consumer
Consumes click-stream events from Kafka, builds real-time
customer session profiles, aggregates feature vectors for
downstream ML models, and routes invalid events to DLQ.
"""

import json
import logging
import signal
import sys
import time
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set
from datetime import datetime, timezone
from collections import defaultdict, deque

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from config import (
    CONSUMER_CONFIG, TOPICS, CONSUMER_GROUPS, DEFAULT_RETRY_POLICY,
    DEFAULT_DLQ_POLICY, KAFKA_BOOTSTRAP_SERVERS,
)
from utils.pipeline_utils import (
    deserialize_message, extract_payload, serialize_message, build_envelope,
    publish_to_dlq, MESSAGES_CONSUMED, PROCESSING_LATENCY,
    start_metrics_server, PipelineLogger, KAFKA_AVAILABLE,
)
from utils.schemas import BehaviorEvent, BehaviorType, validate_event

logger = PipelineLogger(__name__)
_log = logging.getLogger(__name__)

if KAFKA_AVAILABLE:
    from kafka import KafkaConsumer, KafkaProducer


# ---------------------------------------------------------------------------
# Session aggregator
# ---------------------------------------------------------------------------

class SessionProfile:
    """
    In-memory aggregation of a single user session.
    Used to build real-time feature vectors for the ML layer.
    """
    def __init__(self, session_id: str, customer_id: Optional[str] = None):
        self.session_id   = session_id
        self.customer_id  = customer_id
        self.events:       List[Dict[str, Any]] = []
        self.page_views:   int = 0
        self.product_views: Set[str] = set()
        self.cart_adds:    int = 0
        self.searches:     List[str] = []
        self.total_duration_s: float = 0.0
        self.started_at:   str = datetime.now(timezone.utc).isoformat()
        self.updated_at:   str = self.started_at

    def ingest(self, event: BehaviorEvent):
        """Update session profile from a new event."""
        self.events.append(event.model_dump() if hasattr(event, "model_dump") else event.dict())
        self.updated_at = datetime.now(timezone.utc).isoformat()
        bt = event.behavior_type
        if bt == BehaviorType.PAGE_VIEW:
            self.page_views += 1
        elif bt == BehaviorType.PRODUCT_VIEW and event.product_id:
            self.product_views.add(event.product_id)
        elif bt == BehaviorType.ADD_TO_CART:
            self.cart_adds += 1
        elif bt == BehaviorType.SEARCH and event.search_query:
            self.searches.append(event.search_query)
        if event.duration_s:
            self.total_duration_s += event.duration_s

    def to_feature_vector(self) -> Dict[str, Any]:
        """Return a feature dict for real-time ML inference."""
        n_events = max(len(self.events), 1)
        return {
            "session_id":          self.session_id,
            "customer_id":         self.customer_id,
            "event_count":         n_events,
            "page_view_count":     self.page_views,
            "unique_products_viewed": len(self.product_views),
            "cart_add_count":      self.cart_adds,
            "search_count":        len(self.searches),
            "total_duration_s":    round(self.total_duration_s, 2),
            "avg_duration_per_event": round(self.total_duration_s / n_events, 2),
            "cart_add_rate":       round(self.cart_adds / n_events, 4),
            "product_view_rate":   round(len(self.product_views) / n_events, 4),
            "searched_terms":      self.searches[-5:],   # last 5 queries
            "viewed_products":     list(self.product_views)[:10],
            "session_started_at":  self.started_at,
            "session_updated_at":  self.updated_at,
        }


class BehaviorConsumer:
    """
    Kafka consumer for user-behavior events.

    Responsibilities:
    - Consume from `ecom.behavior.raw`
    - Validate against BehaviorEvent schema
    - Maintain per-session SessionProfile in memory
    - Emit aggregated feature vectors to `ecom.behavior.processed`
    - Call registered handlers (e.g. real-time recommendation trigger)
    - Route invalid events to DLQ
    - Manual offset commits
    - Periodic session expiry (evict idle sessions to bound memory)
    """

    def __init__(
        self,
        bootstrap_servers: str = KAFKA_BOOTSTRAP_SERVERS,
        input_topic: str = TOPICS["BEHAVIOR"],
        output_topic: str = TOPICS["BEHAVIOR_PROCESSED"],
        dlq_topic: str = TOPICS["DLQ_BEHAVIOR"],
        consumer_group: str = CONSUMER_GROUPS["BEHAVIOR"],
        handlers: Optional[List[Callable[[Dict[str, Any]], None]]] = None,
        session_ttl_s: float = 1800.0,       # 30 minutes idle session expiry
        flush_session_every_n: int = 10,     # flush profile after N events in session
        enable_metrics: bool = True,
        metrics_port: int = 9096,
    ):
        self.input_topic   = input_topic
        self.output_topic  = output_topic
        self.dlq_topic     = dlq_topic
        self.group_id      = consumer_group
        self.handlers      = handlers or []
        self.session_ttl_s = session_ttl_s
        self.flush_every_n = flush_session_every_n

        self._consumer: Optional[Any] = None
        self._producer: Optional[Any] = None
        self._running   = False
        self._lock      = threading.Lock()
        self._dlq_pol   = DEFAULT_DLQ_POLICY

        # Active sessions: {session_id -> (SessionProfile, last_seen_monotonic)}
        self._sessions: Dict[str, tuple] = {}

        # Stats
        self._processed  = 0
        self._invalid    = 0
        self._dlq_count  = 0
        self._evicted    = 0

        if enable_metrics:
            try:
                start_metrics_server(metrics_port)
            except Exception:
                pass

        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT,  self._handle_shutdown)
        _log.info(f"BehaviorConsumer initialised → topic={self.input_topic}")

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
            logger.info("behavior_consumer.connected", topic=self.input_topic)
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
            "behavior_consumer.closed",
            processed=self._processed, invalid=self._invalid, evicted=self._evicted,
        )

    def _handle_shutdown(self, signum, frame):
        self.close()
        sys.exit(0)

    def add_handler(self, handler: Callable[[Dict[str, Any]], None]):
        self.handlers.append(handler)

    # ------------------------------------------------------------------
    # Main consume loop
    # ------------------------------------------------------------------

    def consume(self, max_messages: Optional[int] = None):
        if not self._running and KAFKA_AVAILABLE:
            if not self.connect():
                return

        _log.info("Behavior consumer loop started …")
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
                    # Periodic session eviction
                    if count % 1000 == 0:
                        self._evict_idle_sessions()
            else:
                _log.info("[DRY-RUN] No Kafka – synthetic behavior processing")
                for i in range(max_messages or 3):
                    _log.info(f"[DRY-RUN] Processed synthetic behavior event {i}")
                    self._processed += 1
        except Exception as exc:
            _log.error(f"Consumer loop error: {exc}", exc_info=True)
        finally:
            self.close()

    def _process_message(self, msg):
        raw_bytes = None
        t0 = time.perf_counter()
        try:
            envelope = msg.value if isinstance(msg.value, dict) else deserialize_message(msg.value)
            payload  = extract_payload(envelope)

            # Validate
            result = validate_event(payload, "behavior")
            if not result.is_valid:
                _log.warning(f"Invalid behavior event: {result.errors}")
                self._invalid += 1
                MESSAGES_CONSUMED.labels(topic=self.input_topic, status="invalid").inc()
                self._send_to_dlq(serialize_message(envelope), ValueError(str(result.errors)))
                self._commit(msg)
                return

            bev = result.event

            # Update session profile
            with self._lock:
                session_id = bev.session_id
                if session_id not in self._sessions:
                    profile = SessionProfile(session_id, bev.customer_id)
                    self._sessions[session_id] = (profile, time.monotonic())
                else:
                    profile, _ = self._sessions[session_id]
                    self._sessions[session_id] = (profile, time.monotonic())

                profile.ingest(bev)

                # Flush profile every N events per session
                feature_vec = None
                if len(profile.events) % self.flush_every_n == 0:
                    feature_vec = profile.to_feature_vector()

            # Publish feature vector if ready
            if feature_vec:
                self._publish_features(feature_vec)
                for handler in self.handlers:
                    try:
                        handler(feature_vec)
                    except Exception as hex_:
                        _log.error(f"Handler error: {hex_}")

            self._commit(msg)
            elapsed = time.perf_counter() - t0
            PROCESSING_LATENCY.labels(topic=self.input_topic).observe(elapsed)
            MESSAGES_CONSUMED.labels(topic=self.input_topic, status="success").inc()
            self._processed += 1

        except Exception as exc:
            _log.error(f"Error processing behavior event: {exc}", exc_info=True)
            MESSAGES_CONSUMED.labels(topic=self.input_topic, status="error").inc()
            self._send_to_dlq(raw_bytes or b"", exc)
            try:
                self._commit(msg)
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Session management
    # ------------------------------------------------------------------

    def _evict_idle_sessions(self):
        """Remove sessions that have been idle longer than session_ttl_s."""
        now = time.monotonic()
        to_evict = [
            sid for sid, (_, last_seen) in self._sessions.items()
            if (now - last_seen) > self.session_ttl_s
        ]
        with self._lock:
            for sid in to_evict:
                # Flush final profile before eviction
                profile, _ = self._sessions.pop(sid, (None, None))
                if profile:
                    fv = profile.to_feature_vector()
                    self._publish_features(fv)
                    self._evicted += 1

        if to_evict:
            _log.info(f"Evicted {len(to_evict)} idle sessions. Active: {len(self._sessions)}")

    def get_session_profile(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Return the current feature vector for a session (for testing)."""
        with self._lock:
            if session_id in self._sessions:
                profile, _ = self._sessions[session_id]
                return profile.to_feature_vector()
        return None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _publish_features(self, feature_vec: Dict[str, Any]):
        if not self._producer:
            return
        try:
            envelope = build_envelope(
                event_type="behavior.features",
                payload=feature_vec,
                source="behavior-consumer",
                correlation_id=feature_vec.get("session_id"),
            )
            key = (feature_vec.get("customer_id") or feature_vec.get("session_id") or "anon").encode("utf-8")
            self._producer.send(self.output_topic, value=envelope, key=key)
        except Exception as exc:
            _log.warning(f"Failed to publish feature vector: {exc}")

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
            "input_topic":    self.input_topic,
            "group_id":       self.group_id,
            "processed":      self._processed,
            "invalid":        self._invalid,
            "dlq":            self._dlq_count,
            "active_sessions": len(self._sessions),
            "evicted_sessions": self._evicted,
        }

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *_):
        self.close()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
    )

    def _print_features(fv: Dict[str, Any]):
        print(f"  Session {fv['session_id']}: {fv['event_count']} events, "
              f"{fv['unique_products_viewed']} products viewed")

    with BehaviorConsumer(handlers=[_print_features]) as consumer:
        consumer.consume()
