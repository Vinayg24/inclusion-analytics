import { NextResponse } from "next/server";
import { getValidAccessToken } from "@/lib/serverAuth";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function POST() {
  const token = await getValidAccessToken();
  if (!token) {
    return NextResponse.json(
      { error: { code: "UNAUTHORIZED", message: "Authentication required to export data bundle." } },
      { status: 401 }
    );
  }

  try {
    const res = await fetch(`${BACKEND_URL}/privacy/export`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    });

    if (!res.ok) {
      const errorJson = await res.json().catch(() => ({}));
      return NextResponse.json(
        errorJson || { error: { code: "EXPORT_FAILED", message: "Export failed." } },
        { status: res.status }
      );
    }

    const blob = await res.arrayBuffer();
    const disposition = res.headers.get("content-disposition") || 'attachment; filename="institution_export_bundle.zip"';

    return new NextResponse(blob, {
      status: 200,
      headers: {
        "Content-Type": "application/zip",
        "Content-Disposition": disposition,
      },
    });
  } catch {
    return NextResponse.json(
      { error: { code: "SERVER_ERROR", message: "Failed to generate export bundle." } },
      { status: 500 }
    );
  }
}

