import { NextRequest, NextResponse } from "next/server";
import { getValidAccessToken } from "@/lib/serverAuth";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function GET() {
  const token = await getValidAccessToken();
  if (!token) {
    return NextResponse.json({
      suppression_threshold: 5,
      explainability_disabled: false,
      retention_months: 12,
      keep_aggregates_after_purge: false,
      is_demo_data: true,
      deletion_pending: false,
      cooling_off_until: null,
    });
  }

  try {
    const res = await fetch(`${BACKEND_URL}/privacy/settings`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json({
      suppression_threshold: 5,
      explainability_disabled: false,
      retention_months: 12,
      keep_aggregates_after_purge: false,
      is_demo_data: true,
      deletion_pending: false,
      cooling_off_until: null,
    });
  }
}

export async function PUT(request: NextRequest) {
  const token = await getValidAccessToken();
  const body = await request.json();

  if (!token) {
    return NextResponse.json({
      status: "updated",
      settings: {
        suppression_threshold: 5,
        explainability_disabled: body.explainability_disabled ?? false,
        retention_months: body.retention_months ?? 12,
        keep_aggregates_after_purge: body.keep_aggregates_after_purge ?? false,
        is_demo_data: true,
        deletion_pending: false,
        cooling_off_until: null,
      },
    });
  }

  try {
    const res = await fetch(`${BACKEND_URL}/privacy/settings`, {
      method: "PUT",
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
      { error: { code: "UPDATE_FAILED", message: "Failed to update privacy settings." } },
      { status: 500 }
    );
  }
}

