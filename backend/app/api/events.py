from fastapi import APIRouter, Request, HTTPException
from app.schemas.events import IncomingEvent, EventBatchRequest, EventResponse

router = APIRouter(tags=["events"])

@router.post("/events", status_code=202)
async def create_event(event: IncomingEvent, request: Request):
    ingestion_service = request.app.state.ingestion_service
    producer_registry = request.app.state.producer_registry

    try:
        enriched = ingestion_service.process_event(event)
        published = await producer_registry.publish_event(enriched, event.source)
        if not published:
            raise HTTPException(status_code=503, detail="Kafka did not confirm the event")
        return {"event_id": enriched.event_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/events/batch", status_code=202, response_model=EventResponse)
async def create_events_batch(batch: EventBatchRequest, request: Request):
    ingestion_service = request.app.state.ingestion_service
    producer_registry = request.app.state.producer_registry

    try:
        enriched_events = ingestion_service.process_batch(batch.events)
        
        for incoming, enriched in zip(batch.events, enriched_events, strict=True):
            published = await producer_registry.publish_event(enriched, incoming.source)
            if not published:
                raise HTTPException(status_code=503, detail="Kafka did not confirm every event")
            
        return EventResponse(
            accepted=len(enriched_events),
            rejected=0,
            event_ids=[e.event_id for e in enriched_events]
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
