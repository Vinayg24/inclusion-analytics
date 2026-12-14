import { cookies } from "next/headers";
import { NextResponse } from "next/server";

export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function GET(request: Request) {
  try {
    const cookieStore = cookies();
    const token = cookieStore.get("ia_access_token")?.value;
    const { searchParams } = new URL(request.url);
    const qs = searchParams.toString();

    if (token && !token.startsWith("demo-token")) {
      const url = BACKEND_URL.replace("localhost", "127.0.0.1");
      const res = await fetch(`${url}/audit-log/export${qs ? `?${qs}` : ""}`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
        cache: "no-store",
      });

      if (res.ok) {
        const csvData = await res.text();
        return new NextResponse(csvData, {
          headers: {
            "Content-Type": "text/csv; charset=utf-8",
            "Content-Disposition": res.headers.get("Content-Disposition") || 'attachment; filename="audit_log.csv"',
          },
        });
      }
    }

    // Mock CSV fallback
    const fallbackCsv = [
      "# Inclusion Analytics Platform - Audit Governance Log Export",
      `# Generated: ${new Date().toISOString()}`,
      "# Notice: Audit logs are immutable and strictly tenant-isolated.",
      "# Disclaimer: A decision-support tool, not a decision. Explanations reflect statistical associations observed in historical organizational data, not personal causality. Protected demographic characteristics (gender, ethnicity) are strictly excluded from all models. This information supports human judgment and never makes automated employment decisions.",
      "Event_ID,Timestamp_UTC,Action,Outcome,Actor_Email,Resource,IP_Address_Masked,Request_ID,User_Agent",
      'e4b2d1c0-7819-4fa2-bf41-47120db82419,2026-11-16T18:30:00Z,USER_LOGIN,success,admin@demo.com,auth/login,192.168.1.***,req_8a7d2b1f,"Mozilla/5.0"',
    ].join("\n");

    return new NextResponse(fallbackCsv, {
      headers: {
        "Content-Type": "text/csv; charset=utf-8",
        "Content-Disposition": 'attachment; filename="audit_log_demo.csv"',
      },
    });
  } catch (err) {
    return NextResponse.json(
      { detail: "Failed to export audit log CSV", error: String(err) },
      { status: 500 }
    );
  }
}

