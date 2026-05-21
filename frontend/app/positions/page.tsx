"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, Clock, Coins, TrendingDown, TrendingUp, X } from "lucide-react";
import { api, type Position } from "@/lib/api";
import { formatUsd } from "@/lib/format";
import { TopNav } from "@/components/TopNav";
import { TickerTape } from "@/components/TickerTape";
import { HoldViolationBanner } from "@/components/HoldViolationBanner";

export default function PositionsPage() {
  const positions = useQuery({ queryKey: ["positions"], queryFn: api.positions, refetchInterval: 10000, retry: false });
  const me = useQuery({ queryKey: ["me"], queryFn: api.me, retry: false });
  const qc = useQueryClient();
  const close = useMutation({
    mutationFn: (id: string) => api.closeTrade(id),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: ["positions"] });
      qc.invalidateQueries({ queryKey: ["me"] });
      if (data.payout_forfeited) {
        alert(`⚠️ ${data.forfeit_reason ?? "Your payout was forfeited because you sold $HYPE this week."}`);
      }
    },
  });

  const willForfeit = me.data?.sold_mid_week ?? false;
  const onClose = (id: string) => {
    if (willForfeit) {
      const ok = confirm(
        "⚠️ You sold $HYPE this week.\n\n" +
        "If this position closes in profit, 100% will go to the pool — you'll get $0 in payout.\n\n" +
        "Close anyway?"
      );
      if (!ok) return;
    }
    close.mutate(id);
  };

  const open = (positions.data ?? []).filter((p) => p.status === "open");
  const closed = (positions.data ?? []).filter((p) => p.status !== "open");

  // Aggregate stats
  const totalOpenValue = open.reduce((a, p) => a + p.entry_amount_usd, 0);
  const totalClosedPnl = closed.reduce((a, p) => a + (p.realized_pnl_usd ?? 0), 0);
  const wins = closed.filter((p) => (p.realized_pnl_usd ?? 0) > 0).length;
  const losses = closed.length - wins;

  return (
    <div className="min-h-screen">
      <TopNav />
      <TickerTape />
      <main className="container-x py-8">
        <HoldViolationBanner me={me.data} />

        <div className="mb-6 flex items-center gap-3">
          <Coins size={28} className="text-cyan" />
          <div>
            <h1 className="text-3xl font-black tracking-tight">Positions</h1>
            <div className="text-text-3 text-xs">Live PnL · auto-close at SL/TP/expiry</div>
          </div>
        </div>

        {/* Stats strip */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
          <div className="card p-4">
            <div className="text-text-3 text-[10px] uppercase tracking-[0.18em] font-bold mb-1">Open value</div>
            <div className="num-hero text-2xl text-cyan">{formatUsd(totalOpenValue)}</div>
            <div className="text-xs text-text-3 mono mt-1">{open.length} positions</div>
          </div>
          <div className="card p-4">
            <div className="text-text-3 text-[10px] uppercase tracking-[0.18em] font-bold mb-1">Realized P&L</div>
            <div className={`num-hero text-2xl ${totalClosedPnl >= 0 ? "text-emerald" : "text-rose"}`}>
              {totalClosedPnl >= 0 ? "+" : ""}{formatUsd(totalClosedPnl)}
            </div>
            <div className="text-xs text-text-3 mono mt-1">across {closed.length} trades</div>
          </div>
          <div className="card p-4">
            <div className="text-text-3 text-[10px] uppercase tracking-[0.18em] font-bold mb-1">Win Rate</div>
            <div className="num-hero text-2xl text-emerald">
              {closed.length > 0 ? `${((wins / closed.length) * 100).toFixed(0)}%` : "—"}
            </div>
            <div className="text-xs text-text-3 mono mt-1">{wins}W · {losses}L</div>
          </div>
          <div className="card p-4">
            <div className="text-text-3 text-[10px] uppercase tracking-[0.18em] font-bold mb-1">Best trade</div>
            <div className="num-hero text-2xl text-emerald">
              {closed.length > 0 ? `+${formatUsd(Math.max(0, ...closed.map((p) => p.realized_pnl_usd ?? 0)))}` : "—"}
            </div>
            <div className="text-xs text-text-3 mono mt-1">single position win</div>
          </div>
        </div>

        {/* Open */}
        <h2 className="text-sm uppercase tracking-[0.18em] text-text-3 font-bold mb-3">Open ({open.length})</h2>
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-3 mb-8">
          {open.length === 0 && <div className="card p-8 col-span-full text-center text-text-3">No open positions. Hit Trending → Buy to open one.</div>}
          {open.map((p) => <OpenCard key={p.id} pos={p} onClose={() => onClose(p.id)} closing={close.isPending && close.variables === p.id} willForfeit={willForfeit} />)}
        </div>

        {/* Closed */}
        <h2 className="text-sm uppercase tracking-[0.18em] text-text-3 font-bold mb-3">Closed ({closed.length})</h2>
        <div className="card p-1">
          <table className="w-full text-sm">
            <thead className="text-text-3 text-[10px] uppercase tracking-wider">
              <tr className="border-b border-white/5">
                <th className="text-left py-3 px-4">Token</th>
                <th className="text-right">Entry</th>
                <th className="text-right">Exit</th>
                <th className="text-right">Position</th>
                <th className="text-right pr-4">P&L</th>
              </tr>
            </thead>
            <tbody>
              {closed.map((p) => (
                <tr key={p.id} className="border-b border-white/[0.03]">
                  <td className="py-3 px-4 mono text-xs">{p.mint.slice(0, 6)}…</td>
                  <td className="text-right mono text-xs">{formatUsd(p.entry_price_usd, { precision: 6 })}</td>
                  <td className="text-right mono text-xs">{p.exit_price_usd ? formatUsd(p.exit_price_usd, { precision: 6 }) : "—"}</td>
                  <td className="text-right mono text-xs">{formatUsd(p.entry_amount_usd)}</td>
                  <td className={`text-right pr-4 mono font-bold inline-flex items-center gap-1 justify-end ${(p.realized_pnl_usd ?? 0) >= 0 ? "text-emerald" : "text-rose"}`}>
                    {(p.realized_pnl_usd ?? 0) >= 0 ? <TrendingUp size={11}/> : <TrendingDown size={11}/>}
                    {p.realized_pnl_usd != null ? `${p.realized_pnl_usd >= 0 ? "+" : ""}${formatUsd(p.realized_pnl_usd)}` : "—"}
                  </td>
                </tr>
              ))}
              {closed.length === 0 && (
                <tr><td colSpan={5} className="py-8 text-center text-text-3 text-xs">No closed positions yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </main>
    </div>
  );
}

function OpenCard({ pos, onClose, closing, willForfeit }: { pos: Position; onClose: () => void; closing: boolean; willForfeit: boolean }) {
  const ageMin = Math.floor((Date.now() - new Date(pos.opened_at).getTime()) / 60000);
  return (
    <div className={`card p-4 ${willForfeit ? "rose" : ""}`}>
      <div className="flex items-center justify-between mb-3">
        <div className="mono font-bold">{pos.mint.slice(0, 6)}…{pos.mint.slice(-4)}</div>
        <span className={`chip ${willForfeit ? "chip-rose" : "chip-cyan"}`}>{willForfeit ? "PAYOUT FORFEITED" : "OPEN"}</span>
      </div>
      <div className="grid grid-cols-2 gap-2 text-xs mb-3">
        <div>
          <div className="text-text-3 text-[10px] uppercase tracking-wider">Entry</div>
          <div className="mono">{formatUsd(pos.entry_price_usd, { precision: 6 })}</div>
        </div>
        <div>
          <div className="text-text-3 text-[10px] uppercase tracking-wider">Size</div>
          <div className="mono font-bold text-cyan">{formatUsd(pos.entry_amount_usd)}</div>
        </div>
        <div>
          <div className="text-text-3 text-[10px] uppercase tracking-wider">TP</div>
          <div className="mono text-emerald">{pos.take_profit_pct ? `+${(pos.take_profit_pct * 100).toFixed(0)}%` : "—"}</div>
        </div>
        <div>
          <div className="text-text-3 text-[10px] uppercase tracking-wider">SL</div>
          <div className="mono text-rose">{(pos.stop_loss_pct * 100).toFixed(0)}%</div>
        </div>
      </div>
      <div className="flex items-center justify-between text-[11px] text-text-3 mb-3">
        <span className="inline-flex items-center gap-1"><Clock size={10}/> {ageMin}m ago</span>
        <span className="mono">fee {formatUsd(pos.platform_fee_usd)}</span>
      </div>
      <button onClick={onClose} disabled={closing} className="w-full btn-sell">
        {closing ? "Selling…" : "Sell now"}
      </button>
    </div>
  );
}
