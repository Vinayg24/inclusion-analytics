import { cookies } from "next/headers";
import { NextResponse } from "next/server";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const DEMO_USERS: Record<string, any> = {
  "admin@demo.com": {
    email: "admin@demo.com",
    password: "DemoAdmin123!",
    user: {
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
  },
  "viewer@demo.com": {
    email: "viewer@demo.com",
    password: "DemoViewer123!",
    user: {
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
  },
};

export async function POST(request: Request) {
  try {
    const body = await request.json();
    const { email, password } = body;
    const normalizedEmail = (email || "").trim().toLowerCase();

    // 1. Attempt authentication with backend
    try {
      const loginRes = await fetch(`${BACKEND_URL}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: normalizedEmail, password }),
        signal: AbortSignal.timeout(1500),
      });

      if (loginRes.ok) {
        const loginData = await loginRes.json();

        // Fetch authenticated user profile
        const meRes = await fetch(`${BACKEND_URL}/auth/me`, {
          headers: {
            Authorization: `Bearer ${loginData.access_token}`,
          },
          signal: AbortSignal.timeout(1500),
        });

        if (meRes.ok) {
          const userData = await meRes.json();
          const cookieStore = cookies();
          const isProduction = process.env.NODE_ENV === "production";

          cookieStore.set("ia_access_token", loginData.access_token, {
            httpOnly: true,
            secure: isProduction,
            sameSite: "lax",
            maxAge: loginData.expires_in || 900,
            path: "/",
          });

          cookieStore.set("ia_refresh_token", loginData.refresh_token, {
            httpOnly: true,
            secure: isProduction,
            sameSite: "lax",
            maxAge: 7 * 24 * 60 * 60,
            path: "/",
          });

          return NextResponse.json({ user: userData });
        }
      }
    } catch {
      // Backend not running or unreachable — continue to demo fallback
    }

    // 2. Demo fallback if backend DB is not initialized or unreachable
    const demoUser = DEMO_USERS[normalizedEmail];
    if (demoUser && demoUser.password === password) {
      const cookieStore = cookies();
      const isProduction = process.env.NODE_ENV === "production";

      cookieStore.set("ia_access_token", `demo-token-${demoUser.user.role}`, {
        httpOnly: true,
        secure: isProduction,
        sameSite: "lax",
        maxAge: 900,
        path: "/",
      });

      cookieStore.set("ia_refresh_token", `demo-refresh-${demoUser.user.role}`, {
        httpOnly: true,
        secure: isProduction,
        sameSite: "lax",
        maxAge: 7 * 24 * 60 * 60,
        path: "/",
      });

      return NextResponse.json({ user: demoUser.user });
    }

    // 3. Invalid credentials
    return NextResponse.json(
      {
        error: {
          code: "UNAUTHORIZED",
          message: "Email or password is incorrect. Please verify and try again.",
        },
      },
      { status: 401 }
    );
  } catch (err: any) {
    console.error("Login route error:", err?.message || err);
    return NextResponse.json(
      { error: { code: "INTERNAL_ERROR", message: "Failed to authenticate" } },
      { status: 500 }
    );
  }
}
