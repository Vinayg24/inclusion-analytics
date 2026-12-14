import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { FIXTURE_REPORTS_LIST } from "@/mocks/fixtures";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function GET(
  _request: Request,
  { params }: { params: { id: string } }
) {
  try {
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;

    if (token && !token.startsWith("demo-token")) {
      const url = BACKEND_URL.replace("localhost", "127.0.0.1");
      const res = await fetch(`${url}/reports/${params.id}`, {
        headers: { Authorization: `Bearer ${token}` },
        cache: "no-store",
      });
      const data = await res.json().catch(() => ({}));
      return NextResponse.json(data, { status: res.status });
    }

    return NextResponse.json(FIXTURE_REPORTS_LIST.items[0]);
  } catch (err) {
    return NextResponse.json({ detail: String(err) }, { status: 500 });
  }
}
