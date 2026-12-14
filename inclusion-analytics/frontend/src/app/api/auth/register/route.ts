import { cookies } from "next/headers";
import { NextResponse } from "next/server";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function POST(request: Request) {
  try {
    const body = await request.json();
    const { name, domain, admin_email, admin_password } = body;

    // 1. Call backend POST /tenants onboarding
    const onboardRes = await fetch(`${BACKEND_URL}/tenants`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name,
        domain,
        admin_email,
        admin_password,
      }),
    });

    const onboardData = await onboardRes.json();

    if (!onboardRes.ok) {
      const message =
        onboardData?.error?.message ||
        onboardData?.detail ||
        "Registration failed. Please review your details.";
      return NextResponse.json(
        { error: { code: "REGISTRATION_FAILED", message } },
        { status: onboardRes.status }
      );
    }

    // 2. Automatically log in the created admin user to set session cookies
    const loginRes = await fetch(`${BACKEND_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: admin_email,
        password: admin_password,
      }),
    });

    if (loginRes.ok) {
      const loginData = await loginRes.json();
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
    }

    return NextResponse.json({
      tenant: onboardData.tenant,
      user: onboardData.admin_user,
    });
  } catch (err: any) {
    return NextResponse.json(
      { error: { code: "INTERNAL_ERROR", message: "Failed to complete onboarding" } },
      { status: 500 }
    );
  }
}
