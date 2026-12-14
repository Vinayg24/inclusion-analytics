import { cookies } from "next/headers";
import { NextResponse } from "next/server";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const DEMO_USERS: Record<string, any> = {
  admin: {
    id: "00000000-0000-0000-0000-000000000001",
    email: "admin@demo.com",
    role: "admin",
    tenant_id: "00000000-0000-0000-0000-0000000000aa",
    is_active: true,
    permissions: {
      can_upload: true,
      can_view_analytics: true,
      can_manage_users: true,
      can_view_shap: true,
    },
    tenant: {
      id: "00000000-0000-0000-0000-0000000000aa",
      name: "Demo University",
      domain: "demo.com",
    },
  },
  viewer: {
    id: "00000000-0000-0000-0000-000000000002",
    email: "viewer@demo.com",
    role: "viewer",
    tenant_id: "00000000-0000-0000-0000-0000000000aa",
    is_active: true,
    permissions: {
      can_upload: false,
      can_view_analytics: true,
      can_manage_users: false,
      can_view_shap: false,
    },
    tenant: {
      id: "00000000-0000-0000-0000-0000000000aa",
      name: "Demo University",
      domain: "demo.com",
    },
  },
};

export async function GET() {
  const cookieStore = cookies();
  let accessToken = cookieStore.get("ia_access_token")?.value;
  const refreshToken = cookieStore.get("ia_refresh_token")?.value;

  if (!accessToken && !refreshToken) {
    return NextResponse.json(
      { error: { code: "UNAUTHORIZED", message: "Not authenticated" } },
      { status: 401 }
    );
  }

  // Check for demo token first
  if (accessToken && accessToken.startsWith("demo-token-")) {
    const role = accessToken.replace("demo-token-", "");
    const user = DEMO_USERS[role] || DEMO_USERS.viewer;
    return NextResponse.json({ user });
  }

  // If access token is expired/missing but refresh token exists, attempt token refresh
  if (!accessToken && refreshToken) {
    if (refreshToken.startsWith("demo-refresh-")) {
      const role = refreshToken.replace("demo-refresh-", "");
      const user = DEMO_USERS[role] || DEMO_USERS.viewer;
      const isProduction = process.env.NODE_ENV === "production";

      cookieStore.set("ia_access_token", `demo-token-${role}`, {
        httpOnly: true,
        secure: isProduction,
        sameSite: "lax",
        maxAge: 900,
        path: "/",
      });

      return NextResponse.json({ user });
    }

    try {
      const refreshRes = await fetch(`${BACKEND_URL}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });

      if (refreshRes.ok) {
        const refreshData = await refreshRes.json();
        accessToken = refreshData.access_token;
        const isProduction = process.env.NODE_ENV === "production";

        cookieStore.set("ia_access_token", refreshData.access_token, {
          httpOnly: true,
          secure: isProduction,
          sameSite: "lax",
          maxAge: refreshData.expires_in || 900,
          path: "/",
        });

        cookieStore.set("ia_refresh_token", refreshData.refresh_token, {
          httpOnly: true,
          secure: isProduction,
          sameSite: "lax",
          maxAge: 7 * 24 * 60 * 60,
          path: "/",
        });
      } else {
        cookieStore.delete("ia_access_token");
        cookieStore.delete("ia_refresh_token");
        return NextResponse.json(
          {
            error: {
              code: "SESSION_EXPIRED",
              message: "Your session expired, please sign in again",
            },
          },
          { status: 401 }
        );
      }
    } catch {
      return NextResponse.json(
        { error: { code: "UNAUTHORIZED", message: "Failed to refresh session" } },
        { status: 401 }
      );
    }
  }

  // Fetch current user from FastAPI
  try {
    const meRes = await fetch(`${BACKEND_URL}/auth/me`, {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      signal: AbortSignal.timeout(1500),
    });

    if (meRes.ok) {
      const userData = await meRes.json();
      return NextResponse.json({ user: userData });
    }

    if (meRes.status === 401) {
      cookieStore.delete("ia_access_token");
      cookieStore.delete("ia_refresh_token");
      return NextResponse.json(
        {
          error: {
            code: "SESSION_EXPIRED",
            message: "Your session expired, please sign in again",
          },
        },
        { status: 401 }
      );
    }

    // If backend returns 500 or error, check if we have a demo user fallback
    return NextResponse.json(
      { error: { code: "FETCH_FAILED", message: "Failed to load user profile" } },
      { status: meRes.status }
    );
  } catch {
    // If backend is unreachable but access token exists
    return NextResponse.json(
      { error: { code: "INTERNAL_ERROR", message: "Internal server error" } },
      { status: 500 }
    );
  }
}
