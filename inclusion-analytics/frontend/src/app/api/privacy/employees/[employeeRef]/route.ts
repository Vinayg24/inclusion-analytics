import { NextRequest, NextResponse } from "next/server";
import { getValidAccessToken } from "@/lib/serverAuth";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function DELETE(
  _request: NextRequest,
  { params }: { params: { employeeRef: string } }
) {
  const token = await getValidAccessToken();
  const employeeRef = params.employeeRef;

  if (!token) {
    return NextResponse.json({
      status: "erased",
      employee_ref: employeeRef,
      message: "Employee record, predictions, and explanations permanently erased (demo mode)",
    });
  }

  try {
    const res = await fetch(`${BACKEND_URL}/privacy/employees/${encodeURIComponent(employeeRef)}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    });

    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json(
      { error: { code: "ERASURE_FAILED", message: "Failed to erase employee record." } },
      { status: 500 }
    );
  }
}

