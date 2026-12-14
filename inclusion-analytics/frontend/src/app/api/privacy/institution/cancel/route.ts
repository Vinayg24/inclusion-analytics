import { NextResponse } from "next/server";
import { getValidAccessToken } from "@/lib/serverAuth";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function POST() {
  const token = await getValidAccessToken();

  if (!token) {
    return NextResponse.json({
      status: "restored",
      message: "Pending institutional deletion cancelled successfully (demo mode)",
    });
  }

  try {
    const res = await fetch(`${BACKEND_URL}/privacy/institution/cancel-deletion`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    });

    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json(
      { error: { code: "CANCEL_FAILED", message: "Failed to cancel institutional deletion." } },
      { status: 500 }
    );
  }
}

