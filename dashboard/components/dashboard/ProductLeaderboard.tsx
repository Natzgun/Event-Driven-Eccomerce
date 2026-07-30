import React from "react";
import { TrendingUp, ShoppingBag } from "lucide-react";
import { getProductName } from "../../lib/products";

interface Product {
  product_id: string;
  count: number;
}

interface Props {
  products: Product[];
  type: "visited" | "purchased";
}

export function ProductLeaderboard({ products, type }: Props) {
  const isVisited = type === "visited";
  const colorClass = isVisited ? "text-blue-400" : "text-emerald-400";
  const bgClass = isVisited ? "bg-blue-500" : "bg-emerald-500";
  const Icon = isVisited ? TrendingUp : ShoppingBag;

  if (!products || products.length === 0) {
    return <div className="p-4 text-slate-500 text-sm italic">No hay productos en el ranking aún.</div>;
  }

  const maxCount = Math.max(...products.map(p => p.count));

  return (
    <div className="space-y-3 mt-4">
      {products.slice(0, 5).map((product, index) => {
        const percent = maxCount > 0 ? (product.count / maxCount) * 100 : 0;
        
        return (
          <div key={product.product_id} className="relative p-3 bg-black/20 rounded-lg border border-white/[0.02] overflow-hidden group">
            <div 
              className={`absolute left-0 top-0 bottom-0 ${bgClass} opacity-10 transition-all duration-700 ease-out`}
              style={{ width: `${percent}%` }}
            />
            <div className="relative flex justify-between items-center z-10">
              <div className="flex items-center gap-3">
                <div className={`w-6 h-6 rounded flex items-center justify-center bg-white/5 font-mono text-xs font-bold ${colorClass}`}>
                  {index + 1}
                </div>
                <div className="font-medium text-slate-300 text-sm group-hover:text-white transition-colors">
                  {getProductName(product.product_id)}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-slate-200 font-bold">{product.count.toLocaleString()}</span>
                <Icon size={14} className={`${colorClass} opacity-50`} />
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
