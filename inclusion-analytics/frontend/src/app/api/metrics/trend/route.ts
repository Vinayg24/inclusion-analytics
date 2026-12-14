import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_METRICS_TRENDS } from "@/mocks/fixtures";
import { MetricType } from "@/types/metrics";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

/**
 * GET /api/metrics/trend?metric=representation
 */
export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const metric = (searchParams.get("metric") || "representation") as MetricType;
  const cookieStore = cookies();
  const token = cookieStore.get("ia_access_token")?.value;

  if (token && !token.startsWith("demo-token")) {
    try {
      const url = BACKEND_URL.replace("localhost", "127.0.0.1");
      const res = await fetch(`${url}/metrics/trend?${searchParams.toString()}`, {
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        cache: "no-store",
        signal: AbortSignal.timeout(3000),
      });

      if (res.ok) {
        const data = await res.json();
        if (data && Array.isArray(data.series) && Array.isArray(data.data)) {
          return NextResponse.json(data);
        }
      }
    } catch {
      // Backend unavailable -> fallback
    }
  }

  const fixture = FIXTURE_METRICS_TRENDS[metric] || FIXTURE_METRICS_TRENDS.representation;
  return NextResponse.json(fixture);
}
