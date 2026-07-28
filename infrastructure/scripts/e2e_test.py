#!/usr/bin/env python3
"""
E2E test: Kafka + Flink + FastAPI backend in real-time.
Sends events to the backend, waits for Flink to process them,
and verifies the results via WebSocket and REST.

Run from the project root:
    python3 infrastructure/scripts/e2e_test.py
"""
import asyncio
import json
import sys
import time
import uuid
from datetime import datetime, timezone, timedelta
import httpx
import websockets

BASE_URL = "http://localhost:8000/api/v1"
WS_URL   = "ws://localhost:8000/api/v1/ws/dashboard"

GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

passed = 0
failed = 0

def ok(msg):  global passed; passed += 1; print(f"  {GREEN}✅ {msg}{RESET}")
def fail(msg): global failed; failed += 1; print(f"  {RED}❌ {msg}{RESET}")
def info(msg): print(f"  {CYAN}ℹ  {msg}{RESET}")
def section(msg): print(f"\n{BOLD}{CYAN}{'─'*60}\n  {msg}\n{'─'*60}{RESET}")


async def wait_for_snapshot(ws, predicate, timeout: float = 30.0):
    """Receive snapshots until the complete expected state is visible."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            raw = await asyncio.wait_for(ws.recv(), timeout=min(deadline - time.time(), 3.0))
            snapshot = json.loads(raw)
            if predicate(snapshot):
                return snapshot
        except asyncio.TimeoutError:
            continue
    return None


async def run_tests():
    # ── 1. Infrastructure health ───────────────────────────────────────────
    section("1 · Infrastructure Health")

    async with httpx.AsyncClient() as c:
        r = await c.get(f"{BASE_URL}/health/live")
        if r.status_code == 200:
            ok("FastAPI liveness OK")
        else:
            fail(f"FastAPI liveness {r.status_code}")

        r = await c.get(f"{BASE_URL}/health/ready")
        body = r.json()
        if r.status_code == 200 and body.get("kafka"):
            ok(f"FastAPI readiness OK — kafka={body['kafka']}")
            info(f"Producer stats: {body.get('producer_stats', {})}")
        else:
            fail(f"FastAPI not ready: {body}")

    # A real E2E run is invalid without an active Flink job.
    try:
        async with httpx.AsyncClient() as c:
            r = await c.get("http://localhost:8081/v1/jobs", timeout=5.0)
            jobs = r.json().get("jobs", [])
            running = [j for j in jobs if j.get("status") == "RUNNING"]
            if running:
                ok(f"Flink job RUNNING — job_id={running[0]['id'][:8]}...")
            else:
                fail(f"Flink job is not running — jobs: {jobs}")
                return False
    except Exception as e:
        fail(f"Flink UI unreachable: {e}")
        return False

    # ── 2. Single event ingestion ──────────────────────────────────────────
    section("2 · Event Ingestion → Kafka")

    base_time = datetime.now(timezone.utc).replace(microsecond=0)
    run_id = uuid.uuid4().hex[:8]
    user_id = f"USR_E2E_{run_id}"
    session_id = f"SES_E2E_{run_id}"

    async with httpx.AsyncClient() as c:
        baseline = (await c.get(f"{BASE_URL}/dashboard/snapshot")).json()
    initial_audience_count = baseline.get("audiences", {}).get("HIGH_PURCHASE_INTENT", 0)

    async with httpx.AsyncClient() as c:
        r = await c.post(f"{BASE_URL}/events", json={
            "user_id": user_id,
            "session_id": session_id,
            "event_type": "LOGIN",
            "source": "web",
            "city": "E2E",
            "scenario": "E2E_TEST",
            "occurred_at": base_time.isoformat(),
        })
        if r.status_code == 202 and r.json().get("event_id"):
            ok(f"Single event accepted — id={r.json()['event_id'][:8]}...")
        else:
            fail(f"Single event rejected: {r.status_code} {r.text}")

    # ── 3. Minimal journey that Flink classifies immediately ───────────────
    section("3 · Batch Ingestion — Minimal Flink Classification")

    events = []
    # Five views followed by a cart event enters HIGH_PURCHASE_INTENT.
    for i in range(5):
        events.append({
            "user_id": user_id,
            "session_id": session_id,
            "event_type": "VIEW_PRODUCT",
            "source": "web",
            "product_id": f"PROD00{i+1}",
            "quantity": 1,
            "city": "E2E",
            "scenario": "E2E_TEST",
            "occurred_at": (base_time + timedelta(seconds=i*10)).isoformat(),
        })
    events.append({
        "user_id": user_id,
        "session_id": session_id,
        "event_type": "ADD_TO_CART",
        "source": "web",
        "product_id": "PROD001",
        "quantity": 2,
        "city": "E2E",
        "scenario": "E2E_TEST",
        "occurred_at": (base_time + timedelta(seconds=60)).isoformat(),
    })

    async with httpx.AsyncClient() as c:
        r = await c.post(f"{BASE_URL}/events/batch", json={"events": events}, timeout=30.0)
        body = r.json()
        if r.status_code == 202 and body.get("accepted") == len(events):
            ok(f"Batch accepted — {body['accepted']} events → Kafka customer-events")
        else:
            fail(f"Batch failed: {r.status_code} accepted={body.get('accepted')}/{len(events)}")

    # ── 4. WebSocket real-time pipeline ───────────────────────────────────
    section("4 · WebSocket Real-Time Pipeline")

    async with websockets.connect(WS_URL, ping_interval=10) as ws:
        # Initial snapshot
        initial_snapshot = None
        try:
            raw = await asyncio.wait_for(ws.recv(), timeout=5.0)
            initial_snapshot = json.loads(raw)
            if "active_users" in initial_snapshot:
                ok("WebSocket connected — initial snapshot received")
                info(f"Snapshot keys: {list(initial_snapshot.keys())}")
            else:
                fail("Initial snapshot missing fields")
        except asyncio.TimeoutError:
            fail("No initial snapshot in 5s")

        info("Waiting for Flink classification and the FastAPI WebSocket bridge...")
        predicate = lambda value: value.get("audiences", {}).get(
            "HIGH_PURCHASE_INTENT", 0
        ) > initial_audience_count
        snap = initial_snapshot if initial_snapshot and predicate(initial_snapshot) else None
        if not snap:
            snap = await wait_for_snapshot(ws, predicate, timeout=30.0)
        if snap:
            ok(f"FastAPI → Kafka → Flink → Kafka → WebSocket completed for {user_id}")
            ok("Flink emitted HIGH_PURCHASE_INTENT")
        else:
            fail("No Flink classification reached the WebSocket in 30s")

    # ── 5. Final snapshot validation ───────────────────────────────────────
    section("5 · Final Snapshot State")

    async with httpx.AsyncClient() as c:
        r = await c.get(f"{BASE_URL}/dashboard/snapshot")
        snap = r.json()

    info(f"active_users:        {snap['active_users']}")
    info(f"events_per_second:   {snap['events_per_second']}")
    info(f"events_by_type:      {snap['events_by_type']}")
    info(f"audiences:           {snap['audiences']}")
    info(f"top_viewed_products: {len(snap['top_viewed_products'])} products")
    info(f"purchases_by_region: {snap['purchases_by_region']}")
    info(f"conversion_rate:     {snap['conversion_rate']}")
    info(f"alerts:              {len(snap['alerts'])} alert(s)")
    info(f"last_updated:        {snap['last_updated']}")

    if snap["last_updated"]:
        ok("Snapshot was updated (last_updated is set)")
    else:
        fail("Snapshot was never updated")

    # ── Summary ───────────────────────────────────────────────────────────
    total = passed + failed
    print(f"\n{BOLD}{'='*60}")
    if failed == 0:
        print(f"{GREEN}  ALL {total} TESTS PASSED ✅{RESET}")
    else:
        print(f"{RED}  {failed}/{total} TESTS FAILED ❌{RESET}")
    print(f"{BOLD}  Flink job running: YES ✅{RESET}")
    print(f"{'='*60}{RESET}\n")

    return failed == 0


if __name__ == "__main__":
    try:
        result = asyncio.run(run_tests())
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        print("\nTest interrupted.")
        sys.exit(1)
