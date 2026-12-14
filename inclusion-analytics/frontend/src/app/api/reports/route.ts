import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_REPORTS_LIST } from "@/mocks/fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function GET(request: Request) {
  try {
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;
    const { searchParams } = new URL(request.url);
    const qs = searchParams.toString();

    if (token && !token.startsWith("demo-token")) {
      const url = BACKEND_URL.replace("localhost", "127.0.0.1");
      const res = await fetch(`${url}/reports${qs ? `?${qs}` : ""}`, {
        headers: { Authorization: `Bearer ${token}` },
        cache: "no-store",
        signal: AbortSignal.timeout(10000),
      });

      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        return NextResponse.json(data, { status: res.status });
      }
      return NextResponse.json(data);
    }

    return NextResponse.json(FIXTURE_REPORTS_LIST);
  } catch (err) {
    console.warn("GET /api/reports proxy fallback:", err);
    return NextResponse.json(FIXTURE_REPORTS_LIST);
  }
}

export async function POST(request: Request) {
  try {
    const body = await request.json();
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;

    if (token && !token.startsWith("demo-token")) {
      const url = BACKEND_URL.replace("localhost", "127.0.0.1");
      const res = await fetch(`${url}/reports`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(body),
        cache: "no-store",
        signal: AbortSignal.timeout(15000),
      });

      const data = await res.json().catch(() => ({}));
      return NextResponse.json(data, { status: res.status });
    }

    // Demo fixture fallback
    const first = FIXTURE_REPORTS_LIST.items[0];
    return NextResponse.json(
      {
        ...first,
        id: `demo-${Date.now()}`,
        period_label: body.period_label || "Demo Snapshot",
        sections: body.sections || first.sections,
        formats: body.formats || ["pdf", "docx"],
        status: "succeeded",
        created_at: new Date().toISOString(),
        completed_at: new Date().toISOString(),
      },
      { status: 202 }
    );
  } catch (err) {
    return NextResponse.json(
      { detail: "Failed to trigger Inclusion Report generation.", error: String(err) },
      { status: 500 }
    );
  }
}
