"use client";
import { AlertTriangle, ShieldOff } from "lucide-react";
import type { AccountSummary } from "@/lib/api";

/**
 * Big in-your-face warning when the user has sold $HYPE this week.
 *
 * Three scenarios:
 *   1. sold_mid_week + cooldown   → red banner, full block on new trades
 *   2. cooldown (loss limit)      → amber banner, paused until Monday
 *   3. fine                       → nothing
 */
export function HoldViolationBanner({ me }: { me: AccountSummary | undefined }) {
  if (!me) return null;
  if (me.sold_mid_week) {
    return (
      <div className="card rose p-5 mb-6 flex items-start gap-4">
        <div className="w-10 h-10 rounded-full bg-rose/20 flex items-center justify-center shrink-0">
          <ShieldOff size={20} className="text-rose" />
        </div>
        <div className="flex-1">
          <div className="font-black text-rose text-lg mb-1">Credit revoked — you sold $HYPE</div>
          <div className="text-text-2 text-sm leading-relaxed">
            Your live $HYPE balance is below your week-start tier (
            <span className="mono text-rose">{me.week_start_tier ?? "—"}</span>
            {" → "}
            <span className="mono text-amber">{me.live_tier ?? "—"}</span>
            ). No new trades, and <b className="text-white">any profits from already-open positions
            will go 100% to the pool</b> when you close them.
          </div>
          <div className="text-text-3 text-xs mono mt-2">
            Buy back to your week-start tier OR wait until Monday 00:00 UTC for a fresh cycle.
          </div>
        </div>
      </div>
    );
  }
  if (me.in_cooldown) {
    return (
      <div className="card p-4 mb-6 border-amber/30 flex items-start gap-3">
        <AlertTriangle size={18} className="text-amber shrink-0 mt-0.5" />
        <div className="flex-1">
          <div className="font-bold text-amber text-sm">{me.cooldown_reason ?? "In cooldown"}</div>
          <div className="text-text-3 text-xs mt-1">Existing positions can still be closed. Resets Monday 00:00 UTC.</div>
        </div>
      </div>
    );
  }
  return null;
}
