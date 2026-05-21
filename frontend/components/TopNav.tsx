"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Activity, BookOpen, Coins, Crown, LayoutGrid, Wallet } from "lucide-react";
import { SignInButton } from "@/app/auth-button";
import { Logo } from "@/components/Logo";

// Admin link intentionally NOT in the public nav. Reach /admin directly by URL.
// The route is gated by middleware.ts (password-protected) AND by backend
// require_admin (wallet allowlist). Both must pass.
const NAV = [
  { href: "/dashboard",   label: "Dashboard",   icon: LayoutGrid },
  { href: "/trending",    label: "Trending",    icon: Activity },
  { href: "/positions",   label: "Positions",   icon: Coins },
  { href: "/leaderboard", label: "Leaderboard", icon: Crown },
  { href: "/",            label: "About",       icon: BookOpen },
];

export function TopNav() {
  const pathname = usePathname();
  return (
    <header className="topnav sticky top-0 z-50">
      <div className="container-x flex items-center justify-between h-16">
        <Link href="/dashboard" className="flex items-center gap-2.5 group">
          <Logo size={36} className="group-hover:scale-105 transition-transform" />
          <div className="leading-tight">
            <div className="font-black text-lg tracking-tight">
              <span className="text-white">HYPE</span><span className="text-cyan">CAST</span>
            </div>
            <div className="text-[10px] text-text-3 uppercase tracking-[0.3em]">Hold · Trade · Earn</div>
          </div>
        </Link>
        <nav className="hidden md:flex items-center gap-1">
          {NAV.map((n) => {
            const active = pathname === n.href || (n.href !== "/" && pathname.startsWith(n.href));
            return (
              <Link
                key={n.href}
                href={n.href}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm transition-all ${
                  active
                    ? "bg-white/5 text-white border border-white/10"
                    : "text-text-3 hover:text-white hover:bg-white/[0.03]"
                }`}
              >
                <n.icon size={14} />
                {n.label}
              </Link>
            );
          })}
        </nav>
        <SignInButton />
      </div>
    </header>
  );
}
