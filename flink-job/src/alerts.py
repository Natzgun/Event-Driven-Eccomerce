"""
PyFlink alert window functions.
All alerts use AllWindowFunction (window_all, no key).
The TrafficDropAlert uses a ValueState trick via a keyed dummy stream to compare windows.
"""
import json
from datetime import datetime, timezone

from pyflink.datastream.functions import AllWindowFunction
from schemas import AlertMessage


def _ts(millis: int) -> str:
    return datetime.fromtimestamp(millis / 1000.0, tz=timezone.utc).isoformat()


class PaymentRejectionAlertFunction(AllWindowFunction):
    """Tumbling 5min window_all — alerts when rejection rate > 10%."""

    def apply(self, window, elements):
        purchase_count = 0
        rejection_count = 0
        for e in elements:
            if e.event_type == "PURCHASE":
                purchase_count += 1
            elif e.event_type == "PAYMENT_REJECTED":
                rejection_count += 1

        total = purchase_count + rejection_count
        if total > 0:
            rate = rejection_count / total
            if rate > 0.10:
                severity = "CRITICAL" if rate > 0.20 else "WARNING"
                yield json.dumps({
                    "message_type": "ALERT",
                    "alert_type": "HIGH_PAYMENT_REJECTION_RATE",
                    "severity": severity,
                    "description": f"Payment rejection rate is {rate:.2%}",
                    "value": float(rate),
                    "threshold": 0.10,
                    "timestamp": _ts(window.end),
                })


class TrafficDropAlertFunction(AllWindowFunction):
    """
    Tumbling 5min window_all — alerts when traffic drops >50% vs previous window.
    Uses class-level state (acceptable for single-JVM demo; not distributed-safe).
    For production: use KeyedProcessFunction with ValueState keyed by dummy key.
    """
    _last_eps: float = -1.0

    def apply(self, window, elements):
        count = 0
        for _ in elements:
            count += 1

        window_secs = (window.end - window.start) / 1000.0
        eps = count / window_secs if window_secs > 0 else 0.0

        prev = TrafficDropAlertFunction._last_eps
        if prev >= 0 and prev > 0 and eps < prev * 0.5:
            yield json.dumps({
                "message_type": "ALERT",
                "alert_type": "TRAFFIC_DROP",
                "severity": "WARNING",
                "description": f"Traffic dropped {prev:.2f} → {eps:.2f} eps (>{50}% drop)",
                "value": float(eps),
                "threshold": float(prev * 0.5),
                "timestamp": _ts(window.end),
            })

        TrafficDropAlertFunction._last_eps = eps


class CartAbandonmentAlertFunction(AllWindowFunction):
    """Tumbling 5min window_all — alerts when cart abandonment > 70%."""

    def apply(self, window, elements):
        adds = 0
        checkouts = 0
        for e in elements:
            if e.event_type == "ADD_TO_CART":
                adds += 1
            elif e.event_type == "START_CHECKOUT":
                checkouts += 1

        if adds > 0:
            abandonment = (adds - checkouts) / adds
            if abandonment > 0.70:
                yield json.dumps({
                    "message_type": "ALERT",
                    "alert_type": "HIGH_CART_ABANDONMENT",
                    "severity": "INFO",
                    "description": f"Cart abandonment {abandonment:.1%}: {adds} adds, {checkouts} checkouts",
                    "value": float(abandonment),
                    "threshold": 0.70,
                    "timestamp": _ts(window.end),
                })


class ProductViralAlertFunction(AllWindowFunction):
    """Tumbling 1min window_all — alerts when any product gets >50 views."""

    def apply(self, window, elements):
        product_views: dict[str, int] = {}
        for e in elements:
            if e.event_type == "VIEW_PRODUCT" and e.product_id:
                product_views[e.product_id] = product_views.get(e.product_id, 0) + 1

        for product_id, count in product_views.items():
            if count > 50:
                yield json.dumps({
                    "message_type": "ALERT",
                    "alert_type": "PRODUCT_VIRAL",
                    "severity": "INFO",
                    "description": f"Product {product_id} viral: {count} views in 1min",
                    "value": float(count),
                    "threshold": 50.0,
                    "timestamp": _ts(window.end),
                })
