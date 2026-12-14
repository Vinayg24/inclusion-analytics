import { NextRequest, NextResponse } from "next/server";
import { getValidAccessToken } from "@/lib/serverAuth";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function GET(request: NextRequest) {
  const token = await getValidAccessToken();
  if (!token) {
    return NextResponse.json({ detail: "Unauthorized" }, { status: 401 });
  }

  const { searchParams } = new URL(request.url);
  const datasetId = searchParams.get("dataset_id");
  const query = datasetId ? `?dataset_id=${datasetId}` : "";

  try {
    const res = await fetch(`${BACKEND_URL}/datasets/profile${query}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch (err: any) {
    return NextResponse.json(
      { detail: err?.message || "Failed to fetch dataset profile" },
      { status: 502 }
    );
  }
}

