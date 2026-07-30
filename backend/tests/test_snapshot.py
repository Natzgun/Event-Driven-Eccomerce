import asyncio
from datetime import datetime, timedelta, timezone

from app.schemas.analytics import AudienceMembership, MetricUpdate
from app.services.snapshot import SnapshotService


def test_snapshot_ignores_stale_metric_windows():
    async def run():
        service = SnapshotService()
        now = datetime.now(timezone.utc)

        await service.update_metric(MetricUpdate(
            message_type="METRIC_UPDATE",
            metric="events_per_second",
            dimension="global",
            value=12.0,
            window_end=now,
        ))
        await service.update_metric(MetricUpdate(
            message_type="METRIC_UPDATE",
            metric="events_per_second",
            dimension="global",
            value=2.0,
            window_end=now - timedelta(seconds=5),
        ))

        assert (await service.get_snapshot()).events_per_second == 12.0

    asyncio.run(run())


def test_snapshot_deduplicates_audience_memberships():
    async def run():
        service = SnapshotService()
        message = AudienceMembership(
            message_type="AUDIENCE_MEMBERSHIP",
            user_id="USR001",
            audience="EXPLORER",
            action="ENTER",
            event_time=datetime.now(timezone.utc),
        )

        await service.update_audience(message)
        await service.update_audience(message)
        assert (await service.get_snapshot()).audiences["EXPLORER"] == 1

        await service.update_audience(message.model_copy(update={"action": "EXIT"}))
        assert (await service.get_snapshot()).audiences["EXPLORER"] == 0

    asyncio.run(run())


def test_snapshot_replaces_window_collections_and_exposes_dashboard_metadata():
    async def run():
        service = SnapshotService()
        first_window = datetime(2026, 1, 1, 0, 1, tzinfo=timezone.utc)
        second_window = first_window + timedelta(minutes=1)

        await service.update_metric(MetricUpdate(
            message_type="METRIC_UPDATE",
            metric="events_by_type",
            dimension="global",
            value=3,
            window_end=first_window,
            scenario="BLACK_FRIDAY",
            extra={
                "counts": {"VIEW_PRODUCT": 2, "LOGIN": 1},
                "sources": {"web": 3},
            },
        ))
        await service.update_metric(MetricUpdate(
            message_type="METRIC_UPDATE",
            metric="events_by_type",
            dimension="global",
            value=1,
            window_end=second_window,
            scenario="BLACK_FRIDAY",
            extra={
                "counts": {"PURCHASE": 1},
                "sources": {"pos": 1},
            },
        ))
        await service.update_metric(MetricUpdate(
            message_type="METRIC_UPDATE",
            metric="top_viewed_products",
            dimension="global",
            value=1,
            window_end=second_window,
            scenario="BLACK_FRIDAY",
            extra={"products": [{"product_id": "PROD001", "count": 4, "rank": 1}]},
        ))
        await service.update_metric(MetricUpdate(
            message_type="METRIC_UPDATE",
            metric="temporal_trend",
            dimension="global",
            value=5,
            window_end=second_window,
            scenario="BLACK_FRIDAY",
            extra={"events": 5, "purchases": 2, "amount": 250.5},
        ))
        await service.update_metric(MetricUpdate(
            message_type="METRIC_UPDATE",
            metric="temporal_trend",
            dimension="global",
            value=3,
            window_end=first_window,
            scenario="BLACK_FRIDAY",
            extra={"events": 3, "purchases": 0, "amount": 0.0},
        ))

        snapshot = await service.get_snapshot()
        assert snapshot.events_by_type == {"PURCHASE": 1}
        assert snapshot.events_by_source == {"pos": 1}
        assert snapshot.top_viewed_products == [
            {"product_id": "PROD001", "count": 4, "rank": 1}
        ]
        assert snapshot.purchases_count == 2
        assert snapshot.revenue == 250.5
        assert len(snapshot.temporal_trend) == 2
        assert snapshot.virtual_time == second_window
        assert snapshot.scenario == "BLACK_FRIDAY"
        assert snapshot.data_status == "LIVE"

    asyncio.run(run())


def test_snapshot_resets_when_a_new_scenario_starts():
    async def run():
        service = SnapshotService()
        old_window = datetime(2026, 11, 27, 10, 41, tzinfo=timezone.utc)
        new_window = datetime(2026, 7, 25, 0, 1, tzinfo=timezone.utc)

        await service.update_metric(MetricUpdate(
            message_type="METRIC_UPDATE",
            metric="events_by_type",
            dimension="global",
            value=10,
            window_end=old_window,
            scenario="BLACK_FRIDAY",
            extra={"counts": {"PURCHASE": 10}, "sources": {"web": 10}},
        ))
        await service.update_metric(MetricUpdate(
            message_type="METRIC_UPDATE",
            metric="events_by_type",
            dimension="global",
            value=2,
            window_end=new_window,
            scenario="BASELINE",
            extra={"counts": {"VIEW_PRODUCT": 2}, "sources": {"mobile": 2}},
        ))

        snapshot = await service.get_snapshot()
        assert snapshot.scenario == "BASELINE"
        assert snapshot.events_by_type == {"VIEW_PRODUCT": 2}
        assert snapshot.events_by_source == {"mobile": 2}
        assert snapshot.virtual_time == new_window

    asyncio.run(run())
