import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_RESCORE_SUCCESS } from "@/mocks/ml-fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function POST(request: Request) {
  try {
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;
    const body = await request.json().catch(() => ({}));

    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/ml/rescore`, {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify(body),
          cache: "no-store",
          signal: AbortSignal.timeout(10000),
        });

        if (res.status === 403) {
          return NextResponse.json(
            { error: { code: "FORBIDDEN", message: "Admin role required to trigger scoring." } },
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

    return NextResponse.json(FIXTURE_RESCORE_SUCCESS);
  } catch {
    return NextResponse.json(FIXTURE_RESCORE_SUCCESS);
  }
}
