import { NextResponse } from "next/server";
import { getValidAccessToken } from "@/lib/serverAuth";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function GET() {
  const token = await getValidAccessToken();
  if (!token) {
    return NextResponse.json({
      items: [
        {
          id: "mock-consent-1",
          user_email: "admin@institution.edu",
          version: "1.0",
          text_hash: "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
          accepted_at: new Date(Date.now() - 86400000 * 30).toISOString(),
          ip_address: "127.0.0.1",
        },
      ],
    });
  }

  try {
    const res = await fetch(`${BACKEND_URL}/privacy/consents/history`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json({ items: [] });
  }
}

