# Dashboard contract v1

The dashboard reads the same complete snapshot from:

- `GET http://localhost:8000/api/v1/dashboard/snapshot`
- `WS ws://localhost:8000/api/v1/ws/dashboard`

The WebSocket sends one snapshot immediately after connecting and another complete
replacement whenever FastAPI applies a Flink result. The client must replace its
state with each message; it must not merge collections across snapshots.

## TypeScript contract

```ts
export type DashboardSnapshot = {
  schema_version: 1;
  active_users: number;
  events_per_second: number;
  events_by_type: Record<string, number>;
  events_by_source: Record<"web" | "mobile" | "pos", number>;
  audiences: Record<string, number>;
  top_viewed_products: ProductRank[];
  top_purchased_products: ProductRank[];
  purchases_by_region: Record<string, { count: number; amount: number }>;
  temporal_trend: TrendPoint[];
  conversion_rate: number;
  purchases_count: number;
  revenue: number;
  alerts: DashboardAlert[];
  virtual_time: string | null;
  last_updated: string | null;
  scenario: string;
  data_status: "EMPTY" | "LIVE";
};

export type ProductRank = {
  product_id: string;
  count: number;
  rank: number;
};

export type TrendPoint = {
  window_start: string | null;
  window_end: string | null;
  events: number;
  purchases: number;
  amount: number;
};

export type DashboardAlert = {
  message_type: "ALERT";
  alert_type: string;
  severity: "INFO" | "WARNING" | "CRITICAL";
  description: string;
  value: number | null;
  threshold: number | null;
  timestamp: string;
};
```

## Window semantics

| Field | Flink window |
|---|---|
| `events_per_second` | Tumbling 5 seconds |
| `events_by_type`, `events_by_source` | Tumbling 10 seconds |
| `active_users` | Sliding 5 minutes, every 30 seconds |
| Product rankings | Sliding 5 minutes, every 30 seconds |
| `purchases_by_region` | Tumbling 1 minute |
| `temporal_trend`, purchase KPIs | Tumbling 1 minute |
| `conversion_rate` | Sliding 10 minutes, every 1 minute |
| `audiences` | Continuous keyed state and event-time timers |
| `alerts` | Rule-specific event-time windows |

Collections represent one complete latest window. Missing products, event types,
or regions are removed when a newer aggregate arrives.

## Client lifecycle

1. Fetch the REST snapshot with `cache: "no-store"`.
2. Render empty values when `data_status` is `EMPTY`.
3. Connect the WebSocket and replace state on every message.
4. On disconnect, show a visible disconnected state and retry with exponential backoff.
5. Fetch a fresh REST snapshot before reopening the socket.

## Acceptance

Run from the repository root after starting FastAPI and Compose:

```bash
python3 infrastructure/scripts/dashboard_contract_test.py
```

The command succeeds only when every dashboard data family is populated through
the real FastAPI -> Kafka -> Flink -> Kafka -> FastAPI -> WebSocket path.
