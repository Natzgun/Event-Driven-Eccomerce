export type EventType = 
  | "LOGIN" 
  | "LOGOUT" 
  | "SEARCH_PRODUCT" 
  | "VIEW_PRODUCT" 
  | "COMPARE_PRODUCTS"
  | "ADD_TO_CART" 
  | "REMOVE_FROM_CART" 
  | "START_CHECKOUT" 
  | "PURCHASE" 
  | "PAYMENT_REJECTED";

export type EventSource = "web" | "mobile" | "pos";

export type MetricType = 
  | "active_users"
  | "events_per_second"
  | "events_by_type"
  | "top_visited_products"
  | "top_purchased_products"
  | "purchases_by_region"
  | "trend_events"
  | "trend_purchases"
  | "conversion_rate"
  | "alerts";

export type AudienceType = 
  | "HIGH_PURCHASE_INTENT"
  | "FREQUENT_CUSTOMER"
  | "PREMIUM_CUSTOMER"
  | "CART_ABANDONER"
  | "TECH_INTERESTED"
  | "EXPLORER"
  | "INDECISIVE"
  | "NIGHT_BUYER"
  | "CHURN_RISK";

export interface MetricUpdate {
  message_type: "METRIC_UPDATE";
  metric: string;
  dimension: string;
  value: number;
  window_start?: string;
  window_end?: string;
}

export interface AudienceMembership {
  message_type: "AUDIENCE_MEMBERSHIP";
  user_id: string;
  audience: AudienceType;
  action: "ENTER" | "UPDATE" | "EXIT";
  event_time: string;
  reason: Record<string, number | string>;
}

export interface AlertEvent {
  message_type: "ALERT";
  type: string;
  dimension: string;
  severity: "INFO" | "WARNING" | "CRITICAL";
  message: string;
  timestamp: string;
}

export type DashboardMessage = MetricUpdate | AudienceMembership | AlertEvent;

// Estructura sugerida para el snapshot consolidado que devuelve el backend
export interface DashboardSnapshot {
  scenario: string;
  virtual_clock: string;
  metrics: {
    active_users: number;
    events_per_second: number;
    conversion_rate: number;
    total_purchases: number;
  };
  events_by_type: Record<string, number>;
  events_by_source?: Record<string, number>;
  audiences: Record<string, number>;
  top_visited_products: Array<{ product_id: string; count: number }>;
  top_purchased_products: Array<{ product_id: string; count: number }>;
  purchases_by_region: Array<{ city: string; amount: number; count: number }>;
  trends: {
    events: Array<{ timestamp: string; count: number }>;
    purchases: Array<{ timestamp: string; amount: number }>;
  };
  alerts: Array<AlertEvent>;
}

export function createEmptySnapshot(): DashboardSnapshot {
  return {
    scenario: "BASELINE",
    virtual_clock: new Date().toISOString(),
    metrics: {
      active_users: 0,
      events_per_second: 0,
      conversion_rate: 0,
      total_purchases: 0,
    },
    events_by_type: {},
    events_by_source: {},
    audiences: {},
    top_visited_products: [],
    top_purchased_products: [],
    purchases_by_region: [],
    trends: { events: [], purchases: [] },
    alerts: [],
  };
}
