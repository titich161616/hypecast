import { type LucideIcon } from "lucide-react";

export function StatTile({
  label, value, sub, icon: Icon, tone = "default", glow = false,
}: {
  label: string;
  value: React.ReactNode;
  sub?: React.ReactNode;
  icon?: LucideIcon;
  tone?: "default" | "cyan" | "emerald" | "rose" | "amber" | "violet";
  glow?: boolean;
}) {
  const valueColor = {
    default: "text-white",
    cyan: "text-cyan",
    emerald: "text-emerald",
    rose: "text-rose",
    amber: "text-amber",
    violet: "text-violet",
  }[tone];
  const glowBorder = {
    cyan: "border-cyan/30 shadow-[0_0_30px_-10px_rgba(0,224,196,0.4)]",
    emerald: "border-emerald/30 shadow-[0_0_30px_-10px_rgba(52,211,153,0.4)]",
    rose: "border-rose/30 shadow-[0_0_30px_-10px_rgba(251,113,133,0.4)]",
    amber: "border-amber/30 shadow-[0_0_30px_-10px_rgba(251,191,36,0.4)]",
    violet: "border-violet/30 shadow-[0_0_30px_-10px_rgba(167,139,250,0.4)]",
    default: "",
  }[tone];
  return (
    <div className={`card p-4 ${glow ? glowBorder : ""}`}>
      <div className="flex items-center justify-between mb-2">
        <div className="text-text-3 text-[10px] uppercase tracking-[0.18em] font-semibold">{label}</div>
        {Icon && <Icon size={14} className="text-text-4" />}
      </div>
      <div className={`num-hero text-2xl ${valueColor}`}>{value}</div>
      {sub && <div className="text-text-3 text-xs mt-1.5 mono">{sub}</div>}
    </div>
  );
}
