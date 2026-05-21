/**
 * Curated featured tokens for the landing page.
 * Edit this list to control exactly which tokens appear in the hero collage
 * and "What you can trade" grid.
 *
 * Each entry is a DexScreener PAIR address on Solana — used to fetch live
 * data (real symbol, name, image, MC, liquidity) from DexScreener's public API.
 */

export type FeaturedPair = {
  pair: string;          // DexScreener pair address (lowercase)
  tint: string;          // accent color for the tile glow
  hint?: string;         // optional symbol hint for fallback if API fails
};

export const FEATURED_PAIRS: FeaturedPair[] = [
  { pair: "4w2cysotx6czaugmmwg13hdpy4qemg2czekyeqyk9ama", tint: "#fb7185", hint: "TROLL"   },
  { pair: "gc1utsxrrlauwby3uwsemjuxhjmjhhv1sxj9a1jhvyxp", tint: "#34d399", hint: "BULLISH" },
  { pair: "hngjllzkwx2mnwhwdkfycmowz8fth2bxxdpj1vbvkjnb", tint: "#a78bfa", hint: "BULL"    },
  { pair: "bwfzkx1pmpvwxammwtrizvowzzzgifeyuyw6ee51shly", tint: "#fbbf24", hint: "UNC"     },
  { pair: "3kfcgj5r3zshw8htdbzjsrrksrymkvsmfhc4vo4iddxd", tint: "#00e0c4", hint: "TTT"     },
  { pair: "hvimk99ygssdnwz9esqumdthrfz4dade7j6phmfms6at", tint: "#f97316", hint: "MAGA"    },
  { pair: "afayrfh7huynkv5mbvbnrhwx29m9jzul3ysgtqz69auv", tint: "#d97706", hint: "LMAO"    },
  { pair: "5tyfvifwqrkv9bjsthgitbdqeyc1bgugrudnsaduxqjp", tint: "#fcd34d", hint: "BURNIE"  },
  { pair: "5wnu5qhdprgrl37ffcd6tmmqzugqgxwafgz477rshthy", tint: "#22d3ee", hint: "NEET"    },
];

export type EnrichedPair = {
  pair: string;
  mint?: string;
  symbol: string;
  name: string;
  imageUrl?: string;
  mc?: number | null;
  liq?: number | null;
  priceUsd?: number | null;
  change24h?: number | null;
  url: string;
  tint: string;
};

function formatCompact(n: number | null | undefined): string {
  if (n == null) return "—";
  if (Math.abs(n) >= 1e9) return `$${(n / 1e9).toFixed(2)}B`;
  if (Math.abs(n) >= 1e6) return `$${(n / 1e6).toFixed(1)}M`;
  if (Math.abs(n) >= 1e3) return `$${(n / 1e3).toFixed(0)}K`;
  return `$${n.toFixed(0)}`;
}

export function mcLabel(n: number | null | undefined): string {
  return formatCompact(n);
}

/**
 * Fetch all featured pairs from DexScreener in a single request.
 * Returns enriched data merged with our local tint colors.
 */
export async function fetchFeaturedPairs(): Promise<EnrichedPair[]> {
  const addrs = FEATURED_PAIRS.map((p) => p.pair).join(",");
  const r = await fetch(`https://api.dexscreener.com/latest/dex/pairs/solana/${addrs}`, {
    headers: { Accept: "application/json" },
    cache: "no-store",
  });
  if (!r.ok) throw new Error(`DexScreener ${r.status}`);
  const data = await r.json();
  const pairs: any[] = data.pairs ?? data.pair ? (data.pairs ?? [data.pair]) : [];

  const out: EnrichedPair[] = [];
  for (const local of FEATURED_PAIRS) {
    const p = pairs.find(
      (x: any) => String(x?.pairAddress ?? "").toLowerCase() === local.pair.toLowerCase()
    );
    if (p) {
      out.push({
        pair: local.pair,
        mint: p.baseToken?.address,
        symbol: p.baseToken?.symbol ?? local.hint ?? "?",
        name: p.baseToken?.name ?? "",
        imageUrl: p.info?.imageUrl ?? p.baseToken?.logoURI,
        mc: p.fdv ?? p.marketCap ?? null,
        liq: p.liquidity?.usd ?? null,
        priceUsd: p.priceUsd != null ? Number(p.priceUsd) : null,
        change24h: p.priceChange?.h24 != null ? Number(p.priceChange.h24) : null,
        url: p.url ?? `https://dexscreener.com/solana/${local.pair}`,
        tint: local.tint,
      });
    } else {
      // Fallback — DexScreener may not have indexed yet or pair was migrated
      out.push({
        pair: local.pair,
        symbol: local.hint ?? "?",
        name: local.hint ?? "Unknown",
        url: `https://dexscreener.com/solana/${local.pair}`,
        tint: local.tint,
      });
    }
  }
  return out;
}
