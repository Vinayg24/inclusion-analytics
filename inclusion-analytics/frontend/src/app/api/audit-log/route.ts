import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_AUDIT_LOG_ITEMS } from "@/mocks/audit-fixtures";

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
        const res = await fetch(`${url}/audit-log${qs ? `?${qs}` : ""}`, {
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
    let filtered = [...FIXTURE_AUDIT_LOG_ITEMS];
    const actionParam = searchParams.get("action");
    const outcomeParam = searchParams.get("outcome");
    const searchParam = searchParams.get("search");
    const userParam = searchParams.get("user");

    if (actionParam && actionParam !== "all") {
      filtered = filtered.filter((i) => i.action === actionParam);
    }
    if (outcomeParam && outcomeParam !== "all") {
      filtered = filtered.filter((i) => i.outcome === outcomeParam);
    }
    if (userParam) {
      filtered = filtered.filter((i) => (i.user_email || "").toLowerCase().includes(userParam.toLowerCase()));
    }
    if (searchParam) {
      const q = searchParam.toLowerCase();
      filtered = filtered.filter(
        (i) => i.action.toLowerCase().includes(q) || (i.resource || "").toLowerCase().includes(q)
      );
    }

    const page = parseInt(searchParams.get("page") || "1", 10);
    const pageSize = parseInt(searchParams.get("page_size") || "20", 10);
    const total = filtered.length;
    const totalPages = Math.ceil(total / pageSize) || 1;
    const startIndex = (page - 1) * pageSize;
    const pagedItems = filtered.slice(startIndex, startIndex + pageSize);

    return NextResponse.json({
      items: pagedItems,
      total,
      page,
      page_size: pageSize,
      total_pages: totalPages,
    });
  } catch (err) {
    return NextResponse.json(
      { detail: "Failed to fetch audit log entries", error: String(err) },
      { status: 500 }
    );
  }
}

