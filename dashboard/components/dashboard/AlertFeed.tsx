import React from "react";
import { AlertEvent } from "../../lib/contracts";
import { AlertTriangle, Info, ShieldAlert } from "lucide-react";

interface Props {
  alerts: AlertEvent[];
}

export function AlertFeed({ alerts }: Props) {
  if (!alerts || alerts.length === 0) {
    return (
      <div className="h-full min-h-[150px] flex flex-col items-center justify-center text-slate-500 text-sm border border-dashed border-white/10 rounded-xl m-4">
        <ShieldAlert className="opacity-20 mb-2" size={32} />
        <span>Sin alertas activas</span>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-2 mt-4 max-h-[300px] overflow-y-auto pr-2 custom-scrollbar">
      {alerts.map((alert, idx) => {
        const isCritical = alert.severity === "CRITICAL";
        const isWarning = alert.severity === "WARNING";
        
        const bgColor = isCritical ? "bg-rose-500/10" : isWarning ? "bg-amber-500/10" : "bg-blue-500/10";
        const borderColor = isCritical ? "border-rose-500/20" : isWarning ? "border-amber-500/20" : "border-blue-500/20";
        const textColor = isCritical ? "text-rose-400" : isWarning ? "text-amber-400" : "text-blue-400";
        const Icon = isCritical ? ShieldAlert : isWarning ? AlertTriangle : Info;

        return (
          <div key={`${alert.timestamp}-${idx}`} className={`p-3 rounded-lg border ${borderColor} ${bgColor} flex items-start gap-3 animate-in fade-in slide-in-from-right-4 duration-300`}>
            <div className={`mt-0.5 ${textColor}`}>
              <Icon size={16} />
            </div>
            <div className="flex-1">
              <div className="flex justify-between items-start mb-1">
                <span className={`text-xs font-bold tracking-wider uppercase ${textColor}`}>{alert.type}</span>
                <span className="text-[10px] text-slate-500 font-mono">
                  {new Date(alert.timestamp).toLocaleTimeString()}
                </span>
              </div>
              <p className="text-sm text-slate-300 leading-snug">{alert.message}</p>
              {alert.dimension && (
                <div className="mt-2 inline-block px-2 py-0.5 rounded bg-black/30 text-[10px] text-slate-400 border border-white/5 font-mono">
                  {alert.dimension}
                </div>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
