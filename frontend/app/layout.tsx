import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Providers } from "./providers";

const SITE_URL = "https://hypecast.fun";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: "HypeCast — Trade memecoins with your share of the fee pool",
    template: "%s · HypeCast",
  },
  description:
    "Hold $HYPE — get a credit line from the weekly fee pool. Trade Solana memes with platform capital. Win? 50% of profit hits your wallet in SOL.",
  applicationName: "HypeCast",
  keywords: [
    "Solana",
    "memecoin",
    "pump.fun",
    "trading",
    "fee pool",
    "HypeCast",
    "DeFi",
    "$HYPE",
  ],
  authors: [{ name: "HypeCast" }],
  creator: "HypeCast",
  openGraph: {
    type: "website",
    url: SITE_URL,
    siteName: "HypeCast",
    title: "HypeCast — Trade memecoins with your share of the fee pool",
    description:
      "Hold $HYPE → get credit → trade Solana memes → cash out 50% in SOL.",
    locale: "en_US",
  },
  twitter: {
    card: "summary_large_image",
    title: "HypeCast — The first memecoin platform that pays you to hold",
    description:
      "Hold $HYPE. Trade Solana memes with platform credit. Cash out half of every win in SOL.",
    creator: "@hypecast",
  },
  robots: {
    index: true,
    follow: true,
  },
};

// Next.js 14: themeColor + colorScheme belong in viewport, not metadata.
export const viewport: Viewport = {
  themeColor: "#050507",
  colorScheme: "dark",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
