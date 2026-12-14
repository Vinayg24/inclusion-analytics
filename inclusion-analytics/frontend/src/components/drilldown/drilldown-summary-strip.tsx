"use client";

import * as React from "react";
import { AlertTriangle, Lock, ShieldCheck, TrendingDown, TrendingUp } from "lucide-react";
import { DrilldownSummaryStats } from "@/types/drilldown";

export interface DrilldownSummaryStripProps {
  stats: DrilldownSummaryStats;
  onFilterClick?: (type: "widest" | "improved" | "privacy", value?: string) => void;
  activeFilter?: string | null;
}

export function DrilldownSummaryStrip({
  stats,
  onFilterClick,
  activeFilter,
}: DrilldownSummaryStripProps) {
  return (
    <section aria-label="Key Metric Insights" className="grid grid-cols-1 gap-4 sm:grid-cols-3">
      {/* 1. Widest Gap Tile */}
      <button
        type="button"
        onClick={() => onFilterClick?.("widest", stats.widestGap.department)}
        className={`group rounded-xl border p-4 text-left transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
          activeFilter === stats.widestGap.department
            ? "bg-danger-soft/30 shadow-xs border-danger ring-1 ring-danger"
            : "hover:border-danger/60 hover:shadow-xs border-border bg-surface hover:-translate-y-0.5"
        }`}
      >
        <div className="flex items-center justify-between gap-2">
          <span className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-danger">
            <TrendingDown className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{stats.widestGap.title}</span>
          </span>
          <span className="text-[11px] text-text-muted transition-colors group-hover:text-primary">
            Click to filter &rarr;
          </span>
        </div>
        <div className="mt-2 flex items-baseline gap-2">
          <span className="font-mono text-2xl font-bold tabular-nums text-text-main">
            {stats.widestGap.value}
          </span>
          <span className="truncate text-xs font-medium text-text-muted">
            {stats.widestGap.department} &bull; {stats.widestGap.group}
          </span>
        </div>
        <p className="mt-1 line-clamp-2 text-xs text-text-muted">{stats.widestGap.sentence}</p>
      </button>

      {/* 2. Most Improved Tile */}
      <button
        type="button"
        onClick={() => onFilterClick?.("improved", stats.mostImproved.department)}
        className={`group rounded-xl border p-4 text-left transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
          activeFilter === stats.mostImproved.department
            ? "bg-success-soft/30 shadow-xs border-success ring-1 ring-success"
            : "hover:border-success/60 hover:shadow-xs border-border bg-surface hover:-translate-y-0.5"
        }`}
      >
        <div className="flex items-center justify-between gap-2">
          <span className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-success">
            <TrendingUp className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{stats.mostImproved.title}</span>
          </span>
          <span className="text-[11px] text-text-muted transition-colors group-hover:text-primary">
            Click to filter &rarr;
          </span>
        </div>
        <div className="mt-2 flex items-baseline gap-2">
          <span className="font-mono text-2xl font-bold tabular-nums text-text-main">
            {stats.mostImproved.value}
          </span>
          <span className="truncate text-xs font-medium text-text-muted">
            {stats.mostImproved.department} &bull; {stats.mostImproved.group}
          </span>
        </div>
        <p className="mt-1 line-clamp-2 text-xs text-text-muted">{stats.mostImproved.sentence}</p>
      </button>

      {/* 3. Groups Hidden for Privacy */}
      <button
        type="button"
        onClick={() => onFilterClick?.("privacy")}
        className={`group rounded-xl border p-4 text-left transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
          activeFilter === "privacy"
            ? "bg-warning-soft/40 shadow-xs border-warning ring-1 ring-warning"
            : "hover:border-warning/60 hover:shadow-xs border-border bg-surface hover:-translate-y-0.5"
        }`}
      >
        <div className="flex items-center justify-between gap-2">
          <span className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-warning">
            <Lock className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{stats.privacySuppressed.title}</span>
          </span>
          <span className="text-[11px] text-text-muted transition-colors group-hover:text-primary">
            Click to filter &rarr;
          </span>
        </div>
        <div className="mt-2 flex items-baseline gap-2">
          <span className="font-mono text-2xl font-bold tabular-nums text-text-main">
            {stats.privacySuppressed.count} cohorts
          </span>
          <span className="text-xs font-medium text-text-muted">k &lt; 5 suppressed</span>
        </div>
        <p className="mt-1 line-clamp-2 text-xs text-text-muted">
          {stats.privacySuppressed.sentence}
        </p>
      </button>
    </section>
  );
}
