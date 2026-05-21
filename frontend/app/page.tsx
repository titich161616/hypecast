"use client";

import Link from "next/link";
import { motion, useScroll, useTransform } from "framer-motion";
import {
  ArrowRight, Award, ChevronDown, Crown, Flame, Gem, Lock, Rocket, Shield,
  Sparkles, TrendingUp, Wallet, Zap,
} from "lucide-react";
import { useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AnimatedCounter } from "@/components/AnimatedCounter";
import { Logo } from "@/components/Logo";
import { fetchFeaturedPairs, mcLabel, type EnrichedPair } from "@/lib/featured-pairs";

type ShowcaseRow = {
  pair: string;
  symbol: string;
  name: string;
  mcLabel: string;
  changeLabel: string;
  changeUp: boolean | null;
  url: string;
  tint: string;
  imgUrl: string | undefined;
};

function toShowcase(p: EnrichedPair): ShowcaseRow {
  return {
    pair: p.pair,
    symbol: p.symbol.toUpperCase(),
    name: p.name,
    mcLabel: mcLabel(p.mc),
    changeLabel:
      p.change24h != null ? `${p.change24h > 0 ? "+" : ""}${p.change24h.toFixed(1)}%` : "",
    changeUp: p.change24h != null ? p.change24h >= 0 : null,
    url: p.url,
    tint: p.tint,
    imgUrl: p.imageUrl,
  };
}

const TIERS = [
  {
    name: "Rookie",
    icon: Sparkles,
    minPct: "0.05%",
    mult: "1×",
    color: "#00e0c4",
    glow: "rgba(0,224,196,0.4)",
    features: ["Market orders", "Auto −70% SL", "Full trading access"],
  },
  {
    name: "Trader",
    icon: Flame,
    minPct: "0.25%",
    mult: "1×",
    color: "#34d399",
    glow: "rgba(52,211,153,0.4)",
    features: ["Limit orders", "Custom TP/SL", "Priority routing"],
  },
  {
    name: "Whale",
    icon: Gem,
    minPct: "1.00%",
    mult: "2×",
    color: "#a78bfa",
    glow: "rgba(167,139,250,0.5)",
    features: ["2× credit multiplier", "Trailing stops", "Sniper bot access"],
  },
  {
    name: "Diamond",
    icon: Crown,
    minPct: "2.50%",
    mult: "3×",
    color: "#fbbf24",
    glow: "rgba(251,191,36,0.55)",
    features: ["3× credit multiplier", "Governance vote", "Narrative tracker live"],
  },
];

const STEPS = [
  { n: "01", t: "Buy $HYPE on pump.fun", d: "Acquire 0.05%+ of supply on the bonding curve to unlock your tier.", icon: Wallet },
  { n: "02", t: "Get a credit line",     d: "Your tier × supply % × weekly pool = real-money USD credit you can deploy.", icon: TrendingUp },
  { n: "03", t: "Trade trending memes",  d: "Buy any token from our curated Trending page. Real swaps, real liquidity.", icon: Zap },
  { n: "04", t: "Cash out 50% of wins",  d: "Profits split 50/50: half to you in SOL, half stays in the pool for next round.", icon: Award },
];

const FAQ = [
  {
    q: "How does this not lose money for the platform?",
    a: "Three reasons: (1) every trade pays 1% to the pool at entry, so the pool grows from activity regardless of token volume. (2) Losses are 100% absorbed by the pool, not the user, so adverse selection is bounded. (3) Position sizes are capped at 5% of token liquidity AND a hard $2,500 max, so no single trade can drain the pool.",
  },
  {
    q: "Why hold $HYPE instead of just trading memecoins directly?",
    a: "Because the token gives you a credit line bigger than what you put in. Hold 1% of supply (~$1,000 at $100k MC) and you can deploy capital from the entire weekly fee pool proportional to that 1%. Your win shows up as real SOL in your wallet.",
  },
  {
    q: "What stops sybils from gaming this?",
    a: "Minimum tier is 0.05% of supply — meaningful capital required. Holding lock requires 3 consecutive daily snapshots above the threshold. Sell the token mid-week and you lose credit access until next week.",
  },
  {
    q: "Where do the trading fees come from?",
    a: "Five sources: pump.fun creator fees on $HYPE volume, 1% platform fee on every user trade, 50% of platform-side trade winnings stays in pool, PumpPortal affiliate kickbacks, plus a 10% supply treasury reserve vested over 24 months for slow weeks.",
  },
  {
    q: "Is this safe? How are losses contained?",
    a: "Live on mainnet with real swaps and real SOL payouts. Guardrails: every position capped at $500 (early launch — will raise as the pool grows), 5% of any token's liquidity hard ceiling, automatic −70% stop-loss, holder-concentration anti-rug filter on every approved token (top10 < 70%, dev < 20%, ≥100 holders). Pool absorbs 100% of losses so your downside is your credit usage, not your wallet. No external audit yet — the codebase is open to review on request.",
  },
];

export default function LandingPage() {
  const heroRef = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({ target: heroRef, offset: ["start start", "end start"] });
  const yBg = useTransform(scrollYProgress, [0, 1], [0, -150]);

  // Curated featured tokens — fetched live from DexScreener every 60s
  const featured = useQuery({
    queryKey: ["featured-pairs"],
    queryFn: fetchFeaturedPairs,
    refetchInterval: 60_000,
    retry: 2,
  });

  const tokens: ShowcaseRow[] = (featured.data ?? []).map(toShowcase);
  const isLive = !featured.isPending && tokens.length > 0;

  return (
    <div className="min-h-screen text-white overflow-x-hidden">
      {/* Nav */}
      <nav className="fixed top-0 left-0 right-0 z-50 topnav">
        <div className="container-x flex items-center justify-between h-16">
          <Link href="/" className="flex items-center gap-2.5">
            <Logo size={36} />
            <span className="font-black text-lg tracking-tight">
              <span className="text-white">HYPE</span>
              <span className="text-cyan">CAST</span>
            </span>
          </Link>
          <div className="hidden md:flex items-center gap-8 text-sm">
            <a href="#how" className="text-text-2 hover:text-white">How it works</a>
            <a href="#tiers" className="text-text-2 hover:text-white">Tiers</a>
            <a href="#tokens" className="text-text-2 hover:text-white">Tokens</a>
            <a href="#calc" className="text-text-2 hover:text-white">Calculator</a>
            <a href="#faq" className="text-text-2 hover:text-white">FAQ</a>
          </div>
          <Link href="/dashboard" className="btn-primary inline-flex items-center gap-1.5">
            Launch app <ArrowRight size={14} />
          </Link>
        </div>
      </nav>

      {/* Hero */}
      <section ref={heroRef} className="relative pt-32 pb-24 overflow-hidden">
        <motion.div style={{ y: yBg }} className="absolute inset-0 pointer-events-none">
          <div className="absolute top-20 left-1/4 w-[500px] h-[500px] bg-cyan/10 rounded-full blur-3xl" />
          <div className="absolute top-40 right-1/4 w-[400px] h-[400px] bg-violet/10 rounded-full blur-3xl" />
          <div className="absolute top-80 left-1/2 -translate-x-1/2 w-[600px] h-[300px] bg-amber/5 rounded-full blur-3xl" />
        </motion.div>

        <div className="container-x relative">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="text-center max-w-4xl mx-auto"
          >
            <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-white/5 border border-white/10 mb-6">
              <span className="live-dot" />
              <span className="text-xs uppercase tracking-[0.2em] text-text-2 font-bold">Live · powered by pump.fun</span>
            </div>
            <h1 className="text-5xl md:text-7xl font-black tracking-tight leading-[0.95] mb-6">
              The first memecoin platform that <span className="grad-text">pays you to hold</span>.
            </h1>
            <p className="text-lg md:text-xl text-text-2 max-w-2xl mx-auto mb-10">
              Hold $HYPE — get a credit line from the weekly fee pool. Trade Solana memes with platform capital.
              Win? <span className="text-emerald font-bold">50% of profit hits your wallet in SOL</span>.
            </p>
            <div className="flex flex-wrap items-center justify-center gap-3 mb-16">
              <Link href="/dashboard" className="btn-primary text-base px-6 py-3 inline-flex items-center gap-2">
                <Rocket size={16} /> Launch app
              </Link>
              <a href="#how" className="btn-ghost px-6 py-3 inline-flex items-center gap-2">
                See how it works <ChevronDown size={14} />
              </a>
            </div>
          </motion.div>

          {/* Floating featured token collage — live from DexScreener */}
          <div className="relative h-72 max-w-5xl mx-auto">
            {tokens.slice(0, 8).map((t, i) => {
              const positions = [
                { l: "5%",  t: "5%",  r: -8 },
                { l: "22%", t: "55%", r: 5 },
                { l: "38%", t: "10%", r: -3 },
                { l: "55%", t: "60%", r: 4 },
                { l: "72%", t: "5%",  r: -5 },
                { l: "88%", t: "50%", r: 6 },
                { l: "10%", t: "78%", r: 7 },
                { l: "78%", t: "78%", r: -4 },
              ];
              const p = positions[i] || positions[0];
              return (
                <motion.a
                  key={t.pair}
                  href={t.url}
                  target="_blank"
                  rel="noopener"
                  initial={{ opacity: 0, y: 30, rotate: p.r }}
                  animate={{ opacity: 1, y: 0, rotate: p.r }}
                  transition={{ delay: 0.4 + i * 0.08, duration: 0.6, ease: "easeOut" }}
                  className="absolute group"
                  style={{ left: p.l, top: p.t }}
                  title={`${t.name} — ${t.mcLabel}${t.changeLabel ? ` · ${t.changeLabel} 24h` : ""}`}
                >
                  <motion.div animate={{ y: [0, -10, 0] }} transition={{ duration: 3 + i * 0.3, repeat: Infinity, ease: "easeInOut" }}>
                    <div
                      className="relative w-16 h-16 rounded-2xl flex items-center justify-center overflow-hidden border border-white/10 transition-transform group-hover:scale-110"
                      style={{
                        boxShadow: `0 0 30px -8px ${t.tint}88, inset 0 1px 0 ${t.tint}40`,
                      }}
                    >
                      {t.imgUrl ? (
                        <img
                          src={t.imgUrl}
                          alt={t.name}
                          className="w-full h-full object-cover"
                          onError={(e) => {
                            const tgt = e.currentTarget as HTMLImageElement;
                            tgt.style.display = "none";
                            (tgt.parentElement as HTMLElement).style.background =
                              `linear-gradient(135deg, ${t.tint}88, ${t.tint}33)`;
                            (tgt.parentElement as HTMLElement).innerHTML += `<span style="color:#fff;font-weight:900;font-size:14px">${t.symbol.slice(0,4)}</span>`;
                          }}
                        />
                      ) : (
                        <div
                          className="w-full h-full flex items-center justify-center text-white font-black text-sm"
                          style={{ background: `linear-gradient(135deg, ${t.tint}88, ${t.tint}33)` }}
                        >
                          {t.symbol.slice(0, 4)}
                        </div>
                      )}
                    </div>
                    <div className="absolute -bottom-2 left-1/2 -translate-x-1/2 px-2 py-0.5 rounded-md bg-black/85 border border-white/10 text-[10px] mono font-bold tracking-wider whitespace-nowrap">
                      ${t.symbol}
                    </div>
                  </motion.div>
                </motion.a>
              );
            })}
          </div>
        </div>
      </section>

      {/* Stats strip */}
      <section className="container-x py-12">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: "Pool capital", value: 25000, prefix: "$", suffix: "+" },
            { label: "Weekly payouts", value: 12500, prefix: "$" },
            { label: "Active holders", value: 437 },
            { label: "Best return", value: 318, suffix: "%" },
          ].map((s) => (
            <motion.div
              key={s.label}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5 }}
              className="card p-5 text-center"
            >
              <div className="num-hero text-3xl md:text-4xl grad-text">
                <AnimatedCounter to={s.value} prefix={s.prefix} suffix={s.suffix} />
              </div>
              <div className="text-text-3 text-xs uppercase tracking-[0.2em] font-bold mt-2">{s.label}</div>
            </motion.div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section id="how" className="container-x py-20">
        <SectionHeader eyebrow="The system" title={<>Four steps. <span className="grad-text">Real money out.</span></>} sub="No abstractions, no DeFi acronyms. You hold a token, you get capital, you trade, you cash out." />
        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-4 mt-12">
          {STEPS.map((s, i) => (
            <motion.div
              key={s.n}
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: "-50px" }}
              transition={{ duration: 0.5, delay: i * 0.1 }}
              className="card p-6 relative overflow-hidden"
            >
              <div className="absolute -top-4 -right-4 w-24 h-24 bg-cyan/5 rounded-full blur-2xl" />
              <div className="num-hero text-cyan text-2xl mb-3">{s.n}</div>
              <s.icon size={24} className="text-cyan mb-4" />
              <div className="font-black text-lg mb-2">{s.t}</div>
              <div className="text-text-3 text-sm leading-relaxed">{s.d}</div>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Tiers */}
      <section id="tiers" className="container-x py-20">
        <SectionHeader eyebrow="Tier system" title={<>Bigger bag, <span className="grad-text">bigger credit</span>.</>} sub="Hold more $HYPE → climb tiers → unlock bigger position sizes, more features, and a higher multiplier on your credit line." />
        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-4 mt-12">
          {TIERS.map((t, i) => (
            <motion.div
              key={t.name}
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, delay: i * 0.1 }}
              whileHover={{ y: -6 }}
              className="card p-6 relative overflow-hidden"
              style={{ boxShadow: `0 0 40px -16px ${t.glow}, inset 0 1px 0 ${t.color}30`, borderColor: `${t.color}40` }}
            >
              <div className="absolute -top-10 -right-10 w-32 h-32 rounded-full blur-3xl" style={{ background: t.glow }} />
              <t.icon size={28} style={{ color: t.color }} className="mb-4" />
              <div className="font-black text-2xl tracking-tight mb-1" style={{ color: t.color }}>{t.name}</div>
              <div className="text-text-3 text-xs uppercase tracking-wider font-bold mb-3">≥ {t.minPct} of supply</div>
              <div className="num-hero text-4xl mb-4" style={{ color: t.color }}>{t.mult}</div>
              <ul className="space-y-1.5">
                {t.features.map((f) => (
                  <li key={f} className="text-sm text-text-2 flex items-start gap-2">
                    <Sparkles size={12} style={{ color: t.color }} className="mt-1 shrink-0" /> {f}
                  </li>
                ))}
              </ul>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Featured Solana memecoins — live aggregated prices */}
      <section id="tokens" className="container-x py-20">
        <SectionHeader
          eyebrow="Featured tokens"
          title={<>Real prices. <span className="grad-text">Live on-chain</span>.</>}
          sub="Curated picks refreshing every minute. On the platform's Trending page, our rug filter — minimum liquidity, holder concentration, age, KOL convergence — decides what's tradeable."
        />
        <div className="flex items-center gap-2 mt-6">
          {isLive ? (
            <>
              <span className="live-dot" />
              <span className="text-xs uppercase tracking-[0.2em] text-cyan font-bold">LIVE · refreshes every 60s</span>
            </>
          ) : (
            <span className="text-xs text-text-3">Loading live prices…</span>
          )}
        </div>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-3 gap-4 mt-6">
          {tokens.map((tok, i) => (
            <motion.a
              key={tok.pair}
              href={tok.url}
              target="_blank"
              rel="noopener"
              initial={{ opacity: 0, scale: 0.9 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              transition={{ duration: 0.4, delay: i * 0.04 }}
              className="card p-4 card-clickable"
            >
              <div className="flex items-start gap-3 mb-3">
                <div
                  className="w-14 h-14 rounded-xl overflow-hidden border border-white/10 shrink-0"
                  style={{ boxShadow: `0 0 20px -6px ${tok.tint}88` }}
                >
                  {tok.imgUrl ? (
                    <img
                      src={tok.imgUrl}
                      alt={tok.name}
                      className="w-full h-full object-cover"
                      onError={(e) => {
                        const tgt = e.currentTarget as HTMLImageElement;
                        tgt.style.display = "none";
                        (tgt.parentElement as HTMLElement).style.background =
                          `linear-gradient(135deg, ${tok.tint}88, ${tok.tint}33)`;
                      }}
                    />
                  ) : (
                    <div
                      className="w-full h-full flex items-center justify-center text-white font-black text-base"
                      style={{ background: `linear-gradient(135deg, ${tok.tint}88, ${tok.tint}33)` }}
                    >
                      {tok.symbol.slice(0, 4)}
                    </div>
                  )}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="font-black tracking-wide truncate text-lg">${tok.symbol}</div>
                  <div className="text-text-3 text-xs truncate">{tok.name || "—"}</div>
                </div>
              </div>
              <div className="flex items-center justify-between mt-3 pt-3 border-t border-white/5">
                <div>
                  <div className="text-[10px] text-text-3 uppercase tracking-wider">MC</div>
                  <div className="mono font-bold text-sm">{tok.mcLabel}</div>
                </div>
                {tok.changeUp != null && (
                  <div className="text-right">
                    <div className="text-[10px] text-text-3 uppercase tracking-wider">24h</div>
                    <div className={`mono font-bold text-sm ${tok.changeUp ? "text-emerald" : "text-rose"}`}>
                      {tok.changeLabel}
                    </div>
                  </div>
                )}
              </div>
            </motion.a>
          ))}
          {!isLive &&
            [...Array(6)].map((_, i) => (
              <div key={i} className="card p-4 animate-pulse">
                <div className="flex items-start gap-3 mb-3">
                  <div className="w-14 h-14 rounded-xl bg-white/5" />
                  <div className="flex-1 space-y-2">
                    <div className="h-4 bg-white/5 rounded w-3/4" />
                    <div className="h-3 bg-white/5 rounded w-1/2" />
                  </div>
                </div>
              </div>
            ))}
        </div>
      </section>

      {/* Profit calculator */}
      <ProfitCalculator />

      {/* Safety */}
      <section className="container-x py-20">
        <SectionHeader eyebrow="Built safe" title={<>Hard caps. <span className="grad-text">Real auditability.</span></>} sub="The protocol is engineered so even a pathological attacker can't drain the pool. Every layer has a defensive ceiling." />
        <div className="grid md:grid-cols-3 gap-4 mt-12">
          {[
            { i: Shield, t: "5% liquidity cap", d: "No single trade exceeds 5% of token liquidity, so wash-pump attacks can't manufacture an exit for you to step into." },
            { i: Lock,   t: "−70% hard SL",     d: "Platform-enforced stop-loss on every position. No way to bypass. Catastrophic single-pick losses are bounded." },
            { i: Award,  t: "On-chain payouts", d: "Every payout is a real Solana transaction with a public signature. Pull up Solscan, verify the transfer. Full audit log." },
          ].map((s, i) => (
            <motion.div
              key={s.t}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, delay: i * 0.1 }}
              className="card p-6"
            >
              <s.i size={28} className="text-cyan mb-4" />
              <div className="font-black text-lg mb-2">{s.t}</div>
              <div className="text-text-3 text-sm leading-relaxed">{s.d}</div>
            </motion.div>
          ))}
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="container-x py-20 max-w-3xl">
        <SectionHeader eyebrow="FAQ" title={<>Questions, <span className="grad-text">straight answers</span>.</>} sub="" />
        <div className="space-y-3 mt-10">
          {FAQ.map((f, i) => <FaqItem key={i} q={f.q} a={f.a} />)}
        </div>
      </section>

      {/* CTA */}
      <section className="container-x py-24">
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="card hot p-12 text-center relative overflow-hidden"
        >
          <div className="absolute inset-0 bg-gradient-to-br from-cyan/10 via-transparent to-violet/10 pointer-events-none" />
          <div className="absolute -top-40 left-1/2 -translate-x-1/2 w-[600px] h-[400px] bg-cyan/20 rounded-full blur-3xl pointer-events-none" />
          <div className="relative">
            <h2 className="text-4xl md:text-6xl font-black tracking-tight leading-none mb-4">
              Stop watching <span className="grad-text">other people</span> get rich.
            </h2>
            <p className="text-text-2 text-lg mb-8 max-w-xl mx-auto">
              Hold $HYPE. Trade memes with the platform's bag. Cash out half of every win to your wallet.
            </p>
            <Link href="/dashboard" className="btn-primary text-base px-7 py-4 inline-flex items-center gap-2">
              <Rocket size={16} /> Launch app
            </Link>
          </div>
        </motion.div>
      </section>

      {/* Footer */}
      <footer className="container-x py-12 border-t border-white/5">
        <div className="flex flex-col md:flex-row items-center justify-between gap-4 text-sm text-text-3">
          <div className="flex items-center gap-2.5">
            <Logo size={28} />
            <span className="font-bold tracking-tight">
              <span className="text-white">HYPE</span><span className="text-cyan">CAST</span>
            </span>
            <span>© 2026</span>
          </div>
          <div className="flex items-center gap-5">
            <Link href="/dashboard" className="hover:text-white">App</Link>
            <a href="#how" className="hover:text-white">How it works</a>
            <a href="#tiers" className="hover:text-white">Tiers</a>
            <a href="#faq" className="hover:text-white">FAQ</a>
          </div>
        </div>
        <div className="text-text-4 text-xs mt-6 text-center max-w-2xl mx-auto">
          Not financial advice. Memecoin trading carries extreme risk; you can lose everything you deploy. HypeCast is a skill-and-tier-based trading platform — yields are not guaranteed.
        </div>
      </footer>
    </div>
  );
}

function SectionHeader({ eyebrow, title, sub }: { eyebrow: string; title: React.ReactNode; sub: string }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true }}
      transition={{ duration: 0.5 }}
      className="max-w-2xl"
    >
      <div className="text-cyan text-xs uppercase tracking-[0.3em] font-bold mb-3">{eyebrow}</div>
      <h2 className="text-3xl md:text-5xl font-black tracking-tight leading-tight mb-3">{title}</h2>
      {sub && <p className="text-text-2 text-base">{sub}</p>}
    </motion.div>
  );
}

function FaqItem({ q, a }: { q: string; a: string }) {
  const [open, setOpen] = useState(false);
  return (
    <motion.div
      initial={{ opacity: 0 }}
      whileInView={{ opacity: 1 }}
      viewport={{ once: true }}
      className="card overflow-hidden"
    >
      <button onClick={() => setOpen(!open)} className="w-full p-5 flex items-center justify-between text-left">
        <span className="font-bold pr-4">{q}</span>
        <ChevronDown size={18} className={`transition-transform ${open ? "rotate-180" : ""} text-text-3 shrink-0`} />
      </button>
      <motion.div
        animate={{ height: open ? "auto" : 0 }}
        className="overflow-hidden"
        transition={{ duration: 0.25 }}
      >
        <div className="px-5 pb-5 text-text-2 text-sm leading-relaxed">{a}</div>
      </motion.div>
    </motion.div>
  );
}

function ProfitCalculator() {
  const [holding, setHolding] = useState(1.0);   // % of supply
  const [pool, setPool] = useState(10000);       // pool size USD
  const [returnPct, setReturnPct] = useState(50); // % return on trade

  const tier =
    holding < 0.05  ? { name: "None",    mult: 0, color: "#52525b" } :
    holding < 0.25  ? { name: "Rookie",  mult: 1, color: "#00e0c4" } :
    holding < 1.00  ? { name: "Trader",  mult: 1, color: "#34d399" } :
    holding < 2.50  ? { name: "Whale",   mult: 2, color: "#a78bfa" } :
                      { name: "Diamond", mult: 3, color: "#fbbf24" };
  const credit = (holding / 100) * tier.mult * pool;
  const profit = credit * (returnPct / 100);
  const yourCut = profit * 0.5;

  return (
    <section id="calc" className="container-x py-20">
      <SectionHeader eyebrow="Profit calculator" title={<>What you'd <span className="grad-text">actually earn</span>.</>} sub="Move the sliders. See your tier, credit line, and split of one good trade." />
      <div className="card p-8 mt-12 relative overflow-hidden">
        <div className="absolute -top-20 right-0 w-64 h-64 bg-cyan/10 rounded-full blur-3xl pointer-events-none" />

        <div className="grid lg:grid-cols-3 gap-8">
          {/* Inputs */}
          <div className="space-y-6 lg:col-span-2">
            <Slider label="Your % of supply" value={holding} setValue={setHolding} min={0} max={5} step={0.05} format={(v) => `${v.toFixed(2)}%`} color="#00e0c4" />
            <Slider label="Weekly pool size (USD)" value={pool} setValue={setPool} min={1000} max={100000} step={500} format={(v) => `$${v.toLocaleString()}`} color="#a78bfa" />
            <Slider label="This trade returns" value={returnPct} setValue={setReturnPct} min={-90} max={500} step={5} format={(v) => `${v > 0 ? "+" : ""}${v}%`} color={returnPct >= 0 ? "#34d399" : "#fb7185"} />
          </div>

          {/* Output */}
          <div className="card p-6 relative" style={{ borderColor: tier.color + "40", boxShadow: `0 0 30px -12px ${tier.color}80` }}>
            <div className="text-text-3 text-[10px] uppercase tracking-[0.18em] font-bold mb-3">Your tier</div>
            <div className="num-hero text-3xl mb-5" style={{ color: tier.color }}>{tier.name}</div>

            <div className="space-y-3">
              <Row label="Credit line" value={`$${credit.toFixed(2)}`} color="text-cyan" />
              <Row label="Trade outcome" value={`${profit >= 0 ? "+" : ""}$${profit.toFixed(2)}`} color={profit >= 0 ? "text-emerald" : "text-rose"} />
              <div className="pt-3 border-t border-white/10">
                <div className="text-text-3 text-[10px] uppercase tracking-[0.18em] font-bold mb-1">You take home (50%)</div>
                <div className="num-hero text-4xl" style={{ color: yourCut >= 0 ? "#34d399" : "#fb7185" }}>
                  {yourCut >= 0 ? "+" : ""}${yourCut.toFixed(2)}
                </div>
                <div className="text-xs text-text-3 mt-2">paid in SOL to your wallet on trade close</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

interface SliderProps {
  label: string;
  value: number;
  setValue: (v: number) => void;
  min: number;
  max: number;
  step: number;
  format: (v: number) => string;
  color: string;
}

function Slider({ label, value, setValue, min, max, step, format, color }: SliderProps) {
  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <div className="text-text-3 text-[10px] uppercase tracking-[0.18em] font-bold">{label}</div>
        <div className="num-hero text-xl" style={{ color }}>{format(value)}</div>
      </div>
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => setValue(Number(e.target.value))}
        className="w-full" style={{ accentColor: color }} />
    </div>
  );
}

function Row({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div className="flex items-center justify-between">
      <div className="text-text-3 text-sm">{label}</div>
      <div className={`num-hero text-lg ${color}`}>{value}</div>
    </div>
  );
}
