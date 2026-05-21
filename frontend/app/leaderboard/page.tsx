"use client";

import { useQuery } from "@tanstack/react-query";
import { Crown, Medal, Trophy, TrendingDown, TrendingUp } from "lucide-react";
import { api } from "@/lib/api";
import { formatUsd } from "@/lib/format";
import { TopNav } from "@/components/TopNav";
import { TickerTape } from "@/components/TickerTape";
import { TierBadge } from "@/components/TierBadge";

export default function LeaderboardPage() {
  const lb = useQuery({ queryKey: ["lb"], queryFn: api.leaderboard, refetchInterval: 30000 });
  const rows = lb.data ?? [];
  const podium = rows.slice(0, 3);
  const rest = rows.slice(3);

  return (
    <div className="min-h-screen">
      <TopNav />
      <TickerTape />
      <main className="container-x py-8">
        <div className="mb-6 flex items-center gap-3">
          <Trophy className="text-amber" size={28} />
          <div>
            <h1 className="text-3xl font-black tracking-tight">Leaderboard</h1>
            <div className="text-text-3 text-xs">Top traders this week · resets Monday 00:00 UTC</div>
          </div>
        </div>

        {/* Podium */}
        {podium.length >= 3 && (
          <section className="grid md:grid-cols-3 gap-4 mb-8">
            {[1, 0, 2].map((idx) => {
              const r = podium[idx];
              if (!r) return null;
              const tone = idx === 0 ? "podium-1" : idx === 1 ? "podium-2" : "podium-3";
              const Icon = idx === 0 ? Crown : idx === 1 ? Medal : Medal;
              const iconClr = idx === 0 ? "text-amber" : idx === 1 ? "text-violet" : "text-emerald";
              const height = idx === 0 ? "h-[260px] md:order-2" : idx === 1 ? "h-[230px] md:order-1" : "h-[210px] md:order-3";
              return (
                <div key={r.rank} className={`card podium-card ${tone} ${height} p-6 flex flex-col items-center justify-center text-center`}>
                  <Icon size={32} className={iconClr} />
                  <div className={`num-hero text-5xl mt-2 ${iconClr}`}>#{r.rank}</div>
                  <div className="mono text-base mt-3">{r.wallet_short}</div>
                  <div className="mt-1.5"><TierBadge tier={r.tier} /></div>
                  <div className={`num-hero text-2xl mt-3 ${r.realized_pnl_usd >= 0 ? "text-emerald" : "text-rose"}`}>
                    {r.realized_pnl_usd >= 0 ? "+" : ""}{formatUsd(r.realized_pnl_usd)}
                  </div>
                  <div className={`text-xs mono mt-1 ${r.return_pct >= 0 ? "text-emerald/80" : "text-rose/80"}`}>
                    {r.return_pct >= 0 ? "+" : ""}{(r.return_pct * 100).toFixed(1)}% return
                  </div>
                </div>
              );
            })}
          </section>
        )}

        {/* Rest */}
        <section className="card p-1">
          <table className="w-full text-sm">
            <thead className="text-text-3 text-[10px] uppercase tracking-[0.18em] font-semibold">
              <tr className="border-b border-white/5">
                <th className="text-left py-4 px-4 w-16">Rank</th>
                <th className="text-left">Wallet</th>
                <th className="text-left">Tier</th>
                <th className="text-right">Credit</th>
                <th className="text-right">P&L</th>
                <th className="text-right pr-4">Return</th>
              </tr>
            </thead>
            <tbody>
              {rest.map((r) => (
                <tr key={r.rank} className="border-b border-white/[0.03] hover:bg-white/[0.02] transition-colors">
                  <td className="py-3 px-4 mono text-text-3 font-bold">#{r.rank}</td>
                  <td className="py-3 mono text-sm">{r.wallet_short}</td>
                  <td className="py-3"><TierBadge tier={r.tier} /></td>
                  <td className="py-3 text-right mono text-text-2">{formatUsd(r.credit_total_usd)}</td>
                  <td className={`py-3 text-right mono font-bold ${r.realized_pnl_usd >= 0 ? "text-emerald" : "text-rose"}`}>
                    {r.realized_pnl_usd >= 0 ? "+" : ""}{formatUsd(r.realized_pnl_usd)}
                  </td>
                  <td className={`py-3 pr-4 text-right mono font-bold inline-flex items-center gap-1 ${r.return_pct >= 0 ? "text-emerald" : "text-rose"}`}>
                    {r.return_pct >= 0 ? <TrendingUp size={12}/> : <TrendingDown size={12}/>}
                    {r.return_pct >= 0 ? "+" : ""}{(r.return_pct * 100).toFixed(1)}%
                  </td>
                </tr>
              ))}
              {rows.length === 0 && (
                <tr><td colSpan={6} className="py-12 text-center text-text-3">No traders yet this week.</td></tr>
              )}
            </tbody>
          </table>
        </section>
      </main>
    </div>
  );
}
