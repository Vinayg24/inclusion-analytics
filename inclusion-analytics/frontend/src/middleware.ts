import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

const PUBLIC_PATHS = ["/login", "/register", "/accept-invite", "/design-system"];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  const hasAccessToken = request.cookies.has("ia_access_token");
  const hasRefreshToken = request.cookies.has("ia_refresh_token");
  const isAuthenticated = hasAccessToken || hasRefreshToken;

  const isPublicPath = PUBLIC_PATHS.some(
    (path) => pathname === path || pathname.startsWith(`${path}/`)
  );

  // If user is authenticated and attempts to access /login or /register, send to /dashboard
  if (isAuthenticated && (pathname === "/login" || pathname === "/register")) {
    const nextUrl = request.nextUrl.searchParams.get("next") || "/dashboard";
    return NextResponse.redirect(new URL(nextUrl, request.url));
  }

  // If user is unauthenticated and visits protected path (not public, not static, not API)
  if (
    !isAuthenticated &&
    !isPublicPath &&
    !pathname.startsWith("/_next") &&
    !pathname.startsWith("/api") &&
    !pathname.includes(".")
  ) {
    const loginUrl = new URL("/login", request.url);
    if (pathname !== "/") {
      loginUrl.searchParams.set("next", pathname);
    }
    return NextResponse.redirect(loginUrl);
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    /*
     * Match all request paths except for:
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico (favicon file)
     */
    "/((?!_next/static|_next/image|favicon.ico).*)",
  ],
};
