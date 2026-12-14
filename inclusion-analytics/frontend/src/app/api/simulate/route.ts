import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_SIMULATION_RESPONSE } from "@/mocks/fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

/**
 * POST /api/simulate
 * Proxies scenario simulation requests to backend service with fixture fallback.
 */
export async function POST(request: Request) {
  try {
    const body = await request.json();
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;

    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/simulate`, {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify(body),
          cache: "no-store",
          signal: AbortSignal.timeout(15000),
        });

        if (res.ok) {
          const data = await res.json();
          return NextResponse.json(data);
        } else if (res.status === 400) {
          const errData = await res.json().catch(() => ({}));
          const isGated = JSON.stringify(errData).toLowerCase().includes("capability") || JSON.stringify(errData).toLowerCase().includes("longitudinal");
          return NextResponse.json(
            {
              error: errData.detail || "Simulation capability gated for this dataset.",
              code: isGated ? "SIMULATION_CAPABILITY_GATED" : "INVALID_PARAMETERS",
            },
            { status: 400 }
          );
        } else if (res.status === 404) {
          return NextResponse.json(
            { error: "Dataset not found or no completed records available.", code: "DATASET_NOT_FOUND" },
            { status: 404 }
          );
        }
      } catch (err) {
        console.warn("Backend /simulate unavailable, falling back to deterministic fixture:", err);
      }
    }

    // Fixture fallback for demo mode or offline test harness
    return NextResponse.json(FIXTURE_SIMULATION_RESPONSE);
  } catch (error) {
    console.error("Simulation proxy handler error:", error);
    return NextResponse.json(
      { error: "Internal server error processing simulation request.", code: "INTERNAL_ERROR" },
      { status: 500 }
    );
  }
}
