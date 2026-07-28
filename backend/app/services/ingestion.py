from datetime import datetime, timezone
import uuid
from app.schemas.events import IncomingEvent, EnrichedEvent
from app.infrastructure.kafka.producer_registry import ProducerRegistry

PRODUCT_CATALOG = {
    "PROD001": {"category": "technology", "price": 2499.90},
    "PROD002": {"category": "technology", "price": 899.90},
    "PROD003": {"category": "technology", "price": 3999.00},
    "PROD004": {"category": "clothing", "price": 149.90},
    "PROD005": {"category": "clothing", "price": 89.90},
    "PROD006": {"category": "home", "price": 599.90},
    "PROD007": {"category": "home", "price": 1299.00},
    "PROD008": {"category": "gifts", "price": 199.90},
    "PROD009": {"category": "gifts", "price": 79.90},
    "PROD010": {"category": "technology", "price": 5999.00},
    "PROD011": {"category": "clothing", "price": 299.90},
    "PROD012": {"category": "home", "price": 449.90},
    "PROD013": {"category": "gifts", "price": 129.90},
    "PROD014": {"category": "technology", "price": 1799.90},
    "PROD015": {"category": "regional", "price": 59.90},
    "PROD016": {"category": "regional", "price": 119.90},
    "PROD017": {"category": "technology", "price": 699.90},
    "PROD018": {"category": "clothing", "price": 399.90},
    "PROD019": {"category": "home", "price": 899.00},
    "PROD020": {"category": "gifts", "price": 249.90},
}

class IngestionService:
    def __init__(self, producer_registry: ProducerRegistry):
        self.producer_registry = producer_registry

    def process_event(self, event: IncomingEvent) -> EnrichedEvent:
        category = None
        price = None
        amount = 0.0

        if event.product_id and event.product_id in PRODUCT_CATALOG:
            prod_info = PRODUCT_CATALOG[event.product_id]
            category = prod_info["category"]
            price = prod_info["price"]
            
            if event.event_type == "PURCHASE":
                qty = event.quantity or 1
                amount = price * qty

        return EnrichedEvent(
            event_id=str(uuid.uuid4()),
            event_time=event.occurred_at,
            ingested_at=datetime.now(timezone.utc),
            user_id=event.user_id,
            session_id=event.session_id,
            event_type=event.event_type,
            source=event.source,
            product_id=event.product_id,
            category=category,
            price=price,
            quantity=event.quantity,
            amount=amount,
            city=event.city,
            scenario=event.scenario
        )

    def process_batch(self, events: list[IncomingEvent]) -> list[EnrichedEvent]:
        return [self.process_event(event) for event in events]
