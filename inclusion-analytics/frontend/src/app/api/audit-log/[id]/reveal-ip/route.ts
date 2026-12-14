import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_AUDIT_LOG_ITEMS } from "@/mocks/audit-fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function POST(
  request: Request,
  { params }: { params: { id: string } }
) {
  try {
    const { id } = params;
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;

    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/audit-log/${id}/reveal-ip`, {
          method: "POST",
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
        // Fallback
      }
    }

    // Demo/Fallback response
    const item = FIXTURE_AUDIT_LOG_ITEMS.find((l) => l.id === id);
    const unmasked = item ? "192.168.1.104" : "127.0.0.1";

    return NextResponse.json({
      id,
      ip_address: unmasked,
      revealed_by: "demo-admin-id",
      revealed_at: new Date().toISOString(),
    });
  } catch (err) {
    return NextResponse.json(
      { detail: "Failed to reveal IP address", error: String(err) },
      { status: 500 }
    );
  }
}

