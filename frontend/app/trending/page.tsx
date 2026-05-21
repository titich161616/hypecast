"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Activity, Flame, Search, X, Zap } from "lucide-react";
import { api } from "@/lib/api";
import { fetchFeaturedPairs, type EnrichedPair } from "@/lib/featured-pairs";
import { formatUsd } from "@/lib/format";
import { TopNav } from "@/components/TopNav";
import { TickerTape } from "@/components/TickerTape";
import { Sparkline } from "@/components/Sparkline";
import { HoldViolationBanner } from "@/components/HoldViolationBanner";

export default function TrendingPage() {
  const featured = useQuery({
    queryKey: ["featured-pairs"],
    queryFn: fetchFeaturedPairs,
    refetchInterval: 60_000,
    retry: 2,
  });
  const me = useQuery({ queryKey: ["me"], queryFn: api.me, retry: false });
  const [filter, setFilter] = useState("");

  const list = (featured.data ?? []).filter((t) => {
    if (!filter) return true;
    const q = filter.toLowerCase();
    return (
      t.symbol.toLowerCase().includes(q) ||
      t.name.toLowerCase().includes(q) ||
      t.pair.toLowerCase().includes(q) ||
      (t.mint ?? "").toLowerCase().includes(q)
    );
  });

  return (
    <div className="min-h-screen">
      <TopNav />
      <TickerTape />
      <main className="container-x py-8">
        <HoldViolationBanner me={me.data} />

        <div className="flex items-center justify-between mb-6 flex-wrap gap-3">
          <div className="flex items-center gap-3">
            <Flame className="text-rose" size={28} />
            <div>
              <h1 className="text-3xl font-black tracking-tight">Trending</h1>
              <div className="text-text-3 text-xs flex items-center gap-2">
                <span className="live-dot" /> {list.length} tokens · live prices · refresh 60s
              </div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="relative">
              <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-text-3" />
              <input
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
                placeholder="symbol, name, mint…"
                className="bg-black/40 border border-white/8 rounded-lg pl-9 pr-3 py-2 text-sm w-64 mono focus:outline-none focus:border-cyan/50"
              />
            </div>
            {me.data && (
              <div className="card px-4 py-2">
                <div className="text-[10px] text-text-3 uppercase tracking-wider">Credit</div>
                <div className="text-cyan font-bold mono">{formatUsd(me.data.credit_remaining_usd)}</div>
              </div>
            )}
          </div>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {list.map((t) => (
            <TrendingCard key={t.pair} token={t} />
          ))}
        </div>

        {featured.isPending && (
          <div className="card p-12 text-center">
            <Activity className="mx-auto text-text-4 mb-3 animate-pulse" size={32} />
            <div className="text-text-2 font-bold">Fetching live prices…</div>
          </div>
        )}

        {!featured.isPending && list.length === 0 && (
          <div className="card p-12 text-center">
            <Activity className="mx-auto text-text-4 mb-3" size={32} />
            <div className="text-text-2 font-bold">No tokens match your filter</div>
            <div className="text-text-3 text-sm">Edit the search above or clear the filter.</div>
          </div>
        )}
      </main>
    </div>
  );
}

function TrendingCard({ token }: { token: EnrichedPair }) {
  const [tradeOpen, setTradeOpen] = useState(false);
  const isHot = token.change24h != null && token.change24h > 20;
  const up = token.change24h != null && token.change24h >= 0;
  // Mock sparkline data — replace with real OHLCV when available
  const mockSpark = Array.from({ length: 12 }, (_, i) => 50 + Math.sin(i * 0.7) * 15 + Math.random() * 10);
  return (
    <>
      <div className={`card card-clickable p-4 ${isHot ? "hot" : ""}`} onClick={() => setTradeOpen(true)}>
        <div className="flex items-start gap-3 mb-3">
          {token.imageUrl ? (
            <img src={token.imageUrl} alt="" className="w-12 h-12 rounded-xl ring-1 ring-white/10 object-cover" />
          ) : (
            <div
              className="w-12 h-12 rounded-xl flex items-center justify-center font-extrabold text-white"
              style={{ background: `linear-gradient(135deg, ${token.tint}aa, ${token.tint}55)` }}
            >
              {token.symbol.slice(0, 2)}
            </div>
          )}
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className="font-black text-lg">${token.symbol}</span>
              {token.change24h != null && (
                <span className={`chip ${up ? "chip-emerald" : "chip-rose"}`}>
                  {up ? "+" : ""}{token.change24h.toFixed(1)}%
                </span>
              )}
            </div>
            <div className="text-text-3 text-xs truncate">{token.name}</div>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 mb-3 text-xs">
          <div>
            <div className="text-text-3 text-[10px] uppercase tracking-wider">Market Cap</div>
            <div className="mono font-bold">{token.mc ? formatUsd(token.mc, { compact: true }) : "—"}</div>
          </div>
          <div>
            <div className="text-text-3 text-[10px] uppercase tracking-wider">Liquidity</div>
            <div className="mono font-bold">{token.liq ? formatUsd(token.liq, { compact: true }) : "—"}</div>
          </div>
          <div className="col-span-2 flex items-center gap-2 pt-1 border-t border-white/5">
            <span className="text-[11px] text-text-3 mono truncate">
              {(token.mint ?? token.pair).slice(0, 6)}…{(token.mint ?? token.pair).slice(-4)}
            </span>
            <div className="ml-auto">
              <Sparkline values={mockSpark} color={up ? "#34d399" : "#fb7185"} />
            </div>
          </div>
        </div>

        <button className="w-full btn-buy inline-flex items-center justify-center gap-1.5">
          <Zap size={12} /> Trade
        </button>
      </div>
      {tradeOpen && <TradeModal token={token} onClose={() => setTradeOpen(false)} />}
    </>
  );
}

function TradeModal({ token, onClose }: { token: EnrichedPair; onClose: () => void }) {
  const me = useQuery({ queryKey: ["me"], queryFn: api.me, retry: false });
  const qc = useQueryClient();
  const [amount, setAmount] = useState("");
  const [tp, setTp] = useState<string>("1.0");
  const mintForTrade = token.mint ?? token.pair;
  const mutation = useMutation({
    mutationFn: () => api.openTrade(mintForTrade, Number(amount), { take_profit_pct: tp ? Number(tp) : undefined }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["me"] });
      qc.invalidateQueries({ queryKey: ["positions"] });
      onClose();
    },
  });

  const remaining = me.data?.credit_remaining_usd ?? 0;
  const presets = [10, 25, 50, 100, 250].filter((v) => v <= remaining);
  const usdAmt = Number(amount) || 0;
  const fee = usdAmt * 0.01;
  const deployable = usdAmt - fee;

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur flex items-center justify-center p-4" onClick={onClose}>
      <div className="card elevated max-w-md w-full p-6 hot relative" onClick={(e) => e.stopPropagation()}>
        <button onClick={onClose} className="absolute top-4 right-4 text-text-3 hover:text-white">
          <X size={18} />
        </button>
        <div className="flex items-center gap-3 mb-5">
          {token.imageUrl && <img src={token.imageUrl} className="w-12 h-12 rounded-xl ring-1 ring-cyan/30 object-cover" alt="" />}
          <div>
            <h3 className="font-black text-xl">Buy ${token.symbol}</h3>
            <div className="text-text-3 text-xs mono">{(token.mint ?? token.pair).slice(0, 12)}…</div>
          </div>
        </div>

        <div className="mb-4">
          <div className="text-[10px] text-text-3 uppercase tracking-[0.18em] mb-2 font-bold">Position size · USD</div>
          <input
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            type="number"
            placeholder="0.00"
            className="input-degen text-2xl"
          />
          <div className="flex gap-2 mt-3">
            {presets.map((p) => (
              <button key={p} onClick={() => setAmount(String(p))} className="chip chip-cyan hover:opacity-80">
                ${p}
              </button>
            ))}
          </div>
          <div className="mt-2 text-[11px] text-text-3 mono">
            Available <span className="text-cyan">{formatUsd(remaining)}</span>
            {usdAmt > 0 && (
              <span className="ml-3">
                · Fee <span className="text-amber">{formatUsd(fee)}</span> · Deployed <span className="text-emerald">{formatUsd(deployable)}</span>
              </span>
            )}
          </div>
        </div>

        <div className="mb-5">
          <div className="text-[10px] text-text-3 uppercase tracking-[0.18em] mb-2 font-bold">Take profit</div>
          <div className="flex gap-2">
            {["0.5", "1.0", "2.0", "5.0"].map((v) => (
              <button
                key={v}
                onClick={() => setTp(v)}
                className={`chip flex-1 justify-center py-2 ${tp === v ? "chip-emerald" : "chip-cyan opacity-60"}`}
              >
                +{Number(v) * 100}%
              </button>
            ))}
          </div>
          <div className="mt-2 text-[11px] text-text-3">Stop loss enforced at −70%</div>
        </div>

        <button
          disabled={!amount || Number(amount) <= 0 || mutation.isPending}
          onClick={() => mutation.mutate()}
          className="w-full btn-buy text-base py-3 inline-flex items-center justify-center gap-2"
        >
          {mutation.isPending ? "Sending…" : (<><Zap size={14} /> BUY ${token.symbol}</>)}
        </button>
        {mutation.isError && (
          <p className="text-rose text-sm mt-3 mono">
            {(mutation.error as Error).message}
            <br />
            <span className="text-text-3 text-xs">
              If token isn't approved yet, hit Admin → Trending and approve it first.
            </span>
          </p>
        )}
        <a
          href={token.url}
          target="_blank"
          rel="noopener"
          className="block text-center text-xs text-text-3 mt-3 hover:text-cyan"
        >
          View chart →
        </a>
      </div>
    </div>
  );
}
