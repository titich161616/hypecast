/**
 * Tiny REST client for the HypeCast backend.
 *
 * In production, calls go through Next.js's /api proxy (see next.config.mjs)
 * so the browser always sees HTTPS even when the backend is HTTP.
 * In dev, you can override by setting NEXT_PUBLIC_API_BASE.
 */
const BASE = process.env.NEXT_PUBLIC_API_BASE ?? "/api";

function authHeaders(): HeadersInit {
  if (typeof window === "undefined") return {};
  const token = window.localStorage.getItem("hypecast.jwt");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...(init.headers ?? {}),
    },
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status}: ${body}`);
  }
  return (await res.json()) as T;
}

// ── Types ───────────────────────────────────────────────
export interface AccountSummary {
  wallet: string;
  tier: string;
  supply_pct: number;
  balance: number;
  eligible: boolean;
  ineligibility_reason: string | null;
  credit_total_usd: number;
  credit_used_usd: number;
  credit_remaining_usd: number;
  realized_pnl_week: number;
  in_cooldown: boolean;
  cooldown_reason: string | null;
  live_tier: string | null;
  live_supply_pct: number | null;
  live_balance: number | null;
  week_start_tier: string | null;
  sold_mid_week: boolean;
  week_start: string;
}

export interface TrendingToken {
  mint: string;
  symbol: string | null;
  name: string | null;
  image_url: string | null;
  market_cap_usd: number | null;
  liquidity_usd: number | null;
  kol_buy_count: number;
  score: number | null;
  status: string;
  approved_at: string | null;
}

export interface Position {
  id: string;
  mint: string;
  status: string;
  entry_price_usd: number;
  entry_amount_usd: number;
  entry_token_amount: number;
  platform_fee_usd: number;
  exit_price_usd: number | null;
  exit_amount_usd: number | null;
  realized_pnl_usd: number | null;
  stop_loss_pct: number;
  take_profit_pct: number | null;
  opened_at: string;
  closed_at: string | null;
  expires_at: string;
  open_tx: string | null;
  close_tx: string | null;
  payout_forfeited: boolean | null;
  forfeit_reason: string | null;
}

export interface LeaderEntry {
  rank: number;
  wallet_short: string;
  tier: string;
  realized_pnl_usd: number;
  credit_total_usd: number;
  return_pct: number;
}

export interface PoolStats {
  week_start: string;
  starting_balance: number;
  fees_collected: number;
  platform_trade_fees: number;
  treasury_topup: number;
  trading_pnl: number;
  payouts_total: number;
  current_balance: number;
  active_users: number;
}

export interface UserSummary {
  wallet: string;
  tier: string;
  supply_pct: number;
  credit_total: number;
  credit_used: number;
  realized_pnl: number;
  in_cooldown: boolean;
}

// ── Calls ───────────────────────────────────────────────
export const api = {
  challenge: (wallet: string) =>
    request<{ nonce: string; message: string }>("/auth/challenge", {
      method: "POST",
      body: JSON.stringify({ wallet }),
    }),
  verify: (wallet: string, signature: string, message: string) =>
    request<{ token: string; expires_at: string }>("/auth/verify", {
      method: "POST",
      body: JSON.stringify({ wallet, signature, message }),
    }),
  me: () => request<AccountSummary>("/account/me"),
  trending: () => request<TrendingToken[]>("/trending"),
  trendingShowcase: (limit = 12) => request<TrendingToken[]>(`/trending/showcase?limit=${limit}`),
  openTrade: (mint: string, amount_usd: number, opts?: { take_profit_pct?: number; stop_loss_pct?: number }) =>
    request<Position>("/trade/open", {
      method: "POST",
      body: JSON.stringify({ mint, amount_usd, ...opts }),
    }),
  closeTrade: (position_id: string) =>
    request<Position>("/trade/close", {
      method: "POST",
      body: JSON.stringify({ position_id }),
    }),
  positions: () => request<Position[]>("/trade/positions"),
  leaderboard: () => request<LeaderEntry[]>("/leaderboard"),

  // ── admin ──
  adminTrendingPending: () => request<TrendingToken[]>("/trending/pending"),
  adminApprove: (mint: string) => request<{ ok: boolean }>(`/trending/${mint}/approve`, { method: "POST" }),
  adminReject:  (mint: string) => request<{ ok: boolean }>(`/trending/${mint}/reject`,  { method: "POST" }),
  adminRemove:  (mint: string) => request<{ ok: boolean }>(`/trending/${mint}/remove`,  { method: "POST" }),
  adminPool:    () => request<PoolStats>("/admin/pool"),
  adminPoolTopup: (amount_usd: number, note?: string) =>
    request<{ ok: boolean; new_balance_usd: number }>("/admin/pool/topup", {
      method: "POST", body: JSON.stringify({ amount_usd, note }),
    }),
  adminSnapshotNow: () =>
    request<{ ok: boolean; users_snapshotted: number }>("/admin/snapshot/run", { method: "POST" }),
  adminUsers: () => request<UserSummary[]>("/admin/users"),
};
