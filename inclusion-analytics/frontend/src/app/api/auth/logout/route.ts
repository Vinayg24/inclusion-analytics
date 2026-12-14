import { cookies } from "next/headers";
import { NextResponse } from "next/server";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function POST() {
  const cookieStore = cookies();
  const accessToken = cookieStore.get("ia_access_token")?.value;
  const refreshToken = cookieStore.get("ia_refresh_token")?.value;

  if (accessToken && refreshToken) {
    try {
      await fetch(`${BACKEND_URL}/auth/logout`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${accessToken}`,
        },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
    } catch {
      // Ignore network errors on logout to guarantee client cookie deletion
    }
  }

  // Clear httpOnly cookies
  cookieStore.delete("ia_access_token");
  cookieStore.delete("ia_refresh_token");

  return NextResponse.json({ detail: "Logged out" });
}
