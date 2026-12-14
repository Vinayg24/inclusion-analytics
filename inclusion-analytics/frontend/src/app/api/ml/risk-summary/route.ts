import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_RISK_SUMMARY } from "@/mocks/ml-fixtures";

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
        const res = await fetch(`${url}/ml/risk-summary${qs ? `?${qs}` : ""}`, {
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

    return NextResponse.json(FIXTURE_RISK_SUMMARY);
  } catch {
    return NextResponse.json(FIXTURE_RISK_SUMMARY);
  }
}
