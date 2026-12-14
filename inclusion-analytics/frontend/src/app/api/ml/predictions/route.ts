import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_PREDICTIONS } from "@/mocks/ml-fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function GET(request: Request) {
  try {
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;
    const { searchParams } = new URL(request.url);
    const qs = searchParams.toString();

    // Check user role from me endpoint or cookie if available
    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/ml/predictions${qs ? `?${qs}` : ""}`, {
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          cache: "no-store",
          signal: AbortSignal.timeout(4000),
        });

        if (res.status === 403) {
          return NextResponse.json(
            {
              error: {
                code: "FORBIDDEN",
                message: "Viewer role not authorized for individual predictions list.",
              },
            },
            { status: 403 }
          );
        }

        if (res.ok) {
          const data = await res.json();
          return NextResponse.json(data);
        }
      } catch {
        // Fallback to fixture
      }
    }

    // Apply basic query param filtering to fixture for testing
    let filteredItems = [...FIXTURE_PREDICTIONS.items];
    const dept = searchParams.get("department");
    const risk = searchParams.get("risk_band");
    const page = parseInt(searchParams.get("page") || "1", 10);
    const pageSize = parseInt(searchParams.get("page_size") || "10", 10);

    if (dept && dept !== "All") {
      filteredItems = filteredItems.filter((i) => i.department === dept);
    }
    if (risk && risk !== "All") {
      filteredItems = filteredItems.filter((i) => i.risk_band === risk);
    }

    const start = (page - 1) * pageSize;
    const paginated = filteredItems.slice(start, start + pageSize);

    return NextResponse.json({
      ...FIXTURE_PREDICTIONS,
      total: filteredItems.length,
      page,
      page_size: pageSize,
      items: paginated,
    });
  } catch {
    return NextResponse.json(FIXTURE_PREDICTIONS);
  }
}
