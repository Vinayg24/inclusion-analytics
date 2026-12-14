import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_ALERT_ITEMS } from "@/mocks/alerts-fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function POST(request: Request, { params }: { params: { id: string } }) {
  try {
    const alertId = params.id;
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;
    const body = await request.json().catch(() => ({}));

    // Check role in cookie or token
    const userRole = cookieStore.get("ia_user_role")?.value;
    if (userRole === "viewer") {
      return NextResponse.json(
        { error: { code: "FORBIDDEN", message: "Only administrators may acknowledge alerts." } },
        { status: 403 }
      );
    }

    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/alerts/${alertId}/acknowledge`, {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify(body),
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
        // Fallback to fixture mutation
      }
    }

    // Local mutation
    const item = FIXTURE_ALERT_ITEMS.find((a) => a.id === alertId);
    if (!item) {
      return NextResponse.json({ error: "Alert not found" }, { status: 404 });
    }
    item.status = "acknowledged";
    item.events = item.events || [];
    item.events.push({
      id: `evt-${Date.now()}`,
      alert_id: alertId,
      actor_email: "admin@demo.com",
      action: "acknowledged",
      note: body?.note || "Alert acknowledged by administrator.",
      created_at: new Date().toISOString(),
    });

    return NextResponse.json({
      status: "acknowledged",
      alert_id: alertId,
      updated_at: new Date().toISOString(),
    });
  } catch {
    return NextResponse.json({ error: "Internal error" }, { status: 500 });
  }
}
