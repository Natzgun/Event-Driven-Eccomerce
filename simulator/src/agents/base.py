import uuid
from enum import Enum
from typing import Optional, List, Dict
from datetime import datetime

class AgentState(str, Enum):
    IDLE = "IDLE"
    BROWSING = "BROWSING"
    CART = "CART"
    CHECKOUT = "CHECKOUT"
    COMPLETED = "COMPLETED"

class Agent:
    def __init__(self, user_id: str, profile_type: str, source: str):
        self.user_id = user_id
        self.profile_type = profile_type
        self.source = source
        
        self.state = AgentState.IDLE
        self.session_id: Optional[str] = None
        self.cart: Dict[str, int] = {} # product_id -> quantity
        self.views_this_session = 0
        
        # State machine tracking
        self.next_action_time: Optional[datetime] = None

    def start_session(self):
        self.session_id = f"SES_{uuid.uuid4().hex[:8]}"
        self.state = AgentState.BROWSING
        self.cart.clear()
        self.views_this_session = 0

    def add_to_cart(self, product_id: str, quantity: int = 1):
        if product_id in self.cart:
            self.cart[product_id] += quantity
        else:
            self.cart[product_id] = quantity

    def remove_from_cart(self, product_id: str, quantity: int = 1):
        if product_id in self.cart:
            self.cart[product_id] = max(0, self.cart[product_id] - quantity)
            if self.cart[product_id] == 0:
                del self.cart[product_id]

    def reset_as_new_customer(self, new_user_id: str, new_profile_type: str):
        self.user_id = new_user_id
        self.profile_type = new_profile_type
        
        self.state = AgentState.IDLE
        self.session_id = None
        self.cart.clear()
        self.views_this_session = 0
        self.next_action_time = None
