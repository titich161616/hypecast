"use client";

import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Lock } from "lucide-react";

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const from = params.get("from") || "/admin";
  const [pw, setPw] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setPending(true);
    setError(null);
    try {
      const r = await fetch("/api/admin-gate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password: pw }),
      });
      if (r.ok) {
        router.replace(from);
      } else {
        setError("Wrong password.");
      }
    } catch {
      setError("Network error.");
    } finally {
      setPending(false);
    }
  }

  return (
    <form
      onSubmit={submit}
      className="w-full max-w-sm card p-8 space-y-5"
    >
      <div className="flex items-center gap-2.5 text-text-3 text-xs uppercase tracking-[0.18em] font-bold">
        <Lock size={14} />
        <span>Restricted</span>
      </div>
      <h1 className="text-2xl font-black tracking-tight">Admin access</h1>
      <p className="text-text-3 text-sm">
        Enter the admin password to continue. This page is not linked from
        anywhere — if you found it by guessing the URL, you can leave.
      </p>
      <input
        autoFocus
        type="password"
        value={pw}
        onChange={(e) => setPw(e.target.value)}
        placeholder="password"
        className="input-degen w-full"
      />
      {error && <div className="text-rose text-sm mono">{error}</div>}
      <button
        type="submit"
        disabled={pending || !pw}
        className="btn-primary w-full"
      >
        {pending ? "Checking…" : "Enter"}
      </button>
    </form>
  );
}

export default function AdminLoginPage() {
  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <Suspense fallback={<div className="text-text-3 text-sm">Loading…</div>}>
        <LoginForm />
      </Suspense>
    </div>
  );
}
