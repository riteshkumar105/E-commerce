"""
Event Schemas & Validators
Pydantic models for all pipeline events with strict validation.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from datetime import datetime, timezone
from enum import Enum
import uuid

try:
    from pydantic import BaseModel, Field, field_validator, model_validator
    PYDANTIC_V2 = True
except ImportError:
    from pydantic import BaseModel, Field, validator as field_validator
    PYDANTIC_V2 = False


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class OrderStatus(str, Enum):
    CREATED    = "created"
    CONFIRMED  = "confirmed"
    SHIPPED    = "shipped"
    DELIVERED  = "delivered"
    CANCELLED  = "cancelled"
    RETURNED   = "returned"


class BehaviorType(str, Enum):
    PAGE_VIEW      = "page_view"
    PRODUCT_VIEW   = "product_view"
    ADD_TO_CART    = "add_to_cart"
    REMOVE_CART    = "remove_from_cart"
    WISHLIST       = "wishlist"
    SEARCH         = "search"
    PURCHASE       = "purchase"
    REVIEW         = "review"
    SHARE          = "share"
    CLICK          = "click"


class ExternalDataType(str, Enum):
    WEATHER        = "weather"
    ECONOMIC       = "economic_indicator"
    SOCIAL_TREND   = "social_trend"
    COMPETITOR     = "competitor_price"
    INVENTORY      = "inventory_update"
    PROMOTION      = "promotion"


class ForecastTriggerReason(str, Enum):
    ORDER_VOLUME_THRESHOLD = "order_volume_threshold"
    DRIFT_DETECTED         = "drift_detected"
    SCHEDULED              = "scheduled"
    MANUAL                 = "manual"


# ---------------------------------------------------------------------------
# Common base
# ---------------------------------------------------------------------------

class BaseEvent(BaseModel):
    event_id:       str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type:     str
    schema_version: str = "1.0"
    source:         str = "unknown"
    timestamp:      str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    correlation_id: Optional[str] = None


# ---------------------------------------------------------------------------
# Order Events
# ---------------------------------------------------------------------------

class OrderItem(BaseModel):
    product_id:    str
    product_name:  Optional[str] = None
    category:      Optional[str] = None
    quantity:      int   = Field(..., ge=1)
    unit_price:    float = Field(..., ge=0.0)
    discount:      float = Field(default=0.0, ge=0.0, le=1.0)

    @property
    def line_total(self) -> float:
        return round(self.quantity * self.unit_price * (1 - self.discount), 2)


class OrderEvent(BaseEvent):
    event_type: str = "order.created"

    order_id:    str
    customer_id: str
    seller_id:   Optional[str] = None
    status:      OrderStatus = OrderStatus.CREATED
    items:       List[OrderItem] = Field(..., min_length=1)

    payment_method:   Optional[str] = None
    payment_value:    Optional[float] = Field(default=None, ge=0.0)
    freight_value:    Optional[float] = Field(default=None, ge=0.0)
    purchase_timestamp: Optional[str] = None

    @property
    def order_total(self) -> float:
        return round(sum(i.line_total for i in self.items), 2)

    @property
    def item_count(self) -> int:
        return sum(i.quantity for i in self.items)

    def validate_event(self) -> List[str]:
        """Return a list of validation error strings (empty = valid)."""
        errors = []
        if not self.order_id:
            errors.append("order_id is required")
        if not self.customer_id:
            errors.append("customer_id is required")
        if not self.items:
            errors.append("items list cannot be empty")
        for idx, item in enumerate(self.items):
            if item.quantity <= 0:
                errors.append(f"Item {idx}: quantity must be > 0")
            if item.unit_price < 0:
                errors.append(f"Item {idx}: unit_price must be >= 0")
        return errors


# ---------------------------------------------------------------------------
# Behaviour Events
# ---------------------------------------------------------------------------

class BehaviorEvent(BaseEvent):
    event_type: str = "behavior.tracked"

    session_id:    str
    customer_id:   Optional[str] = None
    anonymous_id:  Optional[str] = None
    behavior_type: BehaviorType
    product_id:    Optional[str] = None
    category:      Optional[str] = None
    search_query:  Optional[str] = None
    page_url:      Optional[str] = None
    referrer:      Optional[str] = None
    device_type:   Optional[str] = None   # "mobile" | "desktop" | "tablet"
    user_agent:    Optional[str] = None
    ip_address:    Optional[str] = None
    duration_s:    Optional[float] = Field(default=None, ge=0.0)
    metadata:      Optional[Dict[str, Any]] = None

    def validate_event(self) -> List[str]:
        errors = []
        if not self.session_id:
            errors.append("session_id is required")
        if not self.customer_id and not self.anonymous_id:
            errors.append("Either customer_id or anonymous_id is required")
        if self.behavior_type == BehaviorType.PRODUCT_VIEW and not self.product_id:
            errors.append("product_id is required for PRODUCT_VIEW events")
        if self.behavior_type == BehaviorType.SEARCH and not self.search_query:
            errors.append("search_query is required for SEARCH events")
        return errors


# ---------------------------------------------------------------------------
# External Data Events
# ---------------------------------------------------------------------------

class ExternalDataEvent(BaseEvent):
    event_type: str = "external.data"

    data_type:   ExternalDataType
    region:      Optional[str] = None
    category:    Optional[str] = None
    data:        Dict[str, Any] = Field(..., min_length=1)
    data_source: Optional[str] = None
    valid_until: Optional[str] = None   # ISO-8601

    def validate_event(self) -> List[str]:
        errors = []
        if not self.data:
            errors.append("data payload is required")
        return errors


# ---------------------------------------------------------------------------
# Forecast Trigger Events
# ---------------------------------------------------------------------------

class ForecastTriggerEvent(BaseEvent):
    event_type: str = "forecast.trigger"

    trigger_reason:  ForecastTriggerReason
    product_ids:     Optional[List[str]] = None   # None = all products
    category:        Optional[str] = None
    new_order_count: Optional[int] = None
    drift_score:     Optional[float] = None
    priority:        int = Field(default=5, ge=1, le=10)   # 10 = highest
    requested_by:    str = "system"

    def validate_event(self) -> List[str]:
        return []


# ---------------------------------------------------------------------------
# Validation helper (works with any event that has validate_event())
# ---------------------------------------------------------------------------

class ValidationResult:
    def __init__(self, is_valid: bool, errors: List[str], event: Optional[BaseEvent] = None):
        self.is_valid = is_valid
        self.errors   = errors
        self.event    = event

    def __repr__(self):
        return f"ValidationResult(is_valid={self.is_valid}, errors={self.errors})"


def validate_event(raw: Dict[str, Any], event_type: str) -> ValidationResult:
    """
    Deserialise and validate a raw dict into the appropriate event model.

    Args:
        raw        : Decoded message payload (may or may not be an envelope)
        event_type : One of 'order' | 'behavior' | 'external' | 'forecast_trigger'

    Returns:
        ValidationResult
    """
    # Support enveloped messages
    payload = raw.get("payload", raw)

    event_map = {
        "order":            OrderEvent,
        "behavior":         BehaviorEvent,
        "external":         ExternalDataEvent,
        "forecast_trigger": ForecastTriggerEvent,
    }

    cls = event_map.get(event_type)
    if cls is None:
        return ValidationResult(False, [f"Unknown event_type: {event_type}"])

    try:
        obj = cls(**payload)
        domain_errors = obj.validate_event() if hasattr(obj, "validate_event") else []
        if domain_errors:
            return ValidationResult(False, domain_errors, obj)
        return ValidationResult(True, [], obj)
    except Exception as exc:
        return ValidationResult(False, [str(exc)])
