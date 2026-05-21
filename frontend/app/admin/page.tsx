"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";
import { Check, X, Trash2, Camera, Plus, AlertTriangle } from "lucide-react";
import { api } from "@/lib/api";
import { formatUsd, formatPct, tierColor } from "@/lib/format";

export default function AdminPage() {
  const me = useQuery({ queryKey: ["me"], queryFn: api.me, retry: false });

  // Show "not admin" view if the /trending/pending call 403s
  const pending = useQuery({
    queryKey: ["admin-pending"],
    queryFn: api.adminTrendingPending,
    retry: false,
  });
  const pool = useQuery({ queryKey: ["admin-pool"], queryFn: api.adminPool, retry: false });
  const users = useQuery({ queryKey: ["admin-users"], queryFn: api.adminUsers, retry: false });
  const approved = useQuery({ queryKey: ["trending"], queryFn: api.trending });

  const qc = useQueryClient();
  const refetchAll = () => {
    qc.invalidateQueries({ queryKey: ["admin-pending"] });
    qc.invalidateQueries({ queryKey: ["trending"] });
    qc.invalidateQueries({ queryKey: ["admin-pool"] });
    qc.invalidateQueries({ queryKey: ["admin-users"] });
  };

  const approve = useMutation({ mutationFn: api.adminApprove, onSuccess: refetchAll });
  const reject = useMutation({ mutationFn: api.adminReject, onSuccess: refetchAll });
  const remove = useMutation({ mutationFn: api.adminRemove, onSuccess: refetchAll });
  const snapshot = useMutation({ mutationFn: api.adminSnapshotNow, onSuccess: refetchAll });

  const [topupAmount, setTopupAmount] = useState("");
  const [topupNote, setTopupNote] = useState("");
  const topup = useMutation({
    mutationFn: () => api.adminPoolTopup(Number(topupAmount), topupNote || undefined),
    onSuccess: () => {
      setTopupAmount("");
      setTopupNote("");
      refetchAll();
    },
  });

  if (pending.isError) {
    return (
      <main className="min-h-screen px-6 py-8 max-w-6xl mx-auto">
        <Link href="/" className="text-text-3 hover:text-text-1">← back</Link>
        <div className="card p-8 mt-8 border-rose/30">
          <AlertTriangle className="text-rose mb-3" />
          <h2 className="text-xl font-bold text-rose mb-2">Admin access required</h2>
          <p className="text-text-3">
            Your wallet ({me.data?.wallet || "not signed in"}) isn't in <code className="mono text-amber">ADMIN_WALLETS</code> on the server.
            SSH in and add it:
          </p>
          <pre className="mt-3 bg-bg-3 p-3 rounded mono text-xs overflow-x-auto">
{`ssh root@<HETZNER_HOST>
sed -i 's/^ADMIN_WALLETS=.*/ADMIN_WALLETS=<YOUR_WALLET>/' /opt/hypecast/.env
systemctl restart hypecast`}
          </pre>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen px-6 py-8 max-w-6xl mx-auto">
      <header className="flex items-center justify-between mb-6">
        <Link href="/" className="text-text-3 hover:text-text-1">← back</Link>
        <h1 className="text-2xl font-bold">Admin</h1>
        <span />
      </header>

      {/* Pool stats */}
      <section className="mb-8">
        <h2 className="text-sm uppercase tracking-wider text-text-3 mb-3">Pool — week {pool.data?.week_start}</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
          <Stat label="Current Balance" value={pool.data ? formatUsd(pool.data.current_balance) : "—"} accent="cyan" />
          <Stat label="Active Users" value={pool.data?.active_users ?? 0} />
          <Stat label="Fees Collected" value={pool.data ? formatUsd(pool.data.fees_collected) : "—"} />
          <Stat label="Platform Fees" value={pool.data ? formatUsd(pool.data.platform_trade_fees) : "—"} />
          <Stat label="Treasury Topup" value={pool.data ? formatUsd(pool.data.treasury_topup) : "—"} />
          <Stat label="Trading P&L" value={pool.data ? formatUsd(pool.data.trading_pnl) : "—"} accent={pool.data && pool.data.trading_pnl >= 0 ? "emerald" : "rose"} />
          <Stat label="Payouts Total" value={pool.data ? formatUsd(pool.data.payouts_total) : "—"} />
          <Stat label="Starting Balance" value={pool.data ? formatUsd(pool.data.starting_balance) : "—"} />
        </div>

        <div className="card p-4">
          <h3 className="font-semibold mb-3">Top up pool (manual treasury inject)</h3>
          <div className="flex gap-2">
            <input type="number" placeholder="USD amount" value={topupAmount}
              onChange={(e) => setTopupAmount(e.target.value)}
              className="bg-bg-3 border border-stroke-soft rounded-lg px-3 py-2 mono w-32" />
            <input type="text" placeholder="note (optional)" value={topupNote}
              onChange={(e) => setTopupNote(e.target.value)}
              className="bg-bg-3 border border-stroke-soft rounded-lg px-3 py-2 flex-1" />
            <button
              disabled={!topupAmount || Number(topupAmount) <= 0 || topup.isPending}
              onClick={() => topup.mutate()}
              className="btn-primary inline-flex items-center gap-1"
            >
              <Plus size={14} /> {topup.isPending ? "..." : "Add"}
            </button>
          </div>
          <p className="text-xs text-text-3 mt-2">Remember to also send the equivalent SOL to the Treasury Wallet on-chain.</p>
        </div>
      </section>

      {/* Snapshot trigger */}
      <section className="mb-8 card p-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-semibold">Manual snapshot</h3>
            <p className="text-text-3 text-xs">Force a holdings snapshot now (normally runs at 00:00 UTC).</p>
          </div>
          <button
            disabled={snapshot.isPending}
            onClick={() => snapshot.mutate()}
            className="px-4 py-2 rounded-lg bg-cyan/10 text-cyan border border-cyan/30 hover:bg-cyan/20 inline-flex items-center gap-1"
          >
            <Camera size={14} /> {snapshot.isPending ? "Snapshotting..." : "Snapshot now"}
          </button>
        </div>
        {snapshot.data && (
          <p className="text-emerald text-sm mt-2">✓ Snapshotted {snapshot.data.users_snapshotted} users</p>
        )}
      </section>

      {/* Pending trending */}
      <section className="mb-8">
        <h2 className="text-sm uppercase tracking-wider text-text-3 mb-3">
          Trending — pending approval ({pending.data?.length ?? 0})
        </h2>
        <div className="space-y-2">
          {pending.data?.length === 0 && <p className="text-text-3 text-sm">Nothing pending. Algo will populate every 15 min.</p>}
          {pending.data?.map((t) => (
            <div key={t.mint} className="card p-3 flex items-center gap-3">
              {t.image_url ? <img src={t.image_url} className="w-8 h-8 rounded-full" alt="" /> : <div className="w-8 h-8 rounded-full bg-bg-3" />}
              <div className="flex-1">
                <div className="font-bold">{t.symbol ?? "?"} <span className="text-text-3 font-normal text-xs mono">{t.mint.slice(0, 6)}…{t.mint.slice(-4)}</span></div>
                <div className="text-xs text-text-3 mono">MC {t.market_cap_usd ? formatUsd(t.market_cap_usd, { compact: true }) : "—"} · Liq {t.liquidity_usd ? formatUsd(t.liquidity_usd, { compact: true }) : "—"} · score {t.score?.toFixed(0) ?? "—"}</div>
              </div>
              <button onClick={() => approve.mutate(t.mint)} className="px-3 py-1.5 rounded bg-emerald/10 text-emerald border border-emerald/30 inline-flex items-center gap-1"><Check size={12} /> Approve</button>
              <button onClick={() => reject.mutate(t.mint)} className="px-3 py-1.5 rounded bg-rose/10 text-rose border border-rose/30 inline-flex items-center gap-1"><X size={12} /> Reject</button>
            </div>
          ))}
        </div>
      </section>

      {/* Approved trending */}
      <section className="mb-8">
        <h2 className="text-sm uppercase tracking-wider text-text-3 mb-3">
          Trending — live ({approved.data?.length ?? 0})
        </h2>
        <div className="space-y-2">
          {approved.data?.map((t) => (
            <div key={t.mint} className="card p-3 flex items-center gap-3">
              {t.image_url ? <img src={t.image_url} className="w-8 h-8 rounded-full" alt="" /> : <div className="w-8 h-8 rounded-full bg-bg-3" />}
              <div className="flex-1">
                <div className="font-bold">{t.symbol ?? "?"} <span className="text-text-3 font-normal text-xs mono">{t.mint.slice(0, 6)}…</span></div>
                <div className="text-xs text-text-3 mono">MC {t.market_cap_usd ? formatUsd(t.market_cap_usd, { compact: true }) : "—"} · Liq {t.liquidity_usd ? formatUsd(t.liquidity_usd, { compact: true }) : "—"}</div>
              </div>
              <button onClick={() => remove.mutate(t.mint)} className="px-3 py-1.5 rounded bg-rose/10 text-rose border border-rose/30 inline-flex items-center gap-1"><Trash2 size={12} /> Remove</button>
            </div>
          ))}
        </div>
      </section>

      {/* Users this week */}
      <section className="mb-8">
        <h2 className="text-sm uppercase tracking-wider text-text-3 mb-3">
          Users this week ({users.data?.length ?? 0})
        </h2>
        <div className="card p-4">
          <table className="w-full text-sm">
            <thead className="text-text-3 text-xs uppercase tracking-wider">
              <tr>
                <th className="text-left py-2">Wallet</th>
                <th className="text-left">Tier</th>
                <th className="text-right">Supply%</th>
                <th className="text-right">Credit</th>
                <th className="text-right">Used</th>
                <th className="text-right">P&L</th>
                <th className="text-center">Cooldown</th>
              </tr>
            </thead>
            <tbody>
              {users.data?.map((u) => (
                <tr key={u.wallet} className="border-t border-stroke-soft/40">
                  <td className="py-2 mono">{u.wallet.slice(0, 6)}…{u.wallet.slice(-4)}</td>
                  <td className={tierColor(u.tier)}>{u.tier}</td>
                  <td className="text-right mono">{formatPct(u.supply_pct, 3)}</td>
                  <td className="text-right mono">{formatUsd(u.credit_total)}</td>
                  <td className="text-right mono">{formatUsd(u.credit_used)}</td>
                  <td className={`text-right mono ${u.realized_pnl >= 0 ? "text-emerald" : "text-rose"}`}>{formatUsd(u.realized_pnl)}</td>
                  <td className="text-center">{u.in_cooldown ? <span className="text-rose">⚠️</span> : <span className="text-emerald">✓</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}

function Stat({ label, value, accent }: { label: string; value: React.ReactNode; accent?: "cyan" | "emerald" | "rose" }) {
  const cls = accent === "cyan" ? "text-cyan" : accent === "emerald" ? "text-emerald" : accent === "rose" ? "text-rose" : "text-text-1";
  return (
    <div className="card p-3">
      <div className="text-text-3 text-xs uppercase tracking-wider mb-1">{label}</div>
      <div className={`text-lg font-bold mono ${cls}`}>{value}</div>
    </div>
  );
}
