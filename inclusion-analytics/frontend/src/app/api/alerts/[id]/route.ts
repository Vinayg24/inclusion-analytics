import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_ALERT_ITEMS } from "@/mocks/alerts-fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function GET(request: Request, { params }: { params: { id: string } }) {
  try {
    const alertId = params.id;
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;

    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/alerts/${alertId}`, {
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
        if (res.status === 404) {
          return NextResponse.json({ error: "Alert not found" }, { status: 404 });
        }
        if (res.status === 403) {
          return NextResponse.json({ error: "Forbidden" }, { status: 403 });
        }
      } catch {
        // Fallback to fixture
      }
    }

    const item = FIXTURE_ALERT_ITEMS.find((a) => a.id === alertId);
    if (!item) {
      return NextResponse.json({ error: "Alert not found" }, { status: 404 });
    }
    return NextResponse.json(item);
  } catch {
    return NextResponse.json({ error: "Internal error" }, { status: 500 });
  }
}
