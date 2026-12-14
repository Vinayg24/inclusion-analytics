import { NextRequest, NextResponse } from "next/server";
import { getValidAccessToken } from "@/lib/serverAuth";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function DELETE(
  _request: NextRequest,
  { params }: { params: { id: string } }
) {
  const token = await getValidAccessToken();
  const datasetId = params.id;

  if (!token) {
    return NextResponse.json({
      status: "deleted",
      dataset_id: datasetId,
      records_removed: 1500,
      message: "Dataset and derived records successfully removed (demo mode)",
    });
  }

  try {
    const res = await fetch(`${BACKEND_URL}/privacy/datasets/${encodeURIComponent(datasetId)}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    });

    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json(
      { error: { code: "DELETE_FAILED", message: "Failed to delete dataset." } },
      { status: 500 }
    );
  }
}

