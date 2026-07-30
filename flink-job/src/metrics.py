"""
PyFlink metric window functions.
- window_all() → use AllWindowFunction (no key parameter)
- window() keyed → use ProcessWindowFunction (has key parameter)
All functions emit JSON strings consumed by KafkaSink.
"""
import json
from datetime import datetime, timezone
from pyflink.datastream.functions import AllWindowFunction


def _ts(millis: int) -> str:
    return datetime.fromtimestamp(millis / 1000.0, tz=timezone.utc).isoformat()


def _scenario(counts: dict[str, int]) -> str:
    return max(counts, key=counts.get) if counts else "BASELINE"


def _message(metric, value, window, extra=None, dimension="global", scenario="BASELINE"):
    return json.dumps({
        "schema_version": 1,
        "message_type": "METRIC_UPDATE",
        "metric": metric,
        "dimension": dimension,
        "value": float(value),
        "window_start": _ts(window.start),
        "window_end": _ts(window.end),
        "scenario": scenario,
        "extra": extra,
    })


# ─── Global (window_all) metric functions ────────────────────────────────────

class EventsPerSecondFunction(AllWindowFunction):
    """Tumbling 10s window_all -> emits events_per_second."""

    def apply(self, window, elements):
        count = 0
        scenarios: dict[str, int] = {}
        for e in elements:
            count += 1
            scenarios[e.scenario] = scenarios.get(e.scenario, 0) + 1

        yield _message("events_per_second", count / 10.0, window, scenario=_scenario(scenarios))


class ActiveUsersFunction(AllWindowFunction):
    """Sliding 5min/30s window_all -> distinct active users."""

    def apply(self, window, elements):
        active_users = set()
        scenarios: dict[str, int] = {}
        for e in elements:
            active_users.add(e.user_id)
            scenarios[e.scenario] = scenarios.get(e.scenario, 0) + 1

        yield _message("active_users", len(active_users), window, scenario=_scenario(scenarios))


class EventsByTypeFunction(AllWindowFunction):
    """Tumbling 10s window_all → emits one message per event_type."""

    def apply(self, window, elements):
        type_counts: dict[str, int] = {}
        source_counts: dict[str, int] = {}
        scenario_counts: dict[str, int] = {}
        for e in elements:
            type_counts[e.event_type] = type_counts.get(e.event_type, 0) + 1
            source_counts[e.source] = source_counts.get(e.source, 0) + 1
            scenario_counts[e.scenario] = scenario_counts.get(e.scenario, 0) + 1

        yield _message(
            "events_by_type",
            sum(type_counts.values()),
            window,
            extra={"counts": type_counts, "sources": source_counts},
            scenario=_scenario(scenario_counts),
        )


class TopProductsFunction(AllWindowFunction):
    """Sliding 5min/30s window_all → top 10 viewed + purchased products."""

    def apply(self, window, elements):
        views: dict[str, int] = {}
        purchases: dict[str, int] = {}
        scenarios: dict[str, int] = {}
        for e in elements:
            scenarios[e.scenario] = scenarios.get(e.scenario, 0) + 1
            if not e.product_id:
                continue
            if e.event_type == "VIEW_PRODUCT":
                views[e.product_id] = views.get(e.product_id, 0) + 1
            elif e.event_type == "PURCHASE":
                purchases[e.product_id] = purchases.get(e.product_id, 0) + 1

        top_views = [
            {"product_id": pid, "count": count, "rank": rank}
            for rank, (pid, count) in enumerate(
            sorted(views.items(), key=lambda x: x[1], reverse=True)[:10], 1
            )
        ]
        top_purchases = [
            {"product_id": pid, "count": count, "rank": rank}
            for rank, (pid, count) in enumerate(
            sorted(purchases.items(), key=lambda x: x[1], reverse=True)[:10], 1
            )
        ]
        scenario = _scenario(scenarios)
        yield _message(
            "top_viewed_products", len(top_views), window,
            extra={"products": top_views}, scenario=scenario,
        )
        yield _message(
            "top_purchased_products", len(top_purchases), window,
            extra={"products": top_purchases}, scenario=scenario,
        )


class TemporalTrendFunction(AllWindowFunction):
    """Tumbling 1min window_all → events + purchases + amount."""

    def apply(self, window, elements):
        count = 0
        p_count = 0
        p_amount = 0.0
        scenarios: dict[str, int] = {}
        for e in elements:
            count += 1
            scenarios[e.scenario] = scenarios.get(e.scenario, 0) + 1
            if e.event_type == "PURCHASE":
                p_count += 1
                p_amount += e.amount or 0.0

        yield _message(
            "temporal_trend",
            count,
            window,
            extra={"events": count, "purchases": p_count, "amount": p_amount},
            scenario=_scenario(scenarios),
        )


# ─── Keyed (window) metric functions ─────────────────────────────────────────

class RegionalPurchasesFunction(AllWindowFunction):
    """Tumbling 1min global window -> complete purchases_by_region map."""

    def apply(self, window, elements):
        regions: dict[str, dict] = {}
        scenarios: dict[str, int] = {}
        for e in elements:
            scenarios[e.scenario] = scenarios.get(e.scenario, 0) + 1
            if e.event_type != "PURCHASE" or not e.city:
                continue
            region = regions.setdefault(e.city, {"count": 0, "amount": 0.0})
            region["count"] += 1
            region["amount"] += e.amount or 0.0

        yield _message(
            "purchases_by_region",
            sum(region["count"] for region in regions.values()),
            window,
            extra={"regions": regions},
            scenario=_scenario(scenarios),
        )


class ConversionFunction(AllWindowFunction):
    """Sliding 10min/1min global window → purchased sessions / observed sessions."""

    def apply(self, window, elements):
        sessions = set()
        purchased_sessions = set()
        scenarios: dict[str, int] = {}
        for e in elements:
            sessions.add(e.session_id)
            scenarios[e.scenario] = scenarios.get(e.scenario, 0) + 1
            if e.event_type == "PURCHASE":
                purchased_sessions.add(e.session_id)

        conversion_rate = len(purchased_sessions) / len(sessions) if sessions else 0.0
        yield _message(
            "conversion_rate",
            conversion_rate,
            window,
            extra={"sessions": len(sessions), "purchased_sessions": len(purchased_sessions)},
            scenario=_scenario(scenarios),
        )
