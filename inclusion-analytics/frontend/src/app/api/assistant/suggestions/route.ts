import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_ASSISTANT_SUGGESTIONS } from "@/mocks/fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

/**
 * GET /api/assistant/suggestions
 * Retrieves dynamically suggested metrics queries.
 */
export async function GET() {
  try {
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;

    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/assistant/suggestions`, {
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
        // Fallback to fixture
      }
    }

    return NextResponse.json(FIXTURE_ASSISTANT_SUGGESTIONS);
  } catch {
    return NextResponse.json(FIXTURE_ASSISTANT_SUGGESTIONS);
  }
}
