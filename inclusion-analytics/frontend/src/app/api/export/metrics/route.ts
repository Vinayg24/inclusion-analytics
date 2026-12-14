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
      const res = await fetch(`${url}/export/metrics.csv${qs ? `?${qs}` : ""}`, {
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
            "Content-Disposition": res.headers.get("Content-Disposition") || 'attachment; filename="metrics_export.csv"',
          },
        });
      }
    }

    // Mock CSV fallback
    const fallbackCsv = [
      "# Inclusion Analytics Platform - Institutional Metrics Export",
      `# Generated: ${new Date().toISOString()}`,
      "# Privacy Notice: Groups with fewer than 5 people are suppressed to protect individual confidentiality.",
      "# Disclaimer: A decision-support tool, not a decision. Explanations reflect statistical associations observed in historical organizational data, not personal causality. Protected demographic characteristics (gender, ethnicity) are strictly excluded from all models. This information supports human judgment and never makes automated employment decisions.",
      "Metric,Department,Dimension,Group,Headcount,Value,Suppressed",
      "representation,Engineering,gender,Female,110,0.3440,false",
      "representation,Engineering,gender,Male,210,0.6560,false",
      "representation,Engineering,gender,Non-Binary,[SUPPRESSED],[SUPPRESSED],true",
    ].join("\n");

    return new NextResponse(fallbackCsv, {
      headers: {
        "Content-Type": "text/csv; charset=utf-8",
        "Content-Disposition": 'attachment; filename="metrics_export_demo.csv"',
      },
    });
  } catch (err) {
    return NextResponse.json(
      { detail: "Failed to export metrics CSV", error: String(err) },
      { status: 500 }
    );
  }
}

