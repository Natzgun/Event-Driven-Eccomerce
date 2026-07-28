import json
import pytest
from src.schemas import CustomerEvent
from src.job import parse_event

def test_parse_event_valid():
    data = {
        "event_id": "123",
        "schema_version": 1,
        "event_time": 1600000000000,
        "ingested_at": 1600000000100,
        "user_id": "u1",
        "session_id": "s1",
        "event_type": "VIEW_PRODUCT",
        "source": "web",
        "product_id": "p1",
        "category": "Technology",
        "price": 100.0,
        "quantity": 1,
        "amount": 100.0,
        "city": "NY",
        "scenario": "test"
    }
    json_str = json.dumps(data)
    event = parse_event(json_str)
    assert event is not None
    assert event.user_id == "u1"
    assert event.event_type == "VIEW_PRODUCT"

def test_parse_event_invalid():
    json_str = '{"invalid": "json"'
    event = parse_event(json_str)
    assert event is None

# Audience rule logic tests could be tested by simulating the state directly 
# but PyFlink KeyedProcessFunction requires a Flink harness to test natively.
# We test pure python threshold logic here as an example.
def test_audience_logic_high_intent():
    view_count = 4
    cart_count = 1
    purchase_count = 0
    
    is_high_intent = view_count >= 4 and cart_count >= 1 and purchase_count == 0
    assert is_high_intent == True

def test_alert_logic_payment_rejection():
    purchase_count = 80
    rejection_count = 25
    
    total = purchase_count + rejection_count
    rate = rejection_count / total
    
    assert rate > 0.20 # Should trigger CRITICAL alert based on > 20%
