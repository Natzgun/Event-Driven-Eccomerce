#!/usr/bin/env python3
"""Acceptance test for the complete dashboard data contract."""

import asyncio
import json
import subprocess
import time
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import websockets


BASE_URL = "http://localhost:8000/api/v1"
WS_URL = "ws://localhost:8000/api/v1/ws/dashboard"


def kafka_partition(key: str, partitions: int = 6) -> int:
    data = key.encode("utf-8")
    length = len(data)
    value_hash = 0x9747B28C ^ length
    index = 0

    while index + 4 <= length:
        value = int.from_bytes(data[index:index + 4], "little")
        value = (value * 0x5BD1E995) & 0xFFFFFFFF
        value ^= value >> 24
        value = (value * 0x5BD1E995) & 0xFFFFFFFF
        value_hash = ((value_hash * 0x5BD1E995) & 0xFFFFFFFF) ^ value
        index += 4

    remaining = length - index
    if remaining >= 3:
        value_hash ^= data[index + 2] << 16
    if remaining >= 2:
        value_hash ^= data[index + 1] << 8
    if remaining >= 1:
        value_hash ^= data[index]
        value_hash = (value_hash * 0x5BD1E995) & 0xFFFFFFFF

    value_hash ^= value_hash >> 13
    value_hash = (value_hash * 0x5BD1E995) & 0xFFFFFFFF
    value_hash ^= value_hash >> 15
    return (value_hash & 0x7FFFFFFF) % partitions


def marker_users(run_id: str) -> list[str]:
    users = {}
    candidate = 0
    while len(users) < 6:
        user_id = f"USR_DASH_MARKER_{run_id}_{candidate}"
        users.setdefault(kafka_partition(user_id), user_id)
        candidate += 1
    return [users[partition] for partition in range(6)]


def user_for_partition(prefix: str, partition: int) -> str:
    candidate = 0
    while True:
        user_id = f"{prefix}_{candidate}"
        if kafka_partition(user_id) == partition:
            return user_id
        candidate += 1


def next_kafka_minute() -> datetime:
    command = [
        "docker", "compose", "exec", "-T", "kafka-1",
        "/opt/kafka/bin/kafka-console-consumer.sh",
        "--bootstrap-server", "kafka-1:9092",
        "--topic", "customer-events",
        "--from-beginning",
        "--timeout-ms", "10000",
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=30)
    latest = datetime.now(timezone.utc)
    records = 0
    for line in result.stdout.splitlines():
        try:
            event_time = json.loads(line).get("event_time")
            if event_time:
                records += 1
                latest = max(
                    latest,
                    datetime.fromisoformat(event_time.replace("Z", "+00:00")),
                )
        except (json.JSONDecodeError, AttributeError, TypeError, ValueError):
            continue
    if records == 0:
        raise RuntimeError("Could not read existing customer-events timestamps")
    return (latest + timedelta(minutes=1)).replace(second=0, microsecond=0)


def event(user, session, event_type, source, occurred_at, **extra):
    return {
        "user_id": user,
        "session_id": session,
        "event_type": event_type,
        "source": source,
        "scenario": "BLACK_FRIDAY",
        "occurred_at": occurred_at.isoformat(),
        **extra,
    }


def dashboard_ready(snapshot: dict, audience_baseline: int) -> bool:
    return all([
        snapshot.get("schema_version") == 1,
        snapshot.get("data_status") == "LIVE",
        snapshot.get("scenario") == "BLACK_FRIDAY",
        snapshot.get("virtual_time") is not None,
        snapshot.get("active_users", 0) > 0,
        snapshot.get("events_per_second", 0) > 0,
        "VIEW_PRODUCT" in snapshot.get("events_by_type", {}),
        {"web", "mobile", "pos"}.issubset(snapshot.get("events_by_source", {})),
        snapshot.get("audiences", {}).get("HIGH_PURCHASE_INTENT", 0) > audience_baseline,
        len(snapshot.get("top_viewed_products", [])) > 0,
        len(snapshot.get("top_purchased_products", [])) > 0,
        {"Lima", "Cusco"}.issubset(snapshot.get("purchases_by_region", {})),
        len(snapshot.get("temporal_trend", [])) > 0,
        snapshot.get("conversion_rate", 0) > 0,
        snapshot.get("purchases_count", 0) >= 2,
        snapshot.get("revenue", 0) > 0,
        len(snapshot.get("alerts", [])) > 0,
    ])


async def main() -> int:
    async with httpx.AsyncClient(timeout=30) as client:
        ready = await client.get(f"{BASE_URL}/health/ready")
        ready.raise_for_status()
        baseline = (await client.get(f"{BASE_URL}/dashboard/snapshot")).json()

        run_id = uuid.uuid4().hex[:8]
        base_time = next_kafka_minute()
        activity_time = base_time + timedelta(minutes=8)
        audience_baseline = baseline.get("audiences", {}).get("HIGH_PURCHASE_INTENT", 0)

        intent_user = f"USR_DASH_INTENT_{run_id}"
        metric_user = user_for_partition(
            f"USR_DASH_METRICS_{run_id}", kafka_partition(intent_user)
        )
        events = [
            event(
                intent_user,
                f"SES_{intent_user}",
                "VIEW_PRODUCT",
                "web",
                activity_time + timedelta(seconds=index),
                product_id="PROD001",
                quantity=1,
                city="Lima",
            )
            for index in range(5)
        ]
        events.append(event(
            intent_user,
            f"SES_{intent_user}",
            "ADD_TO_CART",
            "web",
            activity_time + timedelta(seconds=6),
            product_id="PROD001",
            quantity=1,
            city="Lima",
        ))
        events.extend([
            event(
                metric_user,
                f"SES_DASH_BUYER_A_{run_id}",
                "PURCHASE",
                "pos",
                activity_time + timedelta(seconds=7),
                product_id="PROD002",
                quantity=2,
                city="Lima",
            ),
            event(
                metric_user,
                f"SES_DASH_BUYER_B_{run_id}",
                "PURCHASE",
                "mobile",
                activity_time + timedelta(seconds=8),
                product_id="PROD003",
                quantity=1,
                city="Cusco",
            ),
            event(
                metric_user,
                f"SES_DASH_REJECTED_{run_id}",
                "PAYMENT_REJECTED",
                "mobile",
                activity_time + timedelta(seconds=9),
                product_id="PROD004",
                quantity=1,
                city="Arequipa",
            ),
        ])

        marker_time = base_time + timedelta(minutes=13)
        for user_id in marker_users(run_id):
            events.append(event(
                user_id,
                f"SES_{user_id}",
                "LOGIN",
                "web",
                marker_time,
                city="Lima",
            ))

        async with websockets.connect(WS_URL, ping_interval=10) as websocket:
            await asyncio.wait_for(websocket.recv(), timeout=5)
            response = await client.post(f"{BASE_URL}/events/batch", json={"events": events})
            response.raise_for_status()

            deadline = time.monotonic() + 90
            latest_snapshot = baseline
            while time.monotonic() < deadline:
                try:
                    raw = await asyncio.wait_for(websocket.recv(), timeout=3)
                    latest_snapshot = json.loads(raw)
                    if dashboard_ready(latest_snapshot, audience_baseline):
                        print("Dashboard contract E2E passed: all required data is populated.")
                        return 0
                except asyncio.TimeoutError:
                    continue

    print("Dashboard contract E2E failed.")
    print(json.dumps(latest_snapshot, indent=2))
    return 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
