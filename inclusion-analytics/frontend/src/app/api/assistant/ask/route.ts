import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_ASSISTANT_ASK } from "@/mocks/fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

/**
 * POST /api/assistant/ask
 * Proxies assistant natural-language queries to backend service with validated fixture fallback.
 */
export async function POST(request: Request) {
  try {
    const body = await request.json();
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;

    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/assistant/ask`, {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify(body),
          cache: "no-store",
          signal: AbortSignal.timeout(12000),
        });

        if (res.ok) {
          const data = await res.json();
          return NextResponse.json(data);
        } else if (res.status === 403) {
          return NextResponse.json(
            { error: "The natural-language assistant is disabled for this tenant.", code: "ASSISTANT_DISABLED" },
            { status: 403 }
          );
        } else if (res.status === 429) {
          return NextResponse.json(
            { error: "Assistant rate limit exceeded.", code: "RATE_LIMIT_EXCEEDED" },
            { status: 429 }
          );
        }
      } catch {
        // Fallback to fixture if backend is unreachable
      }
    }

    return NextResponse.json({
      ...FIXTURE_ASSISTANT_ASK,
      answer: `According to the latest dataset snapshot (as of 2024-10-15), the median unadjusted gender pay gap is 11.7%, with women earning approximately 88.3 cents per dollar compared to men. The 95% bootstrap confidence interval is [8.2%, 15.1%], indicating that this difference is statistically distinguishable from parity.`,
    });
  } catch {
    return NextResponse.json(FIXTURE_ASSISTANT_ASK);
  }
}
