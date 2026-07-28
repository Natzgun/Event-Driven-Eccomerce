import pytest
from datetime import datetime, timezone
from pydantic import ValidationError
from app.schemas.events import IncomingEvent, EventBatchRequest, EnrichedEvent

def test_valid_incoming_event():
    event_data = {
        "user_id": "u1",
        "session_id": "s1",
        "event_type": "LOGIN",
        "source": "web",
        "occurred_at": datetime.now(timezone.utc).isoformat()
    }
    event = IncomingEvent(**event_data)
    assert event.event_type == "LOGIN"

def test_purchase_requires_product_id():
    event_data = {
        "user_id": "u1",
        "session_id": "s1",
        "event_type": "PURCHASE",
        "source": "web",
        "occurred_at": datetime.now(timezone.utc).isoformat()
    }
    with pytest.raises(ValidationError):
        IncomingEvent(**event_data)

def test_add_to_cart_requires_product_id():
    event_data = {
        "user_id": "u1",
        "session_id": "s1",
        "event_type": "ADD_TO_CART",
        "source": "web",
        "occurred_at": datetime.now(timezone.utc).isoformat()
    }
    with pytest.raises(ValidationError):
        IncomingEvent(**event_data)


def test_identifiers_and_quantity_must_be_valid():
    with pytest.raises(ValidationError):
        IncomingEvent(
            user_id="",
            session_id="s1",
            event_type="VIEW_PRODUCT",
            source="web",
            product_id="PROD001",
            quantity=0,
            occurred_at=datetime.now(timezone.utc).isoformat(),
        )

def test_event_batch_request():
    event_data = {
        "user_id": "u1",
        "session_id": "s1",
        "event_type": "VIEW_PRODUCT",
        "source": "mobile",
        "product_id": "PROD001",
        "occurred_at": datetime.now(timezone.utc).isoformat()
    }
    batch_data = {
        "events": [event_data, event_data]
    }
    batch = EventBatchRequest(**batch_data)
    assert len(batch.events) == 2

def test_enriched_event_has_event_id():
    now = datetime.now(timezone.utc)
    enriched = EnrichedEvent(
        event_time=now,
        ingested_at=now,
        user_id="u1",
        session_id="s1",
        event_type="LOGIN",
        source="web",
        scenario="BASELINE"
    )
    assert enriched.event_id is not None
    assert isinstance(enriched.event_id, str)
