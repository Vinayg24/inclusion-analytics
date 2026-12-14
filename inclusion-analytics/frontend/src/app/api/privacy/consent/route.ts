import { NextRequest, NextResponse } from "next/server";
import { getValidAccessToken } from "@/lib/serverAuth";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function GET() {
  const token = await getValidAccessToken();
  if (!token) {
    return NextResponse.json({
      has_consent: true,
      current_version: "1.0",
      accepted_version: "1.0",
      accepted_at: new Date().toISOString(),
      requires_prompt: false,
    });
  }

  try {
    const res = await fetch(`${BACKEND_URL}/privacy/consent`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json({
      has_consent: true,
      current_version: "1.0",
      accepted_version: "1.0",
      accepted_at: new Date().toISOString(),
      requires_prompt: false,
    });
  }
}

export async function POST(request: NextRequest) {
  const token = await getValidAccessToken();
  const body = await request.json();

  if (!token) {
    return NextResponse.json({
      status: "recorded",
      version: body.version || "1.0",
      accepted_at: new Date().toISOString(),
    });
  }

  try {
    const res = await fetch(`${BACKEND_URL}/privacy/consent`, {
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
    return NextResponse.json({
      status: "recorded",
      version: body.version || "1.0",
      accepted_at: new Date().toISOString(),
    });
  }
}

