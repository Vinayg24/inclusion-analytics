import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_ALERT_ITEMS } from "@/mocks/alerts-fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function GET(request: Request) {
  try {
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;
    const { searchParams } = new URL(request.url);
    const qs = searchParams.toString();

    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/alerts${qs ? `?${qs}` : ""}`, {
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
      } catch {
        // Fallback to local filtering
      }
    }

    // Local filtering fallback for demo/tests
    let filtered = [...FIXTURE_ALERT_ITEMS];
    const statusParam = searchParams.get("status");
    const severityParam = searchParams.get("severity");
    const typeParam = searchParams.get("type");
    const deptParam = searchParams.get("department");

    if (statusParam && statusParam !== "all") {
      filtered = filtered.filter((a) => a.status === statusParam);
    }
    if (severityParam && severityParam !== "all") {
      filtered = filtered.filter((a) => a.severity === severityParam);
    }
    if (typeParam && typeParam !== "all") {
      filtered = filtered.filter((a) => a.type === typeParam);
    }
    if (deptParam && deptParam !== "all") {
      filtered = filtered.filter(
        (a) => a.scope.department?.toLowerCase() === deptParam.toLowerCase()
      );
    }

    // Sort by severity (action > watch > info) then recency
    const severityRank: Record<string, number> = { action: 3, watch: 2, info: 1 };
    filtered.sort((a, b) => {
      const diff = (severityRank[b.severity] || 0) - (severityRank[a.severity] || 0);
      if (diff !== 0) return diff;
      return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
    });

    const page = parseInt(searchParams.get("page") || "1", 10);
    const pageSize = parseInt(searchParams.get("page_size") || "20", 10);
    const total = filtered.length;
    const totalPages = Math.ceil(total / pageSize) || 1;
    const items = filtered.slice((page - 1) * pageSize, page * pageSize);

    return NextResponse.json({
      total,
      page,
      page_size: pageSize,
      total_pages: totalPages,
      items,
      suppressed_groups_note:
        "Some groups are hidden to protect privacy (< 5 individuals per cell).",
    });
  } catch {
    return NextResponse.json({
      total: FIXTURE_ALERT_ITEMS.length,
      page: 1,
      page_size: 20,
      total_pages: 1,
      items: FIXTURE_ALERT_ITEMS,
      suppressed_groups_note:
        "Some groups are hidden to protect privacy (< 5 individuals per cell).",
    });
  }
}
