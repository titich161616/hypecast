/**
 * Signal H — HypeCast logo mark.
 * Two strong vertical bars with three cyan signal beams broadcasting across the middle.
 * Optimised down to 16px favicon.
 */
type Props = {
  size?: number;
  /** Wordmark beside the mark */
  withWordmark?: boolean;
  /** Color of the H stems (default: currentColor / white) */
  stemColor?: string;
  /** Color of the signal beams (default: brand cyan) */
  beamColor?: string;
  className?: string;
};

export function Logo({
  size = 40,
  withWordmark = false,
  stemColor,
  beamColor = "#00e0c4",
  className,
}: Props) {
  const mark = (
    <svg
      viewBox="0 0 256 256"
      width={size}
      height={size}
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      role="img"
      aria-label="HypeCast"
    >
      {/* Stems */}
      <rect x="48"  y="48" width="32" height="160" rx="4" fill={stemColor ?? "currentColor"} />
      <rect x="176" y="48" width="32" height="160" rx="4" fill={stemColor ?? "currentColor"} />
      {/* Signal beams — short, medium, long */}
      <rect x="88" y="108" width="32" height="10" rx="2.5" fill={beamColor} />
      <rect x="88" y="124" width="56" height="10" rx="2.5" fill={beamColor} />
      <rect x="88" y="140" width="82" height="10" rx="2.5" fill={beamColor} />
    </svg>
  );

  if (!withWordmark) return mark;

  return (
    <span className="inline-flex items-center gap-2.5">
      {mark}
      <span className="font-black tracking-tight" style={{ fontSize: size * 0.6, letterSpacing: "-0.04em" }}>
        <span style={{ color: stemColor ?? "#f4f4f5" }}>HYPE</span>
        <span style={{ color: beamColor }}>CAST</span>
      </span>
    </span>
  );
}
