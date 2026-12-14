import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_PAY_GAP_DECOMPOSITION } from "@/mocks/fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

/**
 * GET /api/metrics/pay-gap/decomposition
 * Proxies Oaxaca-Blinder pay gap decomposition requests to the backend API.
 */
export async function GET(request: Request) {
  try {
    const { searchParams } = new URL(request.url);
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;

    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/metrics/pay-gap/decomposition?${searchParams.toString()}`, {
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          cache: "no-store",
          signal: AbortSignal.timeout(4000),
        });

        if (res.ok) {
          const data = await res.json();
          if (data && data.status) {
            return NextResponse.json(data);
          }
        }
      } catch {
        // Fallback to fixture if backend is offline/unreachable
      }
    }

    // Default validated fixture
    return NextResponse.json(FIXTURE_PAY_GAP_DECOMPOSITION);
  } catch {
    return NextResponse.json(FIXTURE_PAY_GAP_DECOMPOSITION);
  }
}

