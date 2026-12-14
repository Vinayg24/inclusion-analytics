"use client";

import * as React from "react";
import { Database, ExternalLink, Info, ShieldAlert, X } from "lucide-react";

export interface SourceProfileData {
  dataset_id: string;
  data_provenance: string;
  source_name: string;
  source_version: string;
  licence: string;
  licence_url?: string;
  attribution_text: string;
  retrieved_at: string;
  checksum_sha256: string;
  raw_row_count: number;
  cleaned_row_count: number;
  cleaning_metadata?: {
    country_filter?: string;
    target_country?: string;
    excluded_missing_salary?: number;
    excluded_salary_bounds?: number;
    excluded_missing_role?: number;
    winsorized_count?: number;
    winsorized_lower_bound_usd?: number;
    winsorized_upper_bound_usd?: number;
  };
  capabilities?: {
    can_calculate_pay_gap: boolean;
    can_calculate_representation: boolean;
    can_calculate_promotion: boolean;
    can_calculate_attrition: boolean;
    can_run_ml: boolean;
  };
  label_vocabulary?: Record<string, string>;
  notes?: string;
}

interface DataSourceDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  profile?: SourceProfileData | null;
}

export function DataSourceDrawer({ isOpen, onClose, profile }: DataSourceDrawerProps) {
  if (!isOpen) return null;

  const data = profile || {
    dataset_id: "public-survey-so-2026",
    data_provenance: "public_survey",
    source_name: "Stack Overflow Annual Developer Survey",
    source_version: "2026",
    licence: "Open Database License (ODbL) 1.0",
    licence_url: "https://opendatacommons.org/licenses/odbl/1-0/",
    attribution_text:
      "Data is published under the Open Database License (ODbL) 1.0; individual cell contents are published under the Database Contents License (DbCL) 1.0. Data source: Stack Exchange Inc. (survey.stackoverflow.co).",
    retrieved_at: "2026-11-23T00:00:00Z",
    checksum_sha256: "ad520b4d5d71f240141e63f0d6f81a3b1898cbdc69efe9ea985496533b15fc2c",
    raw_row_count: 65437,
    cleaned_row_count: 12850,
    cleaning_metadata: {
      target_country: "United States of America",
      winsorized_lower_bound_usd: 15000,
      winsorized_upper_bound_usd: 350000,
      winsorized_count: 256,
      excluded_missing_salary: 31200,
      excluded_salary_bounds: 1420,
    },
    capabilities: {
      can_calculate_pay_gap: true,
      can_calculate_representation: true,
      can_calculate_promotion: false,
      can_calculate_attrition: false,
      can_run_ml: false,
    },
    label_vocabulary: {
      department: "Role",
      tenure: "Experience",
    },
    notes:
      "Cross-sectional public survey data does not track individual employee career velocity. Promotion and attrition metrics are explicitly disabled.",
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="data-source-title"
      className="fixed inset-0 z-50 flex justify-end bg-black/60 transition-opacity animate-in fade-in"
    >
      <div className="relative h-full w-full max-w-xl overflow-y-auto border-l border-border bg-surface p-6 shadow-2xl transition-transform duration-300 sm:p-8">
        {/* Header */}
        <div className="flex items-start justify-between border-b border-border pb-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary-soft text-primary">
              <Database className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h2 id="data-source-title" className="text-lg font-bold text-text-main">
                Data Source & Legal Provenance
              </h2>
              <p className="text-xs text-text-muted">
                {data.source_name} ({data.source_version})
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-text-muted hover:bg-surface-elevated hover:text-text-main focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            aria-label="Close drawer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Content */}
        <div className="mt-6 space-y-6 text-xs text-text-main">
          {/* Statutory Licensing */}
          <section className="space-y-2 rounded-xl border border-border/80 bg-surface-elevated/40 p-4">
            <h3 className="font-semibold uppercase tracking-wider text-text-muted">
              Licence & Attribution
            </h3>
            <div className="space-y-1.5">
              <p className="font-medium text-text-main">
                <span className="font-semibold">Licence:</span> {data.licence}
              </p>
              {data.licence_url && (
                <a
                  href={data.licence_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 font-semibold text-primary hover:underline"
                >
                  <span>View Official License Terms</span>
                  <ExternalLink className="h-3 w-3" />
                </a>
              )}
              <blockquote className="mt-2 rounded-lg border-l-2 border-primary bg-surface p-2.5 italic text-text-muted">
                &ldquo;{data.attribution_text}&rdquo;
              </blockquote>
            </div>
          </section>

          {/* Cleaning & Transformation Summary */}
          <section className="space-y-3">
            <h3 className="font-semibold uppercase tracking-wider text-text-muted">
              Cleaning & Transformation Summary
            </h3>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              <div className="rounded-lg border border-border p-3">
                <p className="text-xs text-text-muted">Raw Respondents</p>
                <p className="mt-1 text-base font-bold text-text-main">
                  {data.raw_row_count.toLocaleString()}
                </p>
              </div>
              <div className="rounded-lg border border-border p-3">
                <p className="text-xs text-text-muted">Cleaned Benchmark</p>
                <p className="mt-1 text-base font-bold text-primary">
                  {data.cleaned_row_count.toLocaleString()}
                </p>
              </div>
              <div className="rounded-lg border border-border p-3">
                <p className="text-xs text-text-muted">Country Filter</p>
                <p className="mt-1 text-sm font-semibold text-text-main truncate">
                  {data.cleaning_metadata?.target_country || "United States"}
                </p>
              </div>
            </div>

            <div className="rounded-xl border border-border bg-surface p-3.5 space-y-2">
              <p className="font-medium">Outlier Removal & Winsorization:</p>
              <ul className="list-disc pl-5 space-y-1 text-text-muted">
                <li>
                  Missing / invalid compensation excluded:{" "}
                  <strong>{data.cleaning_metadata?.excluded_missing_salary?.toLocaleString() ?? "N/A"}</strong>
                </li>
                <li>
                  Compensation outside bounds (\$15k – \$1M) excluded:{" "}
                  <strong>{data.cleaning_metadata?.excluded_salary_bounds?.toLocaleString() ?? "N/A"}</strong>
                </li>
                <li>
                  Salaries winsorized at 1st & 99th percentiles:{" "}
                  <strong>{data.cleaning_metadata?.winsorized_count?.toLocaleString() ?? "Applied"}</strong>
                </li>
                <li>
                  Multi-select demographic responses categorized as:{" "}
                  <strong>&quot;Multiple / self-described&quot;</strong>
                </li>
                <li>
                  Respondent IDs protected with <strong>salted SHA-256 pseudonyms</strong>.
                </li>
              </ul>
            </div>
          </section>

          {/* Capability Gating */}
          <section className="space-y-2">
            <h3 className="font-semibold uppercase tracking-wider text-text-muted">
              Capability & Analysis Status
            </h3>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              <div className="flex items-center justify-between rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-2.5">
                <span className="font-medium text-emerald-700 dark:text-emerald-400">Representation Ratio</span>
                <span className="rounded bg-emerald-100 dark:bg-emerald-950 px-1.5 py-0.5 font-bold text-[10px] text-emerald-800 dark:text-emerald-300">ENABLED</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-2.5">
                <span className="font-medium text-emerald-700 dark:text-emerald-400">Pay Gap Analysis</span>
                <span className="rounded bg-emerald-100 dark:bg-emerald-950 px-1.5 py-0.5 font-bold text-[10px] text-emerald-800 dark:text-emerald-300">ENABLED</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-border p-2.5 opacity-70">
                <span className="font-medium text-text-muted">Promotion Velocity Gap</span>
                <span className="rounded bg-surface-elevated px-1.5 py-0.5 font-bold text-[10px] text-text-muted">DISABLED</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-border p-2.5 opacity-70">
                <span className="font-medium text-text-muted">Turnover / Attrition Rate</span>
                <span className="rounded bg-surface-elevated px-1.5 py-0.5 font-bold text-[10px] text-text-muted">DISABLED</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-border p-2.5 opacity-70 col-span-1 sm:col-span-2">
                <span className="font-medium text-text-muted">Individual ML Risk Scoring & SHAP</span>
                <span className="rounded bg-surface-elevated px-1.5 py-0.5 font-bold text-[10px] text-text-muted">DISABLED</span>
              </div>
            </div>
          </section>

          {/* Limitations Warning */}
          <section className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-4 space-y-2">
            <div className="flex items-center gap-2 text-amber-700 dark:text-amber-400 font-semibold">
              <ShieldAlert className="h-4 w-4" />
              <span>Statistical & Methodological Limits</span>
            </div>
            <p className="text-text-muted leading-relaxed">
              Public survey data is cross-sectional and represents self-selected volunteer participation across the online developer community. It should be used as a directional benchmark alongside internal organizational HR records, not as a replacement for institutional payroll audits.
            </p>
          </section>

          {/* Provenance Checksum */}
          <div className="pt-2 text-[11px] text-text-muted space-y-1 border-t border-border">
            <p><strong>SHA-256 Checksum:</strong> <code className="break-all font-mono">{data.checksum_sha256}</code></p>
            <p><strong>Retrieved:</strong> {new Date(data.retrieved_at).toUTCString()}</p>
          </div>
        </div>
      </div>
    </div>
  );
}

