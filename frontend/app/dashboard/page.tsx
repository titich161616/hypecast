"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import {
  Activity, ArrowRight, ArrowUpRight, Coins, Crown, ExternalLink, Flame, Gauge,
  LineChart, TrendingUp, Wallet, Zap,
} from "lucide-react";
import { api } from "@/lib/api";
import { fetchFeaturedPairs } from "@/lib/featured-pairs";
import { formatUsd, formatPct } from "@/lib/format";
import { TopNav } from "@/components/TopNav";
import { TickerTape } from "@/components/TickerTape";
import { StatTile } from "@/components/StatTile";
import { TierBadge } from "@/components/TierBadge";
import { Sparkline } from "@/components/Sparkline";
import { HoldViolationBanner } from "@/components/HoldViolationBanner";

export default function Dashboard() {
  const me = useQuery({ queryKey: ["me"], queryFn: api.me, refetchInterval: 15000, retry: false });
  const lb = useQuery({ queryKey: ["lb"], queryFn: api.leaderboard, refetchInterval: 30000 });
  const featured = useQuery({
    queryKey: ["featured-pairs"],
    queryFn: fetchFeaturedPairs,
    refetchInterval: 60_000,
    retry: 2,
  });

  // Synthesise platform-wide stats
  const totalCredit = (lb.data ?? []).reduce((a, r) => a + r.credit_total_usd, 0);
  const totalPnl = (lb.data ?? []).reduce((a, r) => a + r.realized_pnl_usd, 0);
  const activeUsers = (lb.data ?? []).length;
  const winRate = (lb.data ?? []).filter((r) => r.realized_pnl_usd > 0).length / Math.max(activeUsers, 1);

  return (
    <div className="min-h-screen">
      <TopNav />
      <TickerTape />

      <main className="container-x py-8">
        <HoldViolationBanner me={me.data} />

        {/* ─── Hero ─── */}
        <section className="mb-8 relative overflow-hidden card p-8">
          <div className="absolute -top-32 -right-32 w-96 h-96 bg-cyan/10 rounded-full blur-3xl pointer-events-none" />
          <div className="absolute -bottom-32 -left-32 w-96 h-96 bg-violet/10 rounded-full blur-3xl pointer-events-none" />

          <div className="relative grid lg:grid-cols-[1fr_400px] gap-6 items-center">
            <div>
              <div className="flex items-center gap-2 mb-3">
                <span className="live-dot" />
                <span className="text-cyan text-xs uppercase tracking-[0.3em] font-bold">Live · Mainnet</span>
              </div>
              <h1 className="text-5xl font-black tracking-tight leading-none mb-3">
                Hold <span className="grad-text">$HYPE</span>. Trade memes.
                <br />Pocket <span className="grad-text">50%</span> of every win.
              </h1>
              <p className="text-text-2 text-base max-w-xl mb-5">
                Your tier of held supply becomes a real-money credit line from the platform's fee pool.
                Win → 50% to your wallet in SOL. Lose → pool eats it.
              </p>
              <div className="flex flex-wrap gap-3">
                <Link href="/trending" className="btn-primary inline-flex items-center gap-2"><Zap size={14}/> Trade now</Link>
                <Link href="/leaderboard" className="btn-ghost inline-flex items-center gap-2">
                  <Crown size={14} /> Leaderboard
                </Link>
              </div>
            </div>

            {/* My-position card */}
            <div className="relative">
              {me.data ? (
                <MyPositionCard data={me.data} />
              ) : (
                <div className="card p-6">
                  <div className="text-text-3 text-xs uppercase tracking-wider mb-2">Your Position</div>
                  <div className="text-text-2 text-sm">Connect wallet & sign in to see your tier, credit line and weekly P&L.</div>
                </div>
              )}
            </div>
          </div>
        </section>

        {/* ─── Platform stat strip ─── */}
        <section className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-8">
          <StatTile label="Total Credit Out" value={formatUsd(totalCredit, { compact: true })} sub="all holders this week" icon={Gauge} tone="cyan" glow />
          <StatTile label="Total P&L (Week)" value={`${totalPnl >= 0 ? "+" : ""}${formatUsd(totalPnl, { compact: true })}`} sub={`from ${activeUsers} traders`} icon={LineChart} tone={totalPnl >= 0 ? "emerald" : "rose"} glow />
          <StatTile label="Win Rate" value={`${(winRate * 100).toFixed(0)}%`} sub="traders in green" icon={TrendingUp} tone="emerald" />
          <StatTile label="Trending Live" value={featured.data?.length ?? 0} sub="tokens featured this round" icon={Flame} tone="amber" />
        </section>

        {/* ─── 2-col: top traders + hot tokens ─── */}
        <section className="grid lg:grid-cols-2 gap-6 mb-8">
          {/* Top traders */}
          <div className="card p-5">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Crown size={18} className="text-amber" />
                <h2 className="font-bold text-base uppercase tracking-wider">Top Traders</h2>
              </div>
              <Link href="/leaderboard" className="text-xs text-cyan flex items-center gap-1 hover:underline">
                Full board <ArrowRight size={12} />
              </Link>
            </div>
            <div className="space-y-2">
              {(lb.data ?? []).slice(0, 5).map((r, i) => (
                <Link href="/leaderboard" key={r.rank} className="flex items-center gap-3 p-2.5 rounded-lg hover:bg-white/[0.03] transition-colors">
                  <div className={`w-8 h-8 rounded-full flex items-center justify-center font-black text-xs ${i === 0 ? "bg-gradient-to-br from-amber/40 to-amber/10 text-amber" : i === 1 ? "bg-gradient-to-br from-violet/40 to-violet/10 text-violet" : i === 2 ? "bg-gradient-to-br from-emerald/40 to-emerald/10 text-emerald" : "bg-white/5 text-text-3"}`}>
                    {r.rank}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="mono text-sm">{r.wallet_short}</span>
                      <TierBadge tier={r.tier} />
                    </div>
                    <div className="text-[11px] text-text-3 mono">Credit {formatUsd(r.credit_total_usd, { compact: true })}</div>
                  </div>
                  <div className="text-right">
                    <div className={`mono font-bold ${r.realized_pnl_usd >= 0 ? "text-emerald" : "text-rose"}`}>
                      {r.realized_pnl_usd >= 0 ? "+" : ""}{formatUsd(r.realized_pnl_usd)}
                    </div>
                    <div className={`text-[11px] mono ${r.return_pct >= 0 ? "text-emerald/80" : "text-rose/80"}`}>
                      {r.return_pct >= 0 ? "+" : ""}{(r.return_pct * 100).toFixed(1)}%
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          </div>

          {/* Hot trending — live from DexScreener */}
          <div className="card p-5">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Flame size={18} className="text-rose" />
                <h2 className="font-bold text-base uppercase tracking-wider">Hot Right Now</h2>
                {featured.data && featured.data.length > 0 && <span className="live-dot ml-1" />}
              </div>
              <Link href="/trending" className="text-xs text-cyan flex items-center gap-1 hover:underline">
                All tokens <ArrowRight size={12} />
              </Link>
            </div>
            <div className="space-y-2">
              {(featured.data ?? []).slice(0, 5).map((t) => {
                const up = t.change24h != null && t.change24h >= 0;
                return (
                  <a
                    key={t.pair}
                    href={t.url}
                    target="_blank"
                    rel="noopener"
                    className="flex items-center gap-3 p-2.5 rounded-lg hover:bg-white/[0.03] transition-colors"
                  >
                    {t.imageUrl ? (
                      <img src={t.imageUrl} alt="" className="w-9 h-9 rounded-full ring-1 ring-white/10 object-cover" />
                    ) : (
                      <div
                        className="w-9 h-9 rounded-full flex items-center justify-center font-bold text-xs text-white"
                        style={{ background: `linear-gradient(135deg, ${t.tint}aa, ${t.tint}55)` }}
                      >
                        {(t.symbol ?? "?").slice(0, 2)}
                      </div>
                    )}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-bold">${t.symbol}</span>
                        {t.change24h != null && (
                          <span className={`chip ${up ? "chip-emerald" : "chip-rose"}`}>
                            {up ? "+" : ""}{t.change24h.toFixed(1)}%
                          </span>
                        )}
                      </div>
                      <div className="text-[11px] text-text-3 mono">
                        MC {t.mc ? formatUsd(t.mc, { compact: true }) : "—"} · Liq {t.liq ? formatUsd(t.liq, { compact: true }) : "—"}
                      </div>
                    </div>
                    <button className="btn-buy inline-flex items-center gap-1">
                      <ExternalLink size={12} /> View
                    </button>
                  </a>
                );
              })}
              {(!featured.data || featured.data.length === 0) && (
                <div className="text-center text-text-3 text-sm py-6">Loading live prices…</div>
              )}
            </div>
          </div>
        </section>

        {/* ─── How it works ─── */}
        <section className="card p-6">
          <div className="flex items-center gap-2 mb-5">
            <Zap size={18} className="text-cyan" />
            <h2 className="font-bold text-base uppercase tracking-wider">How it works</h2>
          </div>
          <div className="grid md:grid-cols-4 gap-4">
            {[
              { n: "01", t: "Hold $HYPE", d: "Buy 0.05%+ supply on pump.fun. Held wallets get a tier." },
              { n: "02", t: "Earn Credit", d: "Your tier × supply % × pool size = your weekly USD credit." },
              { n: "03", t: "Trade", d: "Use credit on the Trending page. Pump.fun memes only." },
              { n: "04", t: "Win → SOL", d: "50% of profit hits your wallet instantly. Lose → pool eats." },
            ].map((s) => (
              <div key={s.n} className="card p-4">
                <div className="num-hero text-cyan text-xl mb-2">{s.n}</div>
                <div className="font-bold mb-1">{s.t}</div>
                <div className="text-text-3 text-xs">{s.d}</div>
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}

function MyPositionCard({ data }: { data: any }) {
  const used = data.credit_used_usd;
  const total = data.credit_total_usd;
  const usedPct = total > 0 ? (used / total) * 100 : 0;
  return (
    <div className="card hot p-6 relative">
      <div className="flex items-center justify-between mb-3">
        <div className="text-text-3 text-[10px] uppercase tracking-[0.18em] font-bold">Your position</div>
        <TierBadge tier={data.tier} size="md" />
      </div>
      <div className="mb-4">
        <div className="text-text-3 text-xs mb-1">Credit Line</div>
        <div className="num-hero text-3xl text-cyan mb-2">{formatUsd(data.credit_total_usd)}</div>
        <div className="h-2 bg-black/40 rounded-full overflow-hidden">
          <div className="h-full bg-gradient-to-r from-cyan to-emerald" style={{ width: `${Math.min(usedPct, 100)}%` }} />
        </div>
        <div className="flex justify-between text-[11px] text-text-3 mono mt-1.5">
          <span>used {formatUsd(used)}</span>
          <span>remaining {formatUsd(data.credit_remaining_usd)}</span>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div>
          <div className="text-[10px] text-text-3 uppercase tracking-wider flex items-center gap-1">
            Supply Held
            <span
              title="Frozen = snapshot used for this week's credit (locked Sunday). Live = your real on-chain balance right now."
              className="text-text-4 cursor-help"
            >ⓘ</span>
          </div>
          <div className="flex items-baseline gap-2">
            <span className="mono font-bold">{(data.supply_pct * 100).toFixed(3)}%</span>
            <span className="text-[9px] text-text-4 uppercase tracking-wider">frozen</span>
          </div>
          {data.live_supply_pct != null && (
            <div className="flex items-baseline gap-2 mt-1">
              <span
                className={`mono text-xs font-bold ${
                  data.live_supply_pct < data.supply_pct
                    ? "text-rose"
                    : data.live_supply_pct > data.supply_pct
                    ? "text-emerald"
                    : "text-text-2"
                }`}
              >
                {(data.live_supply_pct * 100).toFixed(3)}%
              </span>
              <span className="text-[9px] text-text-4 uppercase tracking-wider flex items-center gap-1">
                <span className="live-dot inline-block w-1.5 h-1.5" /> live
              </span>
            </div>
          )}
        </div>
        <div>
          <div className="text-[10px] text-text-3 uppercase tracking-wider">P&L (week)</div>
          <div className={`mono font-bold ${data.realized_pnl_week >= 0 ? "text-emerald" : "text-rose"}`}>
            {data.realized_pnl_week >= 0 ? "+" : ""}{formatUsd(data.realized_pnl_week)}
          </div>
        </div>
      </div>
      {data.in_cooldown && (
        <div className="mt-4 chip chip-rose w-full justify-center py-2">⚠️ Cooldown active until Monday</div>
      )}
    </div>
  );
}
