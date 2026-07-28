from pydantic import BaseModel, Field
from typing import Literal, Optional, Any
from datetime import datetime

class MetricUpdate(BaseModel):
    schema_version: int = 1
    message_type: Literal["METRIC_UPDATE"]
    metric: str
    dimension: str
    value: float
    window_start: Optional[datetime] = None
    window_end: Optional[datetime] = None
    scenario: str = "BASELINE"
    extra: Optional[dict] = None

class AudienceMembership(BaseModel):
    message_type: Literal["AUDIENCE_MEMBERSHIP"]
    user_id: str
    audience: str
    action: Literal["ENTER", "UPDATE", "EXIT"]
    event_time: datetime
    reason: Optional[dict] = None

class AlertEvent(BaseModel):
    message_type: Literal["ALERT"]
    alert_type: str
    severity: Literal["INFO", "WARNING", "CRITICAL"]
    description: str
    value: Optional[float] = None
    threshold: Optional[float] = None
    timestamp: datetime

class DashboardSnapshot(BaseModel):
    schema_version: int = 1
    active_users: int = 0
    events_per_second: float = 0.0
    events_by_type: dict[str, int] = Field(default_factory=dict)
    events_by_source: dict[str, int] = Field(default_factory=dict)
    audiences: dict[str, int] = Field(default_factory=dict)
    top_viewed_products: list[dict] = Field(default_factory=list)
    top_purchased_products: list[dict] = Field(default_factory=list)
    purchases_by_region: dict[str, dict] = Field(default_factory=dict)
    temporal_trend: list[dict] = Field(default_factory=list)
    conversion_rate: float = 0.0
    purchases_count: int = 0
    revenue: float = 0.0
    alerts: list[dict] = Field(default_factory=list)
    virtual_time: Optional[datetime] = None
    last_updated: Optional[datetime] = None
    scenario: str = "BASELINE"
    data_status: Literal["EMPTY", "LIVE"] = "EMPTY"
