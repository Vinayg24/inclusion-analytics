import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_ALERT_ITEMS, FIXTURE_PREVIEW } from "@/mocks/alerts-fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function GET(request: Request) {
  try {
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;
    const userRole = cookieStore.get("ia_user_role")?.value;
    const { searchParams } = new URL(request.url);
    const qs = searchParams.toString();

    if (userRole === "viewer") {
      return NextResponse.json(
        { error: { code: "FORBIDDEN", message: "Only administrators may preview alert rules." } },
        { status: 403 }
      );
    }

    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/alerts/preview${qs ? `?${qs}` : ""}`, {
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          cache: "no-store",
          signal: AbortSignal.timeout(4000),
        });

        if (res.ok) {
          const data = await res.json();
          return NextResponse.json(data);
        }
        if (res.status === 403) {
          return NextResponse.json({ error: "Forbidden" }, { status: 403 });
        }
      } catch {
        // Fallback to local calculation
      }
    }

    const alertType = searchParams.get("alert_type");
    const thresholdStr = searchParams.get("threshold");
    const enabledStr = searchParams.get("enabled");

    const counts: Record<string, number> = { ...FIXTURE_PREVIEW.counts_by_type };

    if (alertType) {
      if (enabledStr === "false") {
        counts[alertType] = 0;
      } else if (thresholdStr !== null) {
        const num = parseFloat(thresholdStr);
        // Calculate dynamic count based on fixture items
        const matching = FIXTURE_ALERT_ITEMS.filter(
          (a) => a.type === alertType && a.value !== undefined && a.value >= num
        );
        counts[alertType] = matching.length;
      }
    }

    const total = Object.values(counts).reduce((a, b) => a + b, 0);

    return NextResponse.json({
      dataset_id: "ds-current",
      total_would_trigger: total,
      suppressed_count: 1,
      counts_by_type: counts,
      preview_items: FIXTURE_PREVIEW.preview_items,
    });
  } catch {
    return NextResponse.json(FIXTURE_PREVIEW);
  }
}

