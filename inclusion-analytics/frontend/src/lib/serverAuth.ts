import { cookies } from "next/headers";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function getValidAccessToken(): Promise<string | null> {
  const cookieStore = cookies();
  let accessToken = cookieStore.get("ia_access_token")?.value;
  const refreshToken = cookieStore.get("ia_refresh_token")?.value;

  if (accessToken) return accessToken;
  if (!refreshToken) return null;

  try {
    const refreshRes = await fetch(`${BACKEND_URL}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });

    if (refreshRes.ok) {
      const data = await refreshRes.json();
      const isProduction = process.env.NODE_ENV === "production";
      cookieStore.set("ia_access_token", data.access_token, {
        httpOnly: true,
        secure: isProduction,
        sameSite: "lax",
        maxAge: data.expires_in || 900,
        path: "/",
      });
      return data.access_token;
    }
  } catch {
    return null;
  }

  return null;
}
