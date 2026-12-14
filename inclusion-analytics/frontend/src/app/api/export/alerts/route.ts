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
      const res = await fetch(`${url}/export/alerts.csv${qs ? `?${qs}` : ""}`, {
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
            "Content-Disposition": res.headers.get("Content-Disposition") || 'attachment; filename="alerts_export.csv"',
          },
        });
      }
    }

    // Mock CSV fallback
    const fallbackCsv = [
      "# Inclusion Analytics Platform - Institutional Alerts Export",
      `# Generated: ${new Date().toISOString()}`,
      "# Privacy Notice: Groups with fewer than 5 people are suppressed to protect individual confidentiality.",
      "# Disclaimer: A decision-support tool, not a decision. Explanations reflect statistical associations observed in historical organizational data, not personal causality. Protected demographic characteristics (gender, ethnicity) are strictly excluded from all models. This information supports human judgment and never makes automated employment decisions.",
      "Alert_ID,Severity,Status,Type,Title,Department,Dimension,Group,Value,Threshold,First_Seen_UTC,Last_Seen_UTC",
      "8b1d4f2a,action,open,promotion_gap,Promotion velocity gap exceeds 12.0pp,Engineering,gender,Female,19.05,12.00,2026-11-14T08:15:00Z,2026-11-16T18:00:00Z",
    ].join("\n");

    return new NextResponse(fallbackCsv, {
      headers: {
        "Content-Type": "text/csv; charset=utf-8",
        "Content-Disposition": 'attachment; filename="alerts_export_demo.csv"',
      },
    });
  } catch (err) {
    return NextResponse.json(
      { detail: "Failed to export alerts CSV", error: String(err) },
      { status: 500 }
    );
  }
}

