/** Decorative token tile used in the landing hero collage. */
export function TokenLogo({ symbol, emoji, color }: { symbol: string; emoji: string; color: string }) {
  return (
    <div
      className="relative w-16 h-16 rounded-2xl flex items-center justify-center shadow-lg border border-white/10"
      style={{
        background: `linear-gradient(135deg, ${color}55, ${color}22)`,
        boxShadow: `0 0 30px -8px ${color}88, inset 0 1px 0 ${color}40`,
      }}
    >
      <span className="text-3xl">{emoji}</span>
      <div className="absolute -bottom-2 left-1/2 -translate-x-1/2 px-2 py-0.5 rounded-md bg-black/80 border border-white/10 text-[10px] mono font-bold tracking-wider">
        {symbol}
      </div>
    </div>
  );
}
