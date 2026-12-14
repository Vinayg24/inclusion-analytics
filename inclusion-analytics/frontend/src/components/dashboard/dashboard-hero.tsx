"use client";

import * as React from "react";
import Link from "next/link";
import { ArrowRight, Download, RefreshCw, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import { MetricsSummaryResponse } from "@/types/metrics";
import { ExportModal } from "@/components/export/export-modal";

export interface DashboardHeroProps {
  summary?: MetricsSummaryResponse;
  isAdmin?: boolean;
  onRefresh?: () => void;
  isRefreshing?: boolean;
  openAlertsCount?: number;
}

export function DashboardHero({
  summary,
  isAdmin = false,
  onRefresh,
  isRefreshing = false,
  openAlertsCount,
}: DashboardHeroProps) {
  const [showExportModal, setShowExportModal] = React.useState(false);
  const topInsight = summary?.top_insight;
  const headline =
    openAlertsCount !== undefined && openAlertsCount > 0
      ? `${openAlertsCount} ALERTS NEED YOUR ATTENTION.`
      : topInsight?.headline ||
        (summary?.unresolved_gaps_count && summary.unresolved_gaps_count > 0
          ? `${summary.unresolved_gaps_count} GAPS NEED YOUR ATTENTION.`
          : "YOUR TEAM IS ON TRACK.");

  const supportingText =
    topInsight?.supporting_text ||
    "Evaluate institutional diversity benchmarks, address departmental compensation gaps, and monitor demographic mobility.";

  const institutionName = summary?.tenant_name || "Demo University";
  const asOfDate = summary?.as_of_date || "12 Nov 2024";

  return (
    <section
      aria-label="Executive Overview"
      className="relative flex min-h-[260px] flex-col justify-between overflow-hidden rounded-2xl border border-[#0A5C9B] bg-[#07518A] p-6 text-[#FFF0D5] shadow-lg sm:p-8 md:min-h-[280px] lg:p-10"
    >
      {/* ── Abstract Geometric SVG Motif (Decorative, aria-hidden) ── */}
      <div
        className="pointer-events-none absolute -right-8 -top-8 h-72 w-72 select-none opacity-20 sm:h-96 sm:w-96"
        aria-hidden="true"
      >
        <svg
          viewBox="0 0 400 400"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          className="h-full w-full"
        >
          <circle
            cx="200"
            cy="200"
            r="160"
            stroke="#FFF0D5"
            strokeWidth="2"
            strokeDasharray="8 8"
          />
          <circle cx="200" cy="200" r="110" stroke="#F5E500" strokeWidth="3" />
          <rect x="180" y="60" width="40" height="280" rx="8" fill="#FFF0D5" fillOpacity="0.3" />
          <rect x="120" y="140" width="40" height="200" rx="8" fill="#F5E500" fillOpacity="0.4" />
          <rect x="240" y="100" width="40" height="240" rx="8" fill="#FFF0D5" fillOpacity="0.25" />
          <circle cx="300" cy="90" r="12" fill="#F5E500" />
          <circle cx="100" cy="280" r="8" fill="#FFF0D5" />
          <circle cx="290" cy="310" r="6" fill="#F5E500" />
        </svg>
      </div>

      {/* ── Top Metadata Line with Refresh Action ── */}
      <div className="relative z-10 flex flex-wrap items-center justify-between gap-4 text-xs">
        <div className="flex items-center gap-2 text-[#B3D1E8]">
          <span className="font-semibold text-[#FFF0D5]">{institutionName}</span>
          <span>·</span>
          <span>Data as of {asOfDate}</span>
          <button
            type="button"
            onClick={onRefresh}
            disabled={isRefreshing}
            className="rounded p-1 text-[#B3D1E8] transition-colors hover:bg-[#0A5C9B] hover:text-[#FFF0D5] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]"
            title="Refresh metrics data"
            aria-label="Refresh metrics data"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin text-[#F5E500]" : ""}`}
              aria-hidden="true"
            />
          </button>
        </div>

        {summary?.suppressed_count ? (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#0A5C9B]/70 px-2.5 py-1 text-[11px] text-[#B3D1E8]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#F5E500]" aria-hidden="true" />
            {summary.suppressed_count} cohorts protected (&lt; 5)
          </span>
        ) : null}
      </div>

      {/* ── Center Content: Data-Driven Display Headline ── */}
      <div className="relative z-10 my-4 max-w-2xl space-y-3 sm:my-6">
        <div className="space-y-2">
          <h1 className="font-display text-3xl uppercase leading-[0.95] tracking-tight text-[#FFF0D5] sm:text-4xl lg:text-5xl">
            {headline}
          </h1>
          {/* Decorative Yellow Accent Bar (Rule: strict decorative use on deep blue) */}
          <div className="h-2 w-20 rounded-full bg-[#F5E500]" aria-hidden="true" />
        </div>

        <p className="max-w-xl text-sm leading-relaxed text-[#B3D1E8] sm:text-base">
          {supportingText}
        </p>
      </div>

      {/* ── Actions: Yellow Pill CTA + Admin Ghost Action ── */}
      <div className="relative z-10 flex flex-wrap items-center gap-3 pt-1">
        <a href="#gaps-review">
          <Button
            variant="highlight"
            size="pill"
            rightIcon={<ArrowRight className="h-4 w-4" aria-hidden="true" />}
          >
            Review gaps
          </Button>
        </a>

        {isAdmin && (
          <>
            <Link href="/upload">
              <Button
                variant="outline"
                size="pill"
                className="border-[#B3D1E8]/50 text-[#FFF0D5] hover:border-[#FFF0D5] hover:bg-[#0A5C9B] min-h-[44px]"
                leftIcon={<Upload className="h-4 w-4 text-[#FFF0D5]" aria-hidden="true" />}
              >
                Upload new data
              </Button>
            </Link>
            <Button
              variant="outline"
              size="pill"
              className="border-[#B3D1E8]/50 text-[#FFF0D5] hover:border-[#FFF0D5] hover:bg-[#0A5C9B] min-h-[44px]"
              leftIcon={<Download className="h-4 w-4 text-[#FFF0D5]" aria-hidden="true" />}
              onClick={() => setShowExportModal(true)}
            >
              Export Metrics
            </Button>
          </>
        )}
      </div>

      <ExportModal
        isOpen={showExportModal}
        onClose={() => setShowExportModal(false)}
        exportType="metrics"
        downloadEndpoint="/api/export/metrics"
        title="Confirm Metrics Export"
        description="Download institutional diversity and retention metrics as a sanitized CSV. Cohorts with fewer than 5 people are suppressed."
      />
    </section>
  );
}
