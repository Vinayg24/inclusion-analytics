import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_METRICS_SUMMARY } from "@/mocks/fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

/**
 * GET /api/metrics/summary
 * Returns institutional summary metrics and top insight.
 */
export async function GET(request: Request) {
  try {
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;

    // 1. Attempt to fetch from real backend API if token is valid and not demo token
    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/metrics/summary`, {
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          cache: "no-store",
          signal: AbortSignal.timeout(3000),
        });

        if (res.ok) {
          const data = await res.json();
          if (data && data.metrics && data.top_insight) {
            return NextResponse.json(data);
          }
        }
      } catch {
        // Backend not running or unreachable -> fallback to validated fixture
      }
    }

    // 2. Return validated fixture
    return NextResponse.json(FIXTURE_METRICS_SUMMARY);
  } catch {
    // Failsafe fallback
    return NextResponse.json(FIXTURE_METRICS_SUMMARY);
  }
}
