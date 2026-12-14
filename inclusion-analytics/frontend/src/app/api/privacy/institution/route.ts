import { NextRequest, NextResponse } from "next/server";
import { getValidAccessToken } from "@/lib/serverAuth";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function POST(request: NextRequest) {
  const token = await getValidAccessToken();
  const body = await request.json();

  if (!token) {
    const coolingDate = new Date(Date.now() + 7 * 86400000).toISOString();
    return NextResponse.json({
      status: "pending_deletion",
      cooling_off_until: coolingDate,
      message: "Institution deletion scheduled with a 7-day cooling-off window (demo mode)",
    });
  }

  try {
    const res = await fetch(`${BACKEND_URL}/privacy/institution/request-deletion`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(body),
    });

    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json(
      { error: { code: "DELETION_REQUEST_FAILED", message: "Failed to schedule institutional deletion." } },
      { status: 500 }
    );
  }
}

