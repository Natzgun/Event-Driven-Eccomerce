from enum import Enum
from typing import Dict, Any

class ProfileType(str, Enum):
    COMPULSIVE = "COMPULSIVE_BUYER"
    COMPARISON = "COMPARISON_SHOPPER"
    NIGHT_OWL = "NIGHT_BUYER"
    PREMIUM = "PREMIUM_CUSTOMER"
    FREQUENT = "FREQUENT_CUSTOMER"
    EXPLORER = "EXPLORER"
    INDECISIVE = "INDECISIVE"
    SEASONAL = "SEASONAL_SHOPPER"

# Define base parameters for each profile
PROFILES: Dict[ProfileType, Dict[str, Any]] = {
    ProfileType.COMPULSIVE: {
        "views_per_session": (1, 3),
        "purchase_probability": 0.85,
        "action_delay_seconds": (1, 5), # fast
    },
    ProfileType.COMPARISON: {
        "views_per_session": (5, 12),
        "purchase_probability": 0.25,
        "action_delay_seconds": (10, 30),
    },
    ProfileType.NIGHT_OWL: {
        "views_per_session": (3, 8),
        "purchase_probability": 0.35,
        "action_delay_seconds": (5, 15),
    },
    ProfileType.PREMIUM: {
        "views_per_session": (2, 6),
        "purchase_probability": 0.45,
        "action_delay_seconds": (10, 20),
    },
    ProfileType.FREQUENT: {
        "views_per_session": (2, 7),
        "purchase_probability": 0.65,
        "action_delay_seconds": (5, 15),
    },
    ProfileType.EXPLORER: {
        "views_per_session": (10, 25),
        "purchase_probability": 0.00,
        "action_delay_seconds": (5, 15),
    },
    ProfileType.INDECISIVE: {
        "views_per_session": (4, 10),
        "purchase_probability": 0.15,
        "action_delay_seconds": (10, 25),
    },
    ProfileType.SEASONAL: {
        "views_per_session": (3, 8),
        "purchase_probability": 0.30, # altered significantly by scenario
        "action_delay_seconds": (5, 20),
    }
}
