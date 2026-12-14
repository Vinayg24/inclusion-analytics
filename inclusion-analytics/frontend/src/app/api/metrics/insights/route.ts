import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_METRICS_INSIGHTS } from "@/mocks/fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

/**
 * GET /api/metrics/insights
 */
export async function GET() {
  const cookieStore = cookies();
  const token = cookieStore.get("ia_access_token")?.value;

  if (token && !token.startsWith("demo-token")) {
    try {
      const url = BACKEND_URL.replace("localhost", "127.0.0.1");
      const res = await fetch(`${url}/metrics/insights`, {
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        cache: "no-store",
        signal: AbortSignal.timeout(3000),
      });

      if (res.ok) {
        const data = await res.json();
        if (data && Array.isArray(data.items)) {
          return NextResponse.json(data);
        }
        if (data && Array.isArray(data.insights)) {
          const items = data.insights.map((ins: any, idx: number) => ({
            id: `insight-${idx + 1}`,
            severity:
              ins.severity === "action"
                ? "action_needed"
                : ins.severity === "watch"
                  ? "watch"
                  : "on_track",
            title: ins.text,
            description: ins.text,
            department: ins.department || "All Departments",
            metric: ins.metric?.replace("-", "_") || "representation",
            metricLabel: ins.metric || "Inclusion Metric",
            drillDownHref: ins.link || "#department-table",
            computedAt: new Date().toISOString(),
          }));
          return NextResponse.json({ total: items.length, items });
        }
      }
    } catch {
      // Backend unavailable -> fallback
    }
  }

  return NextResponse.json(FIXTURE_METRICS_INSIGHTS);
}
