import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_THRESHOLDS, FIXTURE_THRESHOLDS_RESPONSE } from "@/mocks/alerts-fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function GET() {
  try {
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;
    const userRole = cookieStore.get("ia_user_role")?.value;

    if (userRole === "viewer") {
      return NextResponse.json(
        { error: { code: "FORBIDDEN", message: "Only administrators may view alert thresholds." } },
        { status: 403 }
      );
    }

    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/alerts/thresholds`, {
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
        // Fallback to fixture
      }
    }

    return NextResponse.json(FIXTURE_THRESHOLDS_RESPONSE);
  } catch {
    return NextResponse.json(FIXTURE_THRESHOLDS_RESPONSE);
  }
}

export async function PUT(request: Request) {
  try {
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;
    const userRole = cookieStore.get("ia_user_role")?.value;

    if (userRole === "viewer") {
      return NextResponse.json(
        {
          error: { code: "FORBIDDEN", message: "Only administrators may update alert thresholds." },
        },
        { status: 403 }
      );
    }

    const body = await request.json();

    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/alerts/thresholds`, {
          method: "PUT",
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
    if (Array.isArray(body?.thresholds)) {
      for (const update of body.thresholds) {
        const existing = FIXTURE_THRESHOLDS.find((t) => t.alert_type === update.alert_type);
        if (existing) {
          if (update.threshold !== undefined) existing.threshold = update.threshold;
          if (update.severity !== undefined) existing.severity = update.severity;
          if (update.enabled !== undefined) existing.enabled = update.enabled;
          existing.updated_at = new Date().toISOString();
        }
      }
    }

    return NextResponse.json({
      tenant_id: "t1",
      thresholds: FIXTURE_THRESHOLDS,
    });
  } catch {
    return NextResponse.json({ error: "Internal error" }, { status: 500 });
  }
}
