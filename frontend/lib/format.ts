export function formatUsd(v: number, opts?: { compact?: boolean; precision?: number }) {
  const compact = opts?.compact ?? Math.abs(v) >= 1_000_000;
  if (compact) {
    if (Math.abs(v) >= 1e9) return `$${(v / 1e9).toFixed(2)}B`;
    if (Math.abs(v) >= 1e6) return `$${(v / 1e6).toFixed(2)}M`;
    if (Math.abs(v) >= 1e3) return `$${(v / 1e3).toFixed(2)}K`;
  }
  const p = opts?.precision ?? (Math.abs(v) >= 1 ? 2 : 6);
  return `$${v.toFixed(p)}`;
}

export function formatPct(v: number, precision = 2) {
  return `${(v * 100).toFixed(precision)}%`;
}

export function tierColor(t: string) {
  return {
    None: "text-text-3",
    Rookie: "text-cyan",
    Trader: "text-emerald",
    Whale: "text-violet",
    Diamond: "text-amber",
  }[t] ?? "text-text-3";
}
