import { NextResponse, type NextRequest } from "next/server";
import { createHash } from "crypto";

/**
 * POST /api/admin-gate
 * Body: { password: string }
 *
 * If the password's sha256 matches ADMIN_GATE_HASH (env), set the `hc_admin`
 * cookie to that hash. The middleware then lets /admin/* requests through.
 */
export async function POST(req: NextRequest) {
  const { password } = await req.json().catch(() => ({}));
  if (typeof password !== "string" || password.length === 0) {
    return NextResponse.json({ ok: false }, { status: 400 });
  }

  const expected = process.env.ADMIN_GATE_HASH;
  if (!expected) {
    return NextResponse.json(
      { ok: false, error: "ADMIN_GATE_HASH not configured" },
      { status: 500 }
    );
  }

  const provided = createHash("sha256").update(password).digest("hex");
  if (provided !== expected) {
    // Slow down brute forcers a little. Real protection is the entropy of
    // ADMIN_PASSWORD itself — don't rely on this.
    await new Promise((r) => setTimeout(r, 500));
    return NextResponse.json({ ok: false }, { status: 401 });
  }

  const res = NextResponse.json({ ok: true });
  res.cookies.set("hc_admin", provided, {
    httpOnly: true,
    sameSite: "lax",
    secure: true,
    path: "/",
    maxAge: 60 * 60 * 24 * 7, // 7 days
  });
  return res;
}

/**
 * DELETE /api/admin-gate  — log out (clear the cookie)
 */
export async function DELETE() {
  const res = NextResponse.json({ ok: true });
  res.cookies.delete("hc_admin");
  return res;
}
