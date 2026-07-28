"""
Data classes for the PyFlink job.
CustomerEvent mirrors the EnrichedEvent schema from the FastAPI backend.
event_time and ingested_at are stored as epoch milliseconds internally.
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CustomerEvent:
    event_id: str
    schema_version: int
    event_time: int       # epoch millis — converted from ISO in job.py parse_event
    ingested_at: int      # epoch millis — converted from ISO in job.py parse_event
    user_id: str
    session_id: str
    event_type: str
    source: str
    product_id: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = None
    quantity: Optional[int] = None
    amount: float = 0.0
    city: Optional[str] = None
    scenario: str = "BASELINE"


@dataclass
class MetricMessage:
    message_type: str      # "METRIC_UPDATE"
    metric: str
    dimension: str
    value: float
    window_start: Optional[str] = None  # ISO format
    window_end: Optional[str] = None
    extra: Optional[dict] = None


@dataclass
class AudienceMessage:
    message_type: str      # "AUDIENCE_MEMBERSHIP"
    user_id: str
    audience: str
    action: str            # ENTER | UPDATE | EXIT
    event_time: str        # ISO format
    reason: Optional[dict] = None


@dataclass
class AlertMessage:
    message_type: str      # "ALERT"
    alert_type: str
    severity: str          # INFO | WARNING | CRITICAL
    description: str
    value: Optional[float] = None
    threshold: Optional[float] = None
    timestamp: str = ""    # ISO format
