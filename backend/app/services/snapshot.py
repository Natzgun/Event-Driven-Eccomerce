import asyncio
import logging
from datetime import datetime, timezone

from app.schemas.analytics import DashboardSnapshot, MetricUpdate, AudienceMembership, AlertEvent

logger = logging.getLogger(__name__)


class SnapshotService:
    def __init__(self):
        self._snapshot = DashboardSnapshot()
        self._lock = asyncio.Lock()
        self._metric_window_ends: dict[str, datetime] = {}
        self._latest_trend_end: datetime | None = None
        self._audience_memberships: set[tuple[str, str]] = set()

    def _reset_for_scenario(self, scenario: str):
        """Start a fresh dashboard timeline when a new simulation begins."""
        self._snapshot = DashboardSnapshot(scenario=scenario)
        self._metric_window_ends.clear()
        self._latest_trend_end = None
        self._audience_memberships.clear()

    @staticmethod
    def _metric_key(msg: MetricUpdate) -> str:
        if msg.metric == "temporal_trend" and msg.window_end:
            return f"temporal_trend:{msg.window_end.isoformat()}"
        return msg.metric

    async def update_metric(self, msg: MetricUpdate):
        async with self._lock:
            if self._snapshot.data_status == "LIVE" and msg.scenario != self._snapshot.scenario:
                self._reset_for_scenario(msg.scenario)

            now = datetime.now(timezone.utc)
            metric_key = self._metric_key(msg)
            last_window_end = self._metric_window_ends.get(metric_key)
            if msg.window_end and last_window_end and msg.window_end < last_window_end:
                return
            advances_virtual_time = bool(
                msg.window_end
                and (
                    not self._snapshot.virtual_time
                    or msg.window_end >= self._snapshot.virtual_time
                )
            )
            if msg.window_end:
                self._metric_window_ends[metric_key] = msg.window_end
                if not self._snapshot.virtual_time or msg.window_end > self._snapshot.virtual_time:
                    self._snapshot.virtual_time = msg.window_end

            if advances_virtual_time:
                self._snapshot.scenario = msg.scenario
            self._snapshot.data_status = "LIVE"

            if msg.metric == "events_per_second":
                self._snapshot.events_per_second = msg.value

            elif msg.metric == "active_users":
                self._snapshot.active_users = int(msg.value)

            elif msg.metric == "events_by_type":
                self._snapshot.events_by_type = {
                    key: int(value)
                    for key, value in (msg.extra or {}).get("counts", {}).items()
                }
                self._snapshot.events_by_source = {
                    key: int(value)
                    for key, value in (msg.extra or {}).get("sources", {}).items()
                }

            elif msg.metric == "top_viewed_products":
                self._snapshot.top_viewed_products = (msg.extra or {}).get("products", [])[:10]

            elif msg.metric == "top_purchased_products":
                self._snapshot.top_purchased_products = (msg.extra or {}).get("products", [])[:10]

            elif msg.metric == "purchases_by_region":
                self._snapshot.purchases_by_region = (msg.extra or {}).get("regions", {})

            elif msg.metric == "temporal_trend":
                # extra = {"events": N, "purchases": P, "amount": A}
                if msg.extra:
                    if (
                        msg.window_end
                        and (
                            not self._latest_trend_end
                            or msg.window_end >= self._latest_trend_end
                        )
                    ):
                        self._latest_trend_end = msg.window_end
                        self._snapshot.purchases_count = int(msg.extra.get("purchases", 0))
                        self._snapshot.revenue = float(msg.extra.get("amount", 0.0))
                    entry = {
                        "window_start": msg.window_start.isoformat() if msg.window_start else None,
                        "window_end": msg.window_end.isoformat() if msg.window_end else None,
                        "events": msg.extra.get("events", 0),
                        "purchases": msg.extra.get("purchases", 0),
                        "amount": msg.extra.get("amount", 0.0),
                    }
                    self._snapshot.temporal_trend = [
                        existing for existing in self._snapshot.temporal_trend
                        if existing["window_end"] != entry["window_end"]
                    ]
                    self._snapshot.temporal_trend.append(entry)
                    self._snapshot.temporal_trend.sort(key=lambda value: value["window_end"] or "")
                    # Keep the last 60 one-minute windows (one hour)
                    self._snapshot.temporal_trend = self._snapshot.temporal_trend[-60:]

            elif msg.metric == "conversion_rate":
                self._snapshot.conversion_rate = round(msg.value, 4)

            else:
                logger.debug(f"Unknown metric received: {msg.metric}")

            self._snapshot.last_updated = now

    async def update_audience(self, msg: AudienceMembership):
        async with self._lock:
            membership = (msg.user_id, msg.audience)
            if msg.action == "ENTER":
                self._audience_memberships.add(membership)
            elif msg.action == "EXIT":
                self._audience_memberships.discard(membership)
            self._snapshot.audiences[msg.audience] = sum(
                audience == msg.audience for _, audience in self._audience_memberships
            )
            self._snapshot.data_status = "LIVE"
            self._snapshot.last_updated = datetime.now(timezone.utc)

    async def update_alert(self, msg: AlertEvent):
        async with self._lock:
            alert_dict = msg.model_dump(mode="json")
            # Avoid duplicate alerts (same type + timestamp)
            key = f"{msg.alert_type}:{msg.timestamp}"
            existing_keys = {f"{a.get('alert_type')}:{a.get('timestamp')}" for a in self._snapshot.alerts}
            if key not in existing_keys:
                self._snapshot.alerts.insert(0, alert_dict)
                self._snapshot.alerts = self._snapshot.alerts[:50]
            self._snapshot.last_updated = datetime.now(timezone.utc)

    async def get_snapshot(self) -> DashboardSnapshot:
        async with self._lock:
            return self._snapshot.model_copy(deep=True)
