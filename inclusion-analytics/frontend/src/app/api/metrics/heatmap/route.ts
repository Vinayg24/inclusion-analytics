import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_METRICS_HEATMAP } from "@/mocks/fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

/**
 * GET /api/metrics/heatmap
 */
export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const cookieStore = cookies();
  const token = cookieStore.get("ia_access_token")?.value;

  if (token && !token.startsWith("demo-token")) {
    try {
      const url = BACKEND_URL.replace("localhost", "127.0.0.1");
      const res = await fetch(`${url}/metrics/heatmap?${searchParams.toString()}`, {
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        cache: "no-store",
        signal: AbortSignal.timeout(3000),
      });

      if (res.ok) {
        const data = await res.json();
        if (data && Array.isArray(data.groups) && Array.isArray(data.rows)) {
          return NextResponse.json(data);
        }
      }
    } catch {
      // Backend unavailable -> fallback
    }
  }

  return NextResponse.json(FIXTURE_METRICS_HEATMAP);
}
