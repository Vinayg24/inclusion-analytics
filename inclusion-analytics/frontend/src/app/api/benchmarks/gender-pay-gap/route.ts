import { cookies } from "next/headers";
import { NextResponse } from "next/server";

export const dynamic = "force-dynamic";
const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function GET(request: Request) {
  try {
    const { searchParams } = new URL(request.url);
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;

    const url = BACKEND_URL.replace("localhost", "127.0.0.1");
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const backendUrl = `${url}/benchmarks/gender-pay-gap?${searchParams.toString()}`;
    const res = await fetch(backendUrl, {
      headers,
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });

    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch (err: any) {
    return NextResponse.json(
      { error: err?.message || "Internal network error" },
      { status: 502 }
    );
  }
}

