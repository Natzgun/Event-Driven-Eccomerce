import { AlertEvent, DashboardSnapshot, createEmptySnapshot } from "./contracts";

function getApiUrl(): string {
  if (process.env.NEXT_PUBLIC_API_URL) {
    return process.env.NEXT_PUBLIC_API_URL;
  }

  if (typeof window !== "undefined") {
    return `http://${window.location.hostname}:8000`;
  }

  return "http://localhost:8000";
}

type BackendSnapshot = {
  scenario?: string;
  active_users?: number;
  events_per_second?: number;
  events_by_type?: Record<string, number>;
  events_by_source?: Record<string, number>;
  audiences?: Record<string, number>;
  top_viewed_products?: Array<{ product_id: string; count: number }>;
  top_purchased_products?: Array<{ product_id: string; count: number }>;
  purchases_by_region?: Record<string, { amount?: number; count?: number }>;
  temporal_trend?: Array<{
    window_end?: string | null;
    events?: number;
    purchases?: number;
    amount?: number;
  }>;
  conversion_rate?: number;
  purchases_count?: number;
  virtual_time?: string | null;
  last_updated?: string | null;
  alerts?: Array<{
    alert_type?: string;
    dimension?: string;
    severity: AlertEvent["severity"];
    description?: string;
    timestamp: string;
  }>;
};

export function normalizeSnapshot(raw: BackendSnapshot): DashboardSnapshot {
  const empty = createEmptySnapshot();

  return {
    ...empty,
    scenario: raw.scenario ?? empty.scenario,
    virtual_clock: raw.virtual_time ?? raw.last_updated ?? empty.virtual_clock,
    metrics: {
      active_users: raw.active_users ?? 0,
      events_per_second: raw.events_per_second ?? 0,
      conversion_rate: raw.conversion_rate ?? 0,
      total_purchases: raw.purchases_count ?? 0,
    },
    events_by_type: raw.events_by_type ?? {},
    events_by_source: raw.events_by_source as DashboardSnapshot["events_by_source"],
    audiences: raw.audiences ?? {},
    top_visited_products: raw.top_viewed_products ?? [],
    top_purchased_products: raw.top_purchased_products ?? [],
    purchases_by_region: Object.entries(raw.purchases_by_region ?? {}).map(
      ([city, value]) => ({ city, amount: value.amount ?? 0, count: value.count ?? 0 }),
    ),
    trends: {
      events: (raw.temporal_trend ?? []).map((point) => ({
        timestamp: point.window_end ?? empty.virtual_clock,
        count: point.events ?? 0,
        amount: point.amount ?? 0,
      })),
      purchases: (raw.temporal_trend ?? []).map((point) => ({
        timestamp: point.window_end ?? empty.virtual_clock,
        amount: point.amount ?? 0,
      })),
    },
    alerts: (raw.alerts ?? []).map((alert) => ({
      message_type: "ALERT",
      type: alert.alert_type ?? "ALERT",
      dimension: alert.dimension ?? "global",
      severity: alert.severity,
      message: alert.description ?? "Alert received",
      timestamp: alert.timestamp,
    })),
  };
}

export async function fetchSnapshot(): Promise<DashboardSnapshot | null> {
  try {
    // cache: "no-store" para que Next.js siempre consulte el estado real (Etapa 11.1)
    const res = await fetch(`${getApiUrl()}/api/v1/dashboard/snapshot`, {
      cache: "no-store",
    });
    if (!res.ok) {
      throw new Error(`Failed to fetch snapshot. Status: ${res.status}`);
    }
    return normalizeSnapshot(await res.json());
  } catch (error) {
    console.error("Error fetching initial snapshot:", error);
    return null;
  }
}
