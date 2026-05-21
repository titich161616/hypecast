import { NextResponse, type NextRequest } from "next/server";

/**
 * Admin route guard.
 *
 * Anything under /admin (except /admin/login) requires the `hc_admin` cookie.
 * Cookie value = sha256 of ADMIN_PASSWORD env. If cookie is missing or wrong,
 * we redirect to /admin/login.
 *
 * The cookie is set by the /admin/login page after a correct password POST.
 *
 * NOTE: this is a thin client-side gate. Real protection is the backend
 * `require_admin` wallet check on every /admin/* API route — even if someone
 * bypasses the cookie, the API won't return data.
 */
export async function middleware(req: NextRequest) {
  const { pathname } = req.nextUrl;

  // Only guard /admin/* (not /admin/login itself, and not subroutes like /admin/api)
  if (!pathname.startsWith("/admin")) return NextResponse.next();
  if (pathname.startsWith("/admin/login")) return NextResponse.next();

  const cookie = req.cookies.get("hc_admin")?.value;
  const expected = process.env.ADMIN_GATE_HASH;   // sha256(ADMIN_PASSWORD)

  if (!expected || !cookie || cookie !== expected) {
    const url = req.nextUrl.clone();
    url.pathname = "/admin/login";
    url.searchParams.set("from", pathname);
    return NextResponse.redirect(url);
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/admin", "/admin/:path*"],
};
