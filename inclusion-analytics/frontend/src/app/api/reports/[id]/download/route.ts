import { cookies } from "next/headers";
import { NextResponse } from "next/server";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function GET(
  request: Request,
  { params }: { params: { id: string } }
) {
  try {
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;
    const { searchParams } = new URL(request.url);
    const qs = searchParams.toString();

    if (token && !token.startsWith("demo-token")) {
      const url = BACKEND_URL.replace("localhost", "127.0.0.1");
      const res = await fetch(`${url}/reports/${params.id}/download${qs ? `?${qs}` : ""}`, {
        headers: { Authorization: `Bearer ${token}` },
        cache: "no-store",
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({ detail: "Download denied or expired." }));
        return NextResponse.json(errData, { status: res.status });
      }

      const buf = await res.arrayBuffer();
      const fmt = searchParams.get("format") || "pdf";
      const contentType =
        res.headers.get("Content-Type") ||
        (fmt === "docx"
          ? "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          : "application/pdf");

      return new NextResponse(buf, {
        status: 200,
        headers: {
          "Content-Type": contentType,
          "Content-Disposition":
            res.headers.get("Content-Disposition") || `attachment; filename="inclusion_report.${fmt}"`,
          "X-Content-Type-Options": "nosniff",
        },
      });
    }

    return NextResponse.json(
      { detail: "Signed report download requires live backend session." },
      { status: 401 }
    );
  } catch (err) {
    return NextResponse.json({ detail: String(err) }, { status: 500 });
  }
}
