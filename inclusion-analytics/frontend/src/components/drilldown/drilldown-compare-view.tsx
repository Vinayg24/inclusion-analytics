"use client";

import * as React from "react";
import { ArrowLeftRight, Check, Lock, Sparkles } from "lucide-react";
import { BreakdownTableRow, MetricDefinitionConfig } from "@/types/drilldown";

export interface DrilldownCompareViewProps {
  rows: BreakdownTableRow[];
  config: MetricDefinitionConfig;
  onSelectRow?: (row: BreakdownTableRow) => void;
}

export function DrilldownCompareView({ rows, config, onSelectRow }: DrilldownCompareViewProps) {
  // Available cohorts for selection
  const options = React.useMemo(() => {
    return rows.map((r) => ({
      id: r.id,
      label: `${r.department} — ${r.group}`,
      row: r,
    }));
  }, [rows]);

  const [entityAId, setEntityAId] = React.useState<string>(options[0]?.id || "");
  const [entityBId, setEntityBId] = React.useState<string>(options[1]?.id || "");

  const rowA = options.find((o) => o.id === entityAId)?.row || rows[0];
  const rowB = options.find((o) => o.id === entityBId)?.row || rows[1];

  // Auto-generate comparative narrative
  const comparisonSentence = React.useMemo(() => {
    if (!rowA || !rowB) return "";
    if (rowA.isSuppressed || rowB.isSuppressed) {
      return "Direct numeric comparison is masked because one or both selected cohorts contain fewer than 5 individuals (privacy suppression enforced).";
    }

    const diff = (rowA.value ?? 0) - (rowB.value ?? 0);
    const absDiff = Math.abs(diff).toFixed(2);
    const higher = diff > 0 ? rowA : rowB;
    const lower = diff > 0 ? rowB : rowA;

    if (config.id === "representation") {
      if (Math.abs(diff) < 0.05) {
        return `Both ${rowA.department} (${rowA.group}) and ${rowB.department} (${rowB.group}) exhibit comparable representation parity (difference < 0.05 ratio).`;
      }
      return `${higher.department} (${higher.group}) maintains a ${absDiff} higher representation ratio than ${lower.department} (${lower.group}) relative to institutional benchmark.`;
    }

    if (config.id === "promotion-gap") {
      if (Math.abs(diff) < 1.0) {
        return `Advancement velocity between ${rowA.department} and ${rowB.department} differs by less than 1.0 percentage points.`;
      }
      return `${lower.department} (${lower.group}) experiences a ${absDiff} percentage point wider promotion gap than ${higher.department} (${higher.group}).`;
    }

    if (config.id === "pay-gap") {
      return `${higher.department} (${higher.group}) exhibits a ${absDiff}% wider compensation disparity than ${lower.department} (${lower.group}).`;
    }

    return `${higher.department} (${higher.group}) reports ${absDiff}% higher turnover velocity than ${lower.department} (${lower.group}).`;
  }, [rowA, rowB, config]);

  return (
    <div className="shadow-xs space-y-5 rounded-xl border border-border bg-surface p-5 md:p-6">
      {/* Header */}
      <div className="border-border/40 flex flex-wrap items-center justify-between gap-3 border-b pb-3">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-text-main">
            <ArrowLeftRight className="h-4 w-4 text-primary" aria-hidden="true" />
            <span>Side-by-Side Cohort Comparison</span>
          </h2>
          <p className="text-xs text-text-muted">
            Select any two units or demographic cohorts to compare disparities and velocity.
          </p>
        </div>
      </div>

      {/* Selectors Row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {/* Selector A */}
        <div className="space-y-1.5">
          <label htmlFor="compare-select-a" className="text-xs font-bold text-text-main">
            Cohort A (Focus)
          </label>
          <select
            id="compare-select-a"
            value={entityAId}
            onChange={(e) => setEntityAId(e.target.value)}
            className="min-h-[44px] w-full rounded-lg border border-border-input bg-canvas p-2.5 text-xs font-semibold text-text-main focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
          >
            {options.map((opt) => (
              <option key={opt.id} value={opt.id}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        {/* Selector B */}
        <div className="space-y-1.5">
          <label htmlFor="compare-select-b" className="text-xs font-bold text-text-main">
            Cohort B (Benchmark / Comparison)
          </label>
          <select
            id="compare-select-b"
            value={entityBId}
            onChange={(e) => setEntityBId(e.target.value)}
            className="min-h-[44px] w-full rounded-lg border border-border-input bg-canvas p-2.5 text-xs font-semibold text-text-main focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
          >
            {options.map((opt) => (
              <option key={opt.id} value={opt.id}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Comparison Cards Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {/* Card A */}
        <button
          type="button"
          onClick={() => rowA && onSelectRow?.(rowA)}
          className="border-primary/30 bg-primary-soft/20 hover:border-primary/60 w-full cursor-pointer space-y-3 rounded-xl border p-4 text-left transition-all"
        >
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold uppercase tracking-wider text-primary">
              Cohort A
            </span>
            <span
              className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                rowA?.status === "on_track"
                  ? "bg-success-soft text-success"
                  : rowA?.status === "watch"
                    ? "bg-warning-soft text-warning"
                    : "bg-danger-soft text-danger"
              }`}
            >
              {rowA?.statusLabel}
            </span>
          </div>

          <div>
            <h3 className="text-sm font-bold text-text-main">{rowA?.department}</h3>
            <p className="text-xs text-text-muted">
              {rowA?.group} &bull; Headcount: {rowA?.headcount}
            </p>
          </div>

          <div className="border-border/40 flex items-baseline justify-between border-t pt-2 font-mono">
            <span className="font-sans text-xs text-text-muted">Metric Value:</span>
            {rowA?.isSuppressed ? (
              <span className="flex items-center gap-1 font-sans text-xs font-medium text-warning">
                <Lock className="h-3 w-3" />
                <span>Hidden (&lt; 5)</span>
              </span>
            ) : (
              <span className="text-xl font-bold tabular-nums text-text-main">
                {rowA?.formattedValue}
              </span>
            )}
          </div>
        </button>

        {/* Card B */}
        <button
          type="button"
          onClick={() => rowB && onSelectRow?.(rowB)}
          className="hover:border-primary/60 w-full cursor-pointer space-y-3 rounded-xl border border-border bg-canvas p-4 text-left transition-all"
        >
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold uppercase tracking-wider text-text-muted">
              Cohort B
            </span>
            <span
              className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                rowB?.status === "on_track"
                  ? "bg-success-soft text-success"
                  : rowB?.status === "watch"
                    ? "bg-warning-soft text-warning"
                    : "bg-danger-soft text-danger"
              }`}
            >
              {rowB?.statusLabel}
            </span>
          </div>

          <div>
            <h3 className="text-sm font-bold text-text-main">{rowB?.department}</h3>
            <p className="text-xs text-text-muted">
              {rowB?.group} &bull; Headcount: {rowB?.headcount}
            </p>
          </div>

          <div className="border-border/40 flex items-baseline justify-between border-t pt-2 font-mono">
            <span className="font-sans text-xs text-text-muted">Metric Value:</span>
            {rowB?.isSuppressed ? (
              <span className="flex items-center gap-1 font-sans text-xs font-medium text-warning">
                <Lock className="h-3 w-3" />
                <span>Hidden (&lt; 5)</span>
              </span>
            ) : (
              <span className="text-xl font-bold tabular-nums text-text-main">
                {rowB?.formattedValue}
              </span>
            )}
          </div>
        </button>
      </div>

      {/* Auto-Generated Comparison Summary */}
      <div className="border-primary/20 bg-primary-soft/40 flex items-start gap-3 rounded-xl border p-4">
        <Sparkles className="mt-0.5 h-5 w-5 shrink-0 text-primary" aria-hidden="true" />
        <div className="space-y-1">
          <h4 className="text-xs font-bold uppercase tracking-wide text-text-main">
            Automated Disparity Analysis
          </h4>
          <p className="text-xs leading-relaxed text-text-main">{comparisonSentence}</p>
        </div>
      </div>
    </div>
  );
}
