import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_EXPLANATION_EMP00142, FIXTURE_EXPLANATION_EMP00215 } from "@/mocks/ml-fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function GET(request: Request, { params }: { params: { employeeRef: string } }) {
  try {
    const { employeeRef } = params;
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;

    if (token && !token.startsWith("demo-token")) {
      try {
        const url = BACKEND_URL.replace("localhost", "127.0.0.1");
        const res = await fetch(`${url}/ml/explain/${encodeURIComponent(employeeRef)}`, {
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          cache: "no-store",
          signal: AbortSignal.timeout(4000),
        });

        if (res.status === 403) {
          return NextResponse.json(
            {
              error: {
                code: "FORBIDDEN",
                message: "Viewer role not authorized for individual explanations.",
              },
            },
            { status: 403 }
          );
        }
        if (res.status === 404) {
          return NextResponse.json(
            { error: { code: "NOT_FOUND", message: "Employee record not found." } },
            { status: 404 }
          );
        }

        if (res.ok) {
          const data = await res.json();
          return NextResponse.json(data);
        }
      } catch {
        // Fallback to fixture
      }
    }

    if (employeeRef === "EMP00142") {
      return NextResponse.json(FIXTURE_EXPLANATION_EMP00142);
    }
    if (employeeRef === "EMP00215") {
      return NextResponse.json(FIXTURE_EXPLANATION_EMP00215);
    }

    // Unknown or other-tenant ref -> 404 Not Found
    return NextResponse.json(
      { error: { code: "NOT_FOUND", message: "Employee record not found." } },
      { status: 404 }
    );
  } catch {
    return NextResponse.json(
      { error: { code: "INTERNAL_ERROR", message: "An unexpected error occurred." } },
      { status: 500 }
    );
  }
}
