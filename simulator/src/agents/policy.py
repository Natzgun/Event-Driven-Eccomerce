import random
from typing import Dict, Any, Tuple, Optional
from datetime import datetime, timedelta
from .base import Agent, AgentState
from .profiles import PROFILES, ProfileType

def get_next_action(agent: Agent, current_time: datetime, scenario_config: Dict[str, Any], catalog: list, engine_ref: Any = None) -> Tuple[str, Optional[Dict[str, Any]], datetime]:
    """
    Returns (event_type, payload_kwargs, next_action_time)
    """
    profile = PROFILES[ProfileType(agent.profile_type)]
    
    # Calculate delay based on profile
    delay_min, delay_max = profile["action_delay_seconds"]
    delay = timedelta(seconds=random.randint(delay_min, delay_max))
    next_time = current_time + delay
    
    if agent.state == AgentState.IDLE:
        # Action: LOGIN
        agent.start_session()
        return "LOGIN", None, next_time
        
    elif agent.state == AgentState.BROWSING:
        # Reached limit of views?
        min_v, max_v = profile["views_per_session"]
        target_views = random.randint(min_v, max_v)
        
        if agent.views_this_session >= target_views:
            # Decide if go to cart or logout
            base_prob = profile["purchase_probability"]
            actual_prob = base_prob * scenario_config.get("purchase_multiplier", 1.0)
            
            if random.random() < actual_prob:
                # Add to cart
                agent.state = AgentState.CART
                prod = random.choice(catalog)
                agent.add_to_cart(prod["product_id"])
                return "ADD_TO_CART", {"product_id": prod["product_id"], "quantity": 1}, next_time
            else:
                agent.state = AgentState.COMPLETED
                return "LOGOUT", None, next_time
        else:
            # View or search
            agent.views_this_session += 1
            action = random.choices(["VIEW_PRODUCT", "SEARCH_PRODUCT", "COMPARE_PRODUCTS"], weights=[0.7, 0.2, 0.1])[0]
            prod = random.choice(catalog)
            
            payload = {}
            if action in ["VIEW_PRODUCT", "COMPARE_PRODUCTS"]:
                payload["product_id"] = prod["product_id"]
                
            return action, payload, next_time

    elif agent.state == AgentState.CART:
        # Go to checkout or remove from cart (indecisive)
        if agent.profile_type == ProfileType.INDECISIVE.value and random.random() < 0.4 and len(agent.cart) > 0:
            prod_id = list(agent.cart.keys())[0]
            agent.remove_from_cart(prod_id)
            if not agent.cart:
                agent.state = AgentState.BROWSING
            return "REMOVE_FROM_CART", {"product_id": prod_id, "quantity": 1}, next_time
            
        agent.state = AgentState.CHECKOUT
        return "START_CHECKOUT", None, next_time

    elif agent.state == AgentState.CHECKOUT:
        rejection_rate = scenario_config.get("payment_rejection_rate", 0.05)
        if random.random() < rejection_rate:
            agent.state = AgentState.CART
            return "PAYMENT_REJECTED", None, next_time
        else:
            agent.state = AgentState.COMPLETED
            # In a real implementation we would iterate the cart and produce one purchase per item or similar,
            # but the contract requires product_id on PURCHASE. We will emit one purchase event for the first item for simplicity,
            # or we could emit multiple events.
            prod_id = list(agent.cart.keys())[0]
            qty = agent.cart[prod_id]
            return "PURCHASE", {"product_id": prod_id, "quantity": qty}, next_time
            
    elif agent.state == AgentState.COMPLETED:
        # Agent is done, recycle to a new customer to maintain oscillating load
        if engine_ref:
            engine_ref.global_user_counter += 1
            new_user_id = f"USR{engine_ref.global_user_counter:05d}"
        else:
            new_user_id = f"USR_{random.randint(10000, 99999)}"
            
        profiles = list(ProfileType)
        new_profile = random.choice(profiles).value
        agent.reset_as_new_customer(new_user_id, new_profile)
        
        short_delay = timedelta(seconds=random.randint(15, 60))
        return None, None, current_time + short_delay

    return None, None, current_time + timedelta(seconds=10)
