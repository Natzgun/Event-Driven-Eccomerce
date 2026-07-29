import React from "react";
import { RadialBarChart, RadialBar, Tooltip, ResponsiveContainer, Legend } from "recharts";

interface Props {
  data: Record<string, number> | undefined;
}

const COLORS = {
  web: "#3b82f6",     // blue-500
  mobile: "#8b5cf6",  // violet-500
  pos: "#ec4899",     // pink-500
  default: "#64748b"  // slate-500
};

export function CircularHeatmap({ data }: Props) {
  if (!data || Object.keys(data).length === 0) {
    return <div className="h-full w-full flex items-center justify-center text-slate-500 text-sm italic">Sin datos de origen</div>;
  }


  const chartData = Object.entries(data).map(([name, value]) => ({
    name: name.toUpperCase(),
    value,
    fill: COLORS[name as keyof typeof COLORS] || COLORS.default
  })).sort((a, b) => b.value - a.value); // Ordenamos para que el mayor sea el anillo exterior

  return (
    <div className="h-[250px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <RadialBarChart 
          cx="50%" 
          cy="50%" 
          innerRadius="30%" 
          outerRadius="100%" 
          barSize={15} 
          data={chartData}
        >
          <RadialBar
            minAngle={15}
            label={{ position: 'insideStart', fill: '#fff', fontSize: 11, fontWeight: 'bold' }}
            background={{ fill: 'rgba(255, 255, 255, 0.05)' }}
            dataKey="value"
            cornerRadius={10}
          />
          <Tooltip 
            cursor={{ fill: 'rgba(255,255,255,0.1)' }}
            contentStyle={{ backgroundColor: 'rgba(15, 23, 42, 0.9)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px' }}
            itemStyle={{ color: '#e2e8f0' }}
          />
          <Legend iconSize={10} layout="vertical" verticalAlign="middle" wrapperStyle={{ right: 0, color: '#94a3b8', fontSize: '12px' }} />
        </RadialBarChart>
      </ResponsiveContainer>
    </div>
  );
}
