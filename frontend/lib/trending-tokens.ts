/**
 * Real trending Solana memecoins used on the landing page as showcase.
 *
 * Logos sourced from DexScreener's public token CDN — works for every
 * Solana token they've indexed. Falls back gracefully if a token's image
 * isn't cached on their side.
 */

export type ShowcaseToken = {
  symbol: string;
  name: string;
  mint: string;
  /** Approximate MC label — purely decorative for the landing page */
  mcLabel: string;
  /** Live link to DexScreener page */
  url: string;
  /** Background color for the tile gradient */
  tint: string;
  /** Mock KOL count to display as a hot indicator */
  kols: number;
};

const dexImage = (mint: string) =>
  `https://dd.dexscreener.com/ds-data/tokens/solana/${mint}.png?size=lg`;

export const SHOWCASE_TOKENS: ShowcaseToken[] = [
  {
    symbol: "BONK",
    name: "Bonk",
    mint: "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263",
    mcLabel: "$2.1B",
    url: "https://dexscreener.com/solana/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263",
    tint: "#f97316",
    kols: 47,
  },
  {
    symbol: "WIF",
    name: "dogwifhat",
    mint: "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm",
    mcLabel: "$1.2B",
    url: "https://dexscreener.com/solana/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm",
    tint: "#a78bfa",
    kols: 38,
  },
  {
    symbol: "POPCAT",
    name: "Popcat",
    mint: "7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr",
    mcLabel: "$650M",
    url: "https://dexscreener.com/solana/7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr",
    tint: "#fbbf24",
    kols: 31,
  },
  {
    symbol: "PNUT",
    name: "Peanut the Squirrel",
    mint: "2qEHjDLDLbuBgRYvsxhc5D6uDWAivNFZGan56P1tpump",
    mcLabel: "$280M",
    url: "https://dexscreener.com/solana/2qEHjDLDLbuBgRYvsxhc5D6uDWAivNFZGan56P1tpump",
    tint: "#fb7185",
    kols: 22,
  },
  {
    symbol: "MOODENG",
    name: "Moo Deng",
    mint: "ED5nyyWEzpPPiWimP8vYm7sD7TD3LAt3Q3gRTWHzPJBY",
    mcLabel: "$190M",
    url: "https://dexscreener.com/solana/ED5nyyWEzpPPiWimP8vYm7sD7TD3LAt3Q3gRTWHzPJBY",
    tint: "#fcd34d",
    kols: 18,
  },
  {
    symbol: "GIGA",
    name: "Gigachad",
    mint: "63LfDmNb3MQ8mw9MtZ2To9bEA2M71kZUUGq5tiJxcqj9",
    mcLabel: "$210M",
    url: "https://dexscreener.com/solana/63LfDmNb3MQ8mw9MtZ2To9bEA2M71kZUUGq5tiJxcqj9",
    tint: "#34d399",
    kols: 26,
  },
  {
    symbol: "MEW",
    name: "Cat in a Dogs World",
    mint: "MEW1gQWJ3nEXg2qgERiKu7FAFj79PHvQVREQUzScPP5",
    mcLabel: "$180M",
    url: "https://dexscreener.com/solana/MEW1gQWJ3nEXg2qgERiKu7FAFj79PHvQVREQUzScPP5",
    tint: "#00e0c4",
    kols: 14,
  },
  {
    symbol: "CHILLGUY",
    name: "Just a chill guy",
    mint: "Df6yfrKC8kZE3KNkrHERKzAetSxbrWeniQfyJY4Jpump",
    mcLabel: "$165M",
    url: "https://dexscreener.com/solana/Df6yfrKC8kZE3KNkrHERKzAetSxbrWeniQfyJY4Jpump",
    tint: "#d97706",
    kols: 19,
  },
];

export function tokenImage(mint: string): string {
  return dexImage(mint);
}
