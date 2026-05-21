"use client";
import { useQuery } from "@tanstack/react-query";
import { Activity } from "lucide-react";
import { api } from "@/lib/api";
import { formatUsd } from "@/lib/format";

export function TickerTape() {
  // Reuse leaderboard data as a proxy for "recent activity"
  const lb = useQuery({ queryKey: ["lb"], queryFn: api.leaderboard, refetchInterval: 30000 });
  const items = lb.data ?? [];
  if (items.length === 0) {
    return (
      <div className="border-y border-white/5 bg-black/40">
        <div className="container-x py-2 flex items-center gap-3 text-xs text-text-3">
          <Activity size={12} className="text-cyan" />
          <span className="uppercase tracking-wider">waiting for live trades…</span>
        </div>
      </div>
    );
  }
  // Build a doubled list so the marquee can scroll seamlessly
  const all = [...items, ...items];
  return (
    <div className="border-y border-white/5 bg-black/40 overflow-hidden">
      <div className="ticker-track py-2">
        {all.map((r, i) => (
          <span key={i} className="inline-flex items-center gap-2 px-6 text-xs whitespace-nowrap">
            <span className="live-dot" />
            <span className="mono text-text-2">{r.wallet_short}</span>
            <span className={`mono font-bold ${r.realized_pnl_usd >= 0 ? "text-emerald" : "text-rose"}`}>
              {r.realized_pnl_usd >= 0 ? "+" : ""}{formatUsd(r.realized_pnl_usd)}
            </span>
            <span className={`mono ${r.return_pct >= 0 ? "text-emerald" : "text-rose"}`}>
              ({r.return_pct >= 0 ? "+" : ""}{(r.return_pct * 100).toFixed(1)}%)
            </span>
            <span className="text-text-4">·</span>
          </span>
        ))}
      </div>
    </div>
  );
}
