import { NextRequest, NextResponse } from "next/server";
import { getValidAccessToken } from "@/lib/serverAuth";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function GET() {
  const token = await getValidAccessToken();
  if (!token) {
    // Return mock demo tenant if unauthenticated or offline demo
    return NextResponse.json({
      id: "demo-univ-tenant",
      name: "Demo University",
      domain: "demo.com",
      created_at: new Date().toISOString(),
    });
  }

  try {
    const res = await fetch(`${BACKEND_URL}/tenants/me`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) {
      return NextResponse.json(
        { error: { code: "FETCH_FAILED", message: "Failed to retrieve tenant details" } },
        { status: res.status }
      );
    }
    const data = await res.json();
    return NextResponse.json(data);
  } catch {
    // Graceful offline demo fallback
    return NextResponse.json({
      id: "demo-univ-tenant",
      name: "Demo University",
      domain: "demo.com",
      created_at: new Date().toISOString(),
    });
  }
}

export async function PUT(request: NextRequest) {
  const token = await getValidAccessToken();
  const body = await request.json();

  if (!token) {
    // Offline / demo mock success
    return NextResponse.json({
      id: "demo-univ-tenant",
      name: body.name || "Demo University",
      domain: body.domain || "demo.com",
      created_at: new Date().toISOString(),
    });
  }

  try {
    const res = await fetch(`${BACKEND_URL}/tenants/me`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(body),
    });

    const data = await res.json();
    if (!res.ok) {
      return NextResponse.json(
        { error: { code: "UPDATE_FAILED", message: data.detail || "Failed to update tenant" } },
        { status: res.status }
      );
    }
    return NextResponse.json(data);
  } catch {
    return NextResponse.json({
      id: "demo-univ-tenant",
      name: body.name || "Demo University",
      domain: body.domain || "demo.com",
      created_at: new Date().toISOString(),
    });
  }
}
