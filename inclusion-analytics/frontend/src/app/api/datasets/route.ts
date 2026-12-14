import { NextRequest, NextResponse } from "next/server";
import { getValidAccessToken } from "@/lib/serverAuth";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const DEMO_DATASETS = [
  {
    id: "ds-1",
    tenant_id: "demo-univ-tenant",
    filename: "fy2024_university_baseline.csv",
    uploaded_by: "admin@demo.com",
    uploaded_at: "2026-11-12T18:30:00Z",
    status: "completed",
    row_count: 1500,
    error_report: null,
  },
  {
    id: "ds-2",
    tenant_id: "demo-univ-tenant",
    filename: "pilot_sample_records.xlsx",
    uploaded_by: "admin@demo.com",
    uploaded_at: "2026-11-10T14:15:00Z",
    status: "completed",
    row_count: 250,
    error_report: null,
  },
  {
    id: "ds-3",
    tenant_id: "demo-univ-tenant",
    filename: "faculty_records_incomplete.csv",
    uploaded_by: "admin@demo.com",
    uploaded_at: "2026-11-09T09:45:00Z",
    status: "failed",
    row_count: 0,
    error_report: {
      message: "42 problems found in 3 columns. Nothing was imported.",
      error_count: 42,
      errors: [
        {
          row: 18,
          column: "tenure",
          message: "'Tenure' must be a number, found 'five'",
        },
        {
          row: 24,
          column: "gender",
          message:
            "'Gender' value 'Unknown' is not recognized. Must be Female, Male, Non-binary, or Other.",
        },
        {
          row: 45,
          column: "department",
          message: "Department cannot be empty or null.",
        },
        {
          row: 67,
          column: "employee_id",
          message: "Duplicate employee_id 'EMP-0045' detected.",
        },
        {
          row: 89,
          column: "salary",
          message: "Salary must be a positive number greater than 0, found '-12000'.",
        },
      ],
    },
  },
];

export async function GET(request: NextRequest) {
  const token = await getValidAccessToken();
  const searchParams = request.nextUrl.searchParams;
  const page = parseInt(searchParams.get("page") || "1", 10);
  const pageSize = parseInt(searchParams.get("page_size") || "10", 10);

  if (!token) {
    return NextResponse.json({
      items: DEMO_DATASETS,
      total: DEMO_DATASETS.length,
      page,
      page_size: pageSize,
      pages: 1,
    });
  }

  try {
    const res = await fetch(`${BACKEND_URL}/datasets?page=${page}&page_size=${pageSize}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) {
      return NextResponse.json({
        items: DEMO_DATASETS,
        total: DEMO_DATASETS.length,
        page,
        page_size: pageSize,
        pages: 1,
      });
    }
    const data = await res.json();
    return NextResponse.json(data);
  } catch {
    return NextResponse.json({
      items: DEMO_DATASETS,
      total: DEMO_DATASETS.length,
      page,
      page_size: pageSize,
      pages: 1,
    });
  }
}
