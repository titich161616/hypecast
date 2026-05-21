import { ImageResponse } from "next/og";

export const size = { width: 180, height: 180 };
export const contentType = "image/png";

export default function AppleIcon() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          background: "linear-gradient(135deg, #00e0c4 0%, #14b8a6 100%)",
          borderRadius: 40,
        }}
      >
        <svg width="120" height="120" viewBox="0 0 256 256">
          <rect x="48"  y="48" width="32" height="160" rx="4" fill="#050507" />
          <rect x="176" y="48" width="32" height="160" rx="4" fill="#050507" />
          <rect x="88" y="108" width="32" height="10" rx="2.5" fill="#050507" />
          <rect x="88" y="124" width="56" height="10" rx="2.5" fill="#050507" />
          <rect x="88" y="140" width="82" height="10" rx="2.5" fill="#050507" />
        </svg>
      </div>
    ),
    { ...size }
  );
}
