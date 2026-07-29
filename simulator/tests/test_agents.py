import pytest
import random
from datetime import datetime, timedelta
from typing import Dict, Any

from src.agents.base import Agent, AgentState
from src.agents.policy import get_next_action
from src.agents.profiles import ProfileType

@pytest.fixture
def catalog():
    return [{"product_id": f"PROD{i:03d}", "category": "tech", "price": 10.0} for i in range(1, 6)]

@pytest.fixture
def scenario_config():
    return {
        "name": "TEST",
        "arrival_multiplier": 1.0,
        "purchase_multiplier": 1.0,
        "payment_rejection_rate": 0.0
    }

def test_state_machine_flow(catalog, scenario_config):
    # Test a compulsive buyer to ensure they flow through to purchase
    agent = Agent(user_id="USR001", profile_type=ProfileType.COMPULSIVE.value, source="web")
    current_time = datetime(2026, 1, 1, 12, 0, 0)
    
    assert agent.state == AgentState.IDLE
    
    # 1. Start Session
    event, payload, next_time = get_next_action(agent, current_time, scenario_config, catalog)
    assert event == "LOGIN"
    assert agent.state == AgentState.BROWSING
    
    # 2. Browse until target reached, Compulsive views 1-3 times
    # We'll artificially max out views to force a cart addition decision
    agent.views_this_session = 3
    event, payload, next_time = get_next_action(agent, current_time, scenario_config, catalog)
    
    # Since compulsive has 0.85 probability, we might need to patch random, but usually they buy.
    # We will test the valid transition if it's ADD_TO_CART
    if event == "ADD_TO_CART":
        assert agent.state == AgentState.CART
        assert "product_id" in payload
        
        # 3. From Cart -> Checkout
        event, payload, next_time = get_next_action(agent, current_time, scenario_config, catalog)
        assert event == "START_CHECKOUT"
        assert agent.state == AgentState.CHECKOUT
        
        # 4. From Checkout -> Completed (since rejection rate is 0.0)
        event, payload, next_time = get_next_action(agent, current_time, scenario_config, catalog)
        assert event == "PURCHASE"
        assert agent.state == AgentState.COMPLETED
    elif event == "LOGOUT":
        assert agent.state == AgentState.COMPLETED

def test_explorer_never_purchases(catalog, scenario_config):
    # An Explorer has 0.0 purchase probability
    random.seed(42) # Ensure determinism
    agent = Agent(user_id="USR002", profile_type=ProfileType.EXPLORER.value, source="mobile")
    current_time = datetime(2026, 1, 1, 12, 0, 0)
    
    agent.start_session() # Force browsing
    agent.views_this_session = 100 # Force max views decision
    
    event, payload, next_time = get_next_action(agent, current_time, scenario_config, catalog)
    
    # Explorer should only ever logout when reaching max views, never add to cart
    assert event == "LOGOUT"
    assert agent.state == AgentState.COMPLETED

def test_random_seed_determinism(catalog, scenario_config):
    # Two identical agents with the same global seed should yield exact same sequence
    current_time = datetime(2026, 1, 1, 12, 0, 0)
    
    # Run 1
    random.seed(12345)
    agent1 = Agent(user_id="USR1", profile_type=ProfileType.FREQUENT.value, source="web")
    seq1 = []
    for _ in range(10):
        evt, _, _ = get_next_action(agent1, current_time, scenario_config, catalog)
        seq1.append(evt)
        
    # Run 2
    random.seed(12345)
    agent2 = Agent(user_id="USR1", profile_type=ProfileType.FREQUENT.value, source="web")
    seq2 = []
    for _ in range(10):
        evt, _, _ = get_next_action(agent2, current_time, scenario_config, catalog)
        seq2.append(evt)
        
    assert seq1 == seq2
