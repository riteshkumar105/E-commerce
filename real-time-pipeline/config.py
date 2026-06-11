"""
Kafka Pipeline Configuration
Centralised settings for brokers, topics, consumers, producers, retry and DLQ policies.
"""

import os
from dataclasses import dataclass, field
from typing import List, Dict, Any

# ---------------------------------------------------------------------------
# Broker settings
# ---------------------------------------------------------------------------
KAFKA_BOOTSTRAP_SERVERS: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
SCHEMA_REGISTRY_URL: str = os.getenv("SCHEMA_REGISTRY_URL", "http://localhost:8081")

# ---------------------------------------------------------------------------
# Topic names
# ---------------------------------------------------------------------------
TOPICS: Dict[str, str] = {
    # Producers → Kafka
    "ORDERS":               "ecom.orders.raw",
    "BEHAVIOR":             "ecom.behavior.raw",
    "EXTERNAL_DATA":        "ecom.external.raw",

    # Consumers read from
    "ORDERS_PROCESSED":     "ecom.orders.processed",
    "BEHAVIOR_PROCESSED":   "ecom.behavior.processed",

    # Forecast trigger
    "FORECAST_TRIGGER":     "ecom.forecast.trigger",
    "FORECAST_RESULTS":     "ecom.forecast.results",

    # Dead-letter queues
    "DLQ_ORDERS":           "ecom.dlq.orders",
    "DLQ_BEHAVIOR":         "ecom.dlq.behavior",
    "DLQ_EXTERNAL":         "ecom.dlq.external",
    "DLQ_FORECAST":         "ecom.dlq.forecast",
}

# ---------------------------------------------------------------------------
# Partitions / replication
# ---------------------------------------------------------------------------
TOPIC_CONFIG: Dict[str, Dict[str, Any]] = {
    TOPICS["ORDERS"]:           {"num_partitions": 6,  "replication_factor": 1},
    TOPICS["BEHAVIOR"]:         {"num_partitions": 12, "replication_factor": 1},
    TOPICS["EXTERNAL_DATA"]:    {"num_partitions": 3,  "replication_factor": 1},
    TOPICS["ORDERS_PROCESSED"]: {"num_partitions": 6,  "replication_factor": 1},
    TOPICS["FORECAST_TRIGGER"]: {"num_partitions": 3,  "replication_factor": 1},
    TOPICS["FORECAST_RESULTS"]: {"num_partitions": 3,  "replication_factor": 1},
    TOPICS["DLQ_ORDERS"]:       {"num_partitions": 2,  "replication_factor": 1},
    TOPICS["DLQ_BEHAVIOR"]:     {"num_partitions": 2,  "replication_factor": 1},
    TOPICS["DLQ_EXTERNAL"]:     {"num_partitions": 2,  "replication_factor": 1},
    TOPICS["DLQ_FORECAST"]:     {"num_partitions": 2,  "replication_factor": 1},
}

# ---------------------------------------------------------------------------
# Producer defaults
# ---------------------------------------------------------------------------
PRODUCER_CONFIG: Dict[str, Any] = {
    "bootstrap_servers":    KAFKA_BOOTSTRAP_SERVERS,
    "acks":                 "all",           # strongest durability guarantee
    "retries":              5,
    "retry_backoff_ms":     300,
    "linger_ms":            10,
    "batch_size":           65536,           # 64 KB
    "compression_type":     "snappy",
    "enable_idempotence":   True,
    "max_in_flight_requests_per_connection": 5,
}

# ---------------------------------------------------------------------------
# Consumer defaults
# ---------------------------------------------------------------------------
CONSUMER_CONFIG: Dict[str, Any] = {
    "bootstrap_servers":    KAFKA_BOOTSTRAP_SERVERS,
    "auto_offset_reset":    "earliest",
    "enable_auto_commit":   False,           # manual commit after processing
    "max_poll_records":     500,
    "session_timeout_ms":   30_000,
    "heartbeat_interval_ms": 10_000,
    "fetch_max_bytes":      52_428_800,      # 50 MB
}

# ---------------------------------------------------------------------------
# Retry policy
# ---------------------------------------------------------------------------
@dataclass
class RetryPolicy:
    max_retries:     int   = 3
    initial_delay_s: float = 1.0
    backoff_factor:  float = 2.0      # exponential back-off
    max_delay_s:     float = 60.0
    jitter:          bool  = True

DEFAULT_RETRY_POLICY = RetryPolicy()

# ---------------------------------------------------------------------------
# Dead-letter queue policy
# ---------------------------------------------------------------------------
@dataclass
class DLQPolicy:
    enabled:             bool = True
    include_stack_trace: bool = True
    include_raw_payload: bool = True
    max_payload_bytes:   int  = 1_048_576   # 1 MB cap in DLQ message

DEFAULT_DLQ_POLICY = DLQPolicy()

# ---------------------------------------------------------------------------
# Consumer group IDs
# ---------------------------------------------------------------------------
CONSUMER_GROUPS: Dict[str, str] = {
    "ORDERS":   "ecom-orders-consumer-group",
    "BEHAVIOR": "ecom-behavior-consumer-group",
    "FORECAST": "ecom-forecast-trigger-group",
}

# ---------------------------------------------------------------------------
# Monitoring / metrics
# ---------------------------------------------------------------------------
METRICS_PORT: int   = int(os.getenv("METRICS_PORT", "9090"))
ENABLE_METRICS: bool = os.getenv("ENABLE_METRICS", "true").lower() == "true"

# ---------------------------------------------------------------------------
# Forecast trigger thresholds
# ---------------------------------------------------------------------------
FORECAST_TRIGGER_THRESHOLDS: Dict[str, Any] = {
    "min_new_orders_for_trigger": 100,   # trigger retrain after N new orders
    "min_trigger_interval_s":     3600,  # at most once per hour
    "trigger_on_drift":           True,
}
