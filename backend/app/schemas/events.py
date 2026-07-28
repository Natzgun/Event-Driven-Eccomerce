from pydantic import BaseModel, Field, model_validator
from typing import Literal, Optional
from datetime import datetime
import uuid

EventType = Literal[
    "LOGIN", "LOGOUT", "SEARCH_PRODUCT", "VIEW_PRODUCT", "COMPARE_PRODUCTS",
    "ADD_TO_CART", "REMOVE_FROM_CART", "START_CHECKOUT", "PURCHASE", "PAYMENT_REJECTED"
]

SourceType = Literal["web", "mobile", "pos"]

class IncomingEvent(BaseModel):
    user_id: str = Field(min_length=1)
    session_id: str = Field(min_length=1)
    event_type: EventType
    source: SourceType
    product_id: Optional[str] = Field(default=None, min_length=1)
    quantity: Optional[int] = Field(default=None, ge=1)
    city: Optional[str] = None
    scenario: str = "BASELINE"
    occurred_at: datetime

    @model_validator(mode='after')
    def validate_event_rules(self):
        # PURCHASE requires product_id
        if self.event_type == 'PURCHASE' and not self.product_id:
            raise ValueError('PURCHASE requires product_id')
        # ADD_TO_CART requires product_id
        if self.event_type == 'ADD_TO_CART' and not self.product_id:
            raise ValueError('ADD_TO_CART requires product_id')
        return self

class EnrichedEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    schema_version: int = 1
    event_time: datetime
    ingested_at: datetime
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
    scenario: str

class EventBatchRequest(BaseModel):
    events: list[IncomingEvent]

class EventResponse(BaseModel):
    accepted: int
    rejected: int
    event_ids: list[str]
