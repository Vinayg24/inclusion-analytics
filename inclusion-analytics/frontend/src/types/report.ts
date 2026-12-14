/**
 * TypeScript interfaces for on-demand and scheduled Inclusion Reports.
 * Aligned with docs/api-contract.md Section 12 and docs/reports.md.
 */

export type ReportStatus = "queued" | "running" | "succeeded" | "failed";
export type ReportFormat = "pdf" | "docx";
export type ReportTriggerType = "on_demand" | "scheduled_monthly";

export interface ReportSectionOption {
  id: string;
  label: string;
  description: string;
}

export const REPORT_SECTION_OPTIONS: ReportSectionOption[] = [
  {
    id: "executive_summary",
    label: "Executive Summary",
    description: "Plain-language synthesis of aggregate workforce findings and data provenance.",
  },
  {
    id: "kpis",
    label: "Four Core Equity KPIs",
    description: "Representation, promotion, pay gap, and attrition with 95% confidence statements.",
  },
  {
    id: "charts",
    label: "Accessible Visual Charts",
    description: "Color-blind-safe Okabe-Ito charts with patterns, direct labels, and alt text.",
  },
  {
    id: "decomposition",
    label: "Pay-Gap Decomposition",
    description: "Oaxaca-Blinder explained vs. unexplained breakdown (when salary & covariates allow).",
  },
  {
    id: "benchmarks",
    label: "UK Reference Benchmarks",
    description: "Institutional percentile standing against UK statutory Gender Pay Gap distributions.",
  },
  {
    id: "alerts",
    label: "Alert Summary",
    description: "Aggregate open and resolved alerts excluding suppressed subgroups.",
  },
  {
    id: "data_protection",
    label: "Data Protection",
    description: "Count of withheld k < 5 cells without disclosing suppressed identities.",
  },
  {
    id: "methodology",
    label: "Methodology Appendix",
    description: "Metric definitions, bootstrap CIs, FDR adjustments, and fairness boundaries.",
  },
  {
    id: "limitations",
    label: "Limitations & Disclaimer",
    description: "Correlation vs. causation notes and mandatory decision-support-only notice.",
  },
];

export interface ReportGenerateRequest {
  dataset_id?: string;
  period_label: string;
  sections: string[];
  formats: ReportFormat[];
  confirm_aggregate_only: boolean;
}

export interface ReportDownloadLinks {
  pdf: string | null;
  docx: string | null;
  expires_at: string;
}

export interface InclusionReportItem {
  id: string;
  tenant_id: string;
  dataset_id: string | null;
  title: string;
  period_label: string;
  status: ReportStatus;
  trigger_type: ReportTriggerType;
  data_provenance: string | null;
  sections: string[];
  formats: ReportFormat[];
  suppressed_groups_count: number | null;
  error_message: string | null;
  download_links: ReportDownloadLinks | null;
  expires_at: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface ReportListResponse {
  items: InclusionReportItem[];
  total: number;
  retention_months: number;
}

export interface ReportScheduleConfig {
  enabled: boolean;
  day_of_month: number;
  hour_utc: number;
  sections: string[];
  formats: ReportFormat[];
}
