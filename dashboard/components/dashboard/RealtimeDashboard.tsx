"use client";

import React, { useMemo } from "react";
import { DashboardSnapshot, EventType } from "../../lib/contracts";
import { useDashboardStream } from "../../hooks/use-dashboard-stream";
import { CircularHeatmap } from "../charts/CircularHeatmap";
import { TrendAreaChart } from "../charts/TrendAreaChart";
import { ProductLeaderboard } from "./ProductLeaderboard";
import { AlertFeed } from "./AlertFeed";

interface Props {
  initialSnapshot: DashboardSnapshot | null;
}


const MOCK_SNAPSHOT: DashboardSnapshot = {
  scenario: "BLACK_FRIDAY",
  virtual_clock: "2026-11-27T14:35:00Z",
  metrics: {
    active_users: 1452,
    events_per_second: 543.8,
    conversion_rate: 0.125, // 12.5%
    total_purchases: 893,
  },
  events_by_type: {
    VIEW_PRODUCT: 12450,
    SEARCH_PRODUCT: 8300,
    ADD_TO_CART: 3420,
    COMPARE_PRODUCTS: 2100,
    START_CHECKOUT: 1400,
    PURCHASE: 893,
    LOGIN: 850,
    REMOVE_FROM_CART: 450,
    LOGOUT: 210,
    PAYMENT_REJECTED: 45,
  },
  events_by_source: {
    web: 15420,
    mobile: 12300,
    pos: 2400
  },
  audiences: {
    EXPLORER: 1250,
    TECH_INTERESTED: 840,
    HIGH_PURCHASE_INTENT: 450,
    CART_ABANDONER: 320,
    INDECISIVE: 210,
    FREQUENT_CUSTOMER: 180,
    PREMIUM_CUSTOMER: 95,
    CHURN_RISK: 45,
    NIGHT_BUYER: 12,
  },
  top_visited_products: [
    { product_id: "PROD-X7-PRO", count: 3240 },
    { product_id: "SMART-WATCH-S2", count: 2850 },
    { product_id: "NOISE-CANC-HEADPH", count: 2100 },
    { product_id: "GAMING-MOUSE-V3", count: 1840 },
    { product_id: "4K-MONITOR-32", count: 1250 }
  ],
  top_purchased_products: [
    { product_id: "SMART-WATCH-S2", count: 150 },
    { product_id: "PROD-X7-PRO", count: 124 },
    { product_id: "NOISE-CANC-HEADPH", count: 85 },
    { product_id: "GAMING-MOUSE-V3", count: 62 },
    { product_id: "USB-C-HUB", count: 45 }
  ],
  purchases_by_region: [],
  trends: {
    events: [
      { timestamp: "2026-11-27T14:30:00Z", count: 4500, amount: 8500 },
      { timestamp: "2026-11-27T14:31:00Z", count: 4800, amount: 9200 },
      { timestamp: "2026-11-27T14:32:00Z", count: 5200, amount: 11000 },
      { timestamp: "2026-11-27T14:33:00Z", count: 6100, amount: 14500 },
      { timestamp: "2026-11-27T14:34:00Z", count: 5800, amount: 12300 },
      { timestamp: "2026-11-27T14:35:00Z", count: 6400, amount: 16800 },
    ],
    purchases: [] // Integrado dentro de events para el AreaChart unificado
  },
  alerts: [
    { message_type: "ALERT", type: "PAYMENT_REJECTED_SPIKE", dimension: "global", severity: "WARNING", message: "Aumento inusual de pagos rechazados (35%)", timestamp: "2026-11-27T14:34:22Z" },
    { message_type: "ALERT", type: "EPS_DROP", dimension: "POS", severity: "CRITICAL", message: "Caída drástica de tráfico en canal POS", timestamp: "2026-11-27T14:32:10Z" },
    { message_type: "ALERT", type: "TRENDING_PRODUCT", dimension: "SMART-WATCH-S2", severity: "INFO", message: "Producto SMART-WATCH-S2 es trending topic actual", timestamp: "2026-11-27T14:30:05Z" }
  ],
};


const EVENT_COLORS: Record<EventType, string> = {
  VIEW_PRODUCT: "from-blue-500 to-cyan-400",
  SEARCH_PRODUCT: "from-indigo-500 to-blue-400",
  ADD_TO_CART: "from-fuchsia-500 to-pink-500",
  COMPARE_PRODUCTS: "from-violet-500 to-purple-400",
  START_CHECKOUT: "from-orange-500 to-amber-400",
  PURCHASE: "from-emerald-400 to-teal-400",
  LOGIN: "from-slate-400 to-slate-300",
  REMOVE_FROM_CART: "from-rose-500 to-red-400",
  LOGOUT: "from-slate-500 to-slate-400",
  PAYMENT_REJECTED: "from-red-600 to-rose-500",
};

export function RealtimeDashboard({ initialSnapshot }: Props) {
  const { snapshot: realSnapshot, status } = useDashboardStream(initialSnapshot);
  

  const snapshot = realSnapshot?.metrics ? realSnapshot : MOCK_SNAPSHOT;

  const statusIndicator = useMemo(() => {
    switch (status) {
      case "connected":
        return <div className="flex items-center gap-2 px-3 py-1 bg-emerald-500/10 text-emerald-400 rounded-full border border-emerald-500/20 text-xs font-medium backdrop-blur-md shadow-[0_0_15px_rgba(16,185,129,0.2)]"><span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />Live</div>;
      case "reconnecting":
        return <div className="flex items-center gap-2 px-3 py-1 bg-amber-500/10 text-amber-400 rounded-full border border-amber-500/20 text-xs font-medium backdrop-blur-md shadow-[0_0_15px_rgba(245,158,11,0.2)]"><span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />Reconnecting</div>;
      case "disconnected":
        return <div className="flex items-center gap-2 px-3 py-1 bg-rose-500/10 text-rose-400 rounded-full border border-rose-500/20 text-xs font-medium backdrop-blur-md shadow-[0_0_15px_rgba(244,63,94,0.2)]"><span className="w-2 h-2 rounded-full bg-rose-400" />Disconnected (Mock Data)</div>;
    }
  }, [status]);

  return (
    <div className="min-h-screen bg-[#0a0a0c] text-slate-200 font-sans selection:bg-indigo-500/30 overflow-hidden relative">
      {/* Background ambient gradients */}
      <div className="absolute top-0 left-1/4 w-[500px] h-[500px] bg-indigo-600/20 rounded-full blur-[120px] mix-blend-screen pointer-events-none" />
      <div className="absolute bottom-0 right-1/4 w-[600px] h-[600px] bg-fuchsia-600/10 rounded-full blur-[150px] mix-blend-screen pointer-events-none" />
      
      <div className="max-w-[1600px] mx-auto p-4 md:p-6 relative z-10">
        
        {/* Header */}
        <header className="flex flex-col md:flex-row justify-between items-start md:items-center mb-6 gap-4 bg-white/[0.02] border border-white/[0.05] p-5 rounded-2xl backdrop-blur-xl shadow-2xl">
          <div>
            <div className="flex items-center gap-4 mb-1">
              <h1 className="text-2xl font-bold bg-gradient-to-r from-white to-slate-400 bg-clip-text text-transparent tracking-tight">
                Nexus Event-Driven E-Commerce
              </h1>
              {statusIndicator}
            </div>
            <p className="text-sm text-slate-400 font-medium">Real-time Audiences & Analytics Platform</p>
          </div>
          
          <div className="flex items-center gap-6">
            <div className="text-right">
              <div className="text-xs text-indigo-300 uppercase tracking-wider font-semibold mb-1">Active Scenario</div>
              <div className="font-bold text-lg bg-gradient-to-r from-indigo-300 to-fuchsia-300 bg-clip-text text-transparent flex items-center justify-end gap-2">
                <span className="w-2 h-2 rounded-full bg-fuchsia-400 animate-pulse" />
                {snapshot.scenario}
              </div>
            </div>
            <div className="h-10 w-px bg-white/10" />
            <div className="text-right">
              <div className="text-xs text-slate-400 uppercase tracking-wider font-semibold mb-1">Virtual Clock</div>
              <div className="font-mono text-slate-200 bg-black/40 px-3 py-1 rounded-lg border border-white/5">
                {new Date(snapshot.virtual_clock).toLocaleTimeString('en-US', { hour12: false, timeZone: 'UTC' })} UTC
              </div>
            </div>
          </div>
        </header>

        {/* KPI Row */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5 mb-6">
          <KpiCard 
            title="Events Per Second" 
            value={snapshot.metrics.events_per_second.toFixed(1)} 
            unit="EPS"
            gradient="from-blue-500/20 to-cyan-500/5"
            borderColor="border-cyan-500/20"
            textColor="text-cyan-400"
          />
          <KpiCard 
            title="Active Users" 
            value={snapshot.metrics.active_users.toLocaleString()} 
            gradient="from-indigo-500/20 to-purple-500/5"
            borderColor="border-indigo-500/20"
            textColor="text-indigo-400"
          />
          <KpiCard 
            title="Conversion Rate" 
            value={(snapshot.metrics.conversion_rate * 100).toFixed(1)} 
            unit="%"
            gradient="from-fuchsia-500/20 to-pink-500/5"
            borderColor="border-fuchsia-500/20"
            textColor="text-fuchsia-400"
          />
          <KpiCard 
            title="Total Purchases" 
            value={snapshot.metrics.total_purchases.toLocaleString()} 
            gradient="from-emerald-500/20 to-teal-500/5"
            borderColor="border-emerald-500/20"
            textColor="text-emerald-400"
          />
        </div>

        {/* Trends & Source Row */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 mb-6">
          <div className="col-span-1 lg:col-span-8 bg-white/[0.02] border border-white/[0.05] p-6 rounded-2xl backdrop-blur-xl shadow-2xl">
            <div className="flex justify-between items-center">
              <h2 className="text-lg font-semibold text-slate-200">System Trends</h2>
              <div className="px-3 py-1 bg-black/40 rounded-full border border-white/5 text-xs text-slate-400">Events vs Revenue</div>
            </div>
            <TrendAreaChart data={snapshot.trends.events} />
          </div>
          
          <div className="col-span-1 lg:col-span-4 bg-white/[0.02] border border-white/[0.05] p-6 rounded-2xl backdrop-blur-xl shadow-2xl">
            <div className="flex justify-between items-center mb-2">
              <h2 className="text-lg font-semibold text-slate-200">Traffic by Source</h2>
            </div>
            <CircularHeatmap data={snapshot.events_by_source} />
          </div>
        </div>

        {/* Events, Audiences, Products, Alerts Row */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          
          {/* Events by Type */}
          <div className="col-span-1 lg:col-span-4 bg-white/[0.02] border border-white/[0.05] p-6 rounded-2xl backdrop-blur-xl shadow-2xl">
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-lg font-semibold text-slate-200">Events</h2>
            </div>
            <div className="space-y-4">
              {Object.entries(snapshot.events_by_type)
                .sort(([,a], [,b]) => b - a)
                .map(([type, count]) => {
                  const max = Math.max(...Object.values(snapshot.events_by_type));
                  const percent = max > 0 ? (count / max) * 100 : 0;
                  const gradient = EVENT_COLORS[type as EventType] || "from-slate-500 to-slate-400";
                  
                  return (
                    <div key={type} className="group relative">
                      <div className="flex justify-between items-end mb-1.5 z-10 relative">
                        <span className="font-mono text-[11px] text-slate-300 tracking-tight group-hover:text-white transition-colors truncate pr-2">{type}</span>
                        <span className="font-mono text-xs font-semibold text-slate-200">{count.toLocaleString()}</span>
                      </div>
                      <div className="w-full bg-black/50 rounded-full h-1.5 overflow-hidden border border-white/[0.02]">
                        <div 
                          className={`h-full rounded-full bg-gradient-to-r ${gradient} shadow-[0_0_10px_rgba(255,255,255,0.1)] transition-all duration-700 ease-out`}
                          style={{ width: `${percent}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
            </div>
          </div>
          
          {/* Audiences Preview */}
          <div className="col-span-1 lg:col-span-3 bg-white/[0.02] border border-white/[0.05] p-6 rounded-2xl backdrop-blur-xl shadow-2xl">
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-lg font-semibold text-slate-200">Audiences</h2>
            </div>
            <div className="space-y-3">
              {Object.entries(snapshot.audiences)
                .sort(([,a], [,b]) => b - a)
                .map(([audience, count], index) => (
                  <div key={audience} className="flex items-center justify-between p-2 rounded-xl bg-black/20 border border-white/[0.02] hover:border-indigo-500/30 transition-all group cursor-default">
                    <div className="flex items-center gap-2">
                      <div className="w-6 h-6 rounded bg-indigo-500/10 flex items-center justify-center border border-indigo-500/20 group-hover:scale-110 transition-transform">
                        <span className="text-indigo-400 text-[10px] font-bold">#{index + 1}</span>
                      </div>
                      <span className="text-xs font-medium text-slate-300 group-hover:text-white transition-colors">{audience.replace(/_/g, ' ')}</span>
                    </div>
                    <span className="font-mono font-bold text-slate-200 text-xs">{count.toLocaleString()}</span>
                  </div>
              ))}
            </div>
          </div>

          {/* Leaderboards & Alerts */}
          <div className="col-span-1 lg:col-span-5 flex flex-col gap-6">
            <div className="grid grid-cols-2 gap-4">
              <div className="bg-white/[0.02] border border-white/[0.05] p-5 rounded-2xl backdrop-blur-xl shadow-2xl">
                 <h2 className="text-sm font-semibold text-slate-200">Top Visited</h2>
                 <ProductLeaderboard products={snapshot.top_visited_products} type="visited" />
              </div>
              <div className="bg-white/[0.02] border border-white/[0.05] p-5 rounded-2xl backdrop-blur-xl shadow-2xl">
                 <h2 className="text-sm font-semibold text-slate-200">Top Purchased</h2>
                 <ProductLeaderboard products={snapshot.top_purchased_products} type="purchased" />
              </div>
            </div>
            
            <div className="bg-white/[0.02] border border-white/[0.05] p-5 rounded-2xl backdrop-blur-xl shadow-2xl flex-1 flex flex-col">
              <div className="flex justify-between items-center">
                <h2 className="text-sm font-semibold text-slate-200">Live Alerts Feed</h2>
                <div className="flex items-center gap-2 text-xs">
                   <span className="flex h-2 w-2 relative">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75"></span>
                    <span className="relative inline-flex rounded-full h-2 w-2 bg-rose-500"></span>
                  </span>
                  Monitoring
                </div>
              </div>
              <AlertFeed alerts={snapshot.alerts} />
            </div>
          </div>

        </div>
      </div>
    </div>
  );
}


function KpiCard({ title, value, unit, gradient, borderColor, textColor }: { title: string, value: string, unit?: string, gradient: string, borderColor: string, textColor: string }) {
  return (
    <div className={`relative overflow-hidden bg-white/[0.02] p-5 rounded-2xl border ${borderColor} backdrop-blur-xl shadow-2xl group hover:-translate-y-1 transition-all duration-300`}>
      <div className={`absolute inset-0 bg-gradient-to-br ${gradient} opacity-50`} />
      <div className="relative z-10">
        <h2 className="text-xs text-slate-400 font-medium mb-1 tracking-wide uppercase">{title}</h2>
        <div className="flex items-baseline gap-1">
          <div className={`text-3xl font-bold tracking-tighter ${textColor} drop-shadow-sm`}>
            {value}
          </div>
          {unit && <div className={`text-sm font-semibold ${textColor} opacity-80`}>{unit}</div>}
        </div>
      </div>
      
      {/* Decorative background circle */}
      <div className="absolute -right-6 -bottom-6 w-24 h-24 rounded-full bg-white/[0.02] border border-white/[0.05] group-hover:scale-150 transition-transform duration-700 ease-out" />
    </div>
  );
}
