import { ImageResponse } from "next/og";

export const alt = "HypeCast — Trade memecoins with your share of the fee pool";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OG() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          alignItems: "flex-start",
          justifyContent: "center",
          padding: 80,
          backgroundColor: "#050507",
          backgroundImage:
            "radial-gradient(ellipse at top left, rgba(0,224,196,0.15) 0%, transparent 50%), " +
            "radial-gradient(ellipse at bottom right, rgba(167,139,250,0.12) 0%, transparent 50%)",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 28, marginBottom: 56 }}>
          <svg width="120" height="120" viewBox="0 0 256 256">
            <rect x="48" y="48" width="32" height="160" rx="4" fill="#f4f4f5" />
            <rect x="176" y="48" width="32" height="160" rx="4" fill="#f4f4f5" />
            <rect x="88" y="108" width="32" height="10" rx="2.5" fill="#00e0c4" />
            <rect x="88" y="124" width="56" height="10" rx="2.5" fill="#00e0c4" />
            <rect x="88" y="140" width="82" height="10" rx="2.5" fill="#00e0c4" />
          </svg>
          <div
            style={{
              fontSize: 88,
              fontWeight: 900,
              letterSpacing: "-0.04em",
              color: "#f4f4f5",
              display: "flex",
            }}
          >
            <span>HYPE</span>
            <span style={{ color: "#00e0c4" }}>CAST</span>
          </div>
        </div>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            fontSize: 62,
            fontWeight: 900,
            color: "#f4f4f5",
            lineHeight: 1.05,
            letterSpacing: "-0.03em",
            maxWidth: 1000,
          }}
        >
          <span>The first memecoin platform that&nbsp;</span>
          <span style={{ color: "#34d399" }}>pays you to hold.</span>
        </div>
        <div
          style={{
            fontSize: 26,
            color: "#c5c5cd",
            marginTop: 24,
            fontWeight: 500,
            maxWidth: 900,
          }}
        >
          Hold $HYPE. Trade Solana memes with platform credit. Win? 50% of profit hits your wallet in SOL.
        </div>
        <div
          style={{
            position: "absolute",
            bottom: 50,
            right: 80,
            display: "flex",
            alignItems: "center",
            gap: 12,
            fontSize: 22,
            color: "#88888f",
            fontWeight: 700,
            letterSpacing: "0.1em",
            textTransform: "uppercase",
          }}
        >
          <div
            style={{
              width: 10,
              height: 10,
              borderRadius: 5,
              background: "#00e0c4",
              boxShadow: "0 0 16px #00e0c4",
            }}
          />
          LIVE · hypecast.fun
        </div>
      </div>
    ),
    { ...size }
  );
}
