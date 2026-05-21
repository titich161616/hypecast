import { Crown, Flame, Gem, Sparkles, User as UserIcon } from "lucide-react";

const ICON = {
  None: UserIcon,
  Rookie: Sparkles,
  Trader: Flame,
  Whale: Gem,
  Diamond: Crown,
};

const CLS = {
  None: "tier-none",
  Rookie: "tier-rookie",
  Trader: "tier-trader",
  Whale: "tier-whale",
  Diamond: "tier-diamond",
};

export function TierBadge({ tier, size = "sm" }: { tier: string; size?: "sm" | "md" | "lg" }) {
  const Icon = (ICON as any)[tier] ?? UserIcon;
  const cls = (CLS as any)[tier] ?? "tier-none";
  const sz = { sm: 10, md: 12, lg: 14 }[size];
  return (
    <span className={`tier-badge ${cls}`}>
      <Icon size={sz} />
      <span>{tier}</span>
    </span>
  );
}
