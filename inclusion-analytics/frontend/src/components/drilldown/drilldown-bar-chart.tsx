"use client";

import * as React from "react";
import { ArrowUpDown, Table as TableIcon, BarChart3, Lock } from "lucide-react";
import { BreakdownTableRow, MetricDefinitionConfig } from "@/types/drilldown";

export interface DrilldownBarChartProps {
  rows: BreakdownTableRow[];
  config: MetricDefinitionConfig;
  isLoading?: boolean;
  onSelectRow?: (row: BreakdownTableRow) => void;
  onSwitchToTableTab?: () => void;
}

export function DrilldownBarChart({
  rows,
  config,
  isLoading = false,
  onSelectRow,
  onSwitchToTableTab,
}: DrilldownBarChartProps) {
  const [sortOrder, setSortOrder] = React.useState<"gap-desc" | "gap-asc" | "alpha">("gap-desc");
  const [isTableView, setIsTableView] = React.useState(false);
  const [hoveredId, setHoveredId] = React.useState<string | null>(null);

  if (isLoading) {
    return (
      <div className="shadow-xs h-[460px] animate-pulse space-y-4 rounded-xl border border-border bg-surface p-6">
        <div className="bg-border/60 h-6 w-48 rounded" />
        <div className="bg-canvas/60 h-80 rounded-lg" />
      </div>
    );
  }

  // Filter out suppressed rows from direct graphic bar rendering to guarantee privacy (k < 5)
  const nonSuppressedRows = rows.filter((r) => !r.isSuppressed && r.value !== null);
  const suppressedCount = rows.filter((r) => r.isSuppressed).length;

  // Sort rows based on selection
  const sortedRows = [...nonSuppressedRows].sort((a, b) => {
    if (sortOrder === "gap-desc") {
      return (b.difference ?? 0) - (a.difference ?? 0);
    }
    if (sortOrder === "gap-asc") {
      return (a.difference ?? 0) - (b.difference ?? 0);
    }
    return `${a.department} ${a.group}`.localeCompare(`${b.department} ${b.group}`);
  });

  // Cap at top 12 groups for graphic clarity
  const displayedRows = sortedRows.slice(0, 12);
  const hasMoreThan12 = sortedRows.length > 12;

  // Compute domain range for scaling
  const values = displayedRows.map((r) => r.value as number);
  const minVal = Math.min(config.parityBenchmark * 0.5, ...values, 0);
  const maxVal = Math.max(config.parityBenchmark * 1.5, ...values, 1.2);
  const range = maxVal - minVal || 1;

  const getPercent = (v: number) => {
    return Math.max(0, Math.min(100, ((v - minVal) / range) * 100));
  };

  const parityPercent = getPercent(config.parityBenchmark);

  return (
    <div className="shadow-xs space-y-4 rounded-xl border border-border bg-surface p-5 md:p-6">
      {/* Chart Control Bar */}
      <div className="border-border/40 flex flex-wrap items-center justify-between gap-3 border-b pb-3">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-text-main">
            <BarChart3 className="h-4 w-4 text-primary" aria-hidden="true" />
            <span>{config.title} Disparity Chart</span>
          </h2>
          <p className="text-xs text-text-muted">
            Benchmark parity reference at{" "}
            <strong className="text-text-main">{config.parityLabel}</strong>
          </p>
        </div>

        <div className="flex items-center gap-2">
          {/* Sort Selector */}
          <button
            type="button"
            onClick={() => {
              if (sortOrder === "gap-desc") setSortOrder("gap-asc");
              else if (sortOrder === "gap-asc") setSortOrder("alpha");
              else setSortOrder("gap-desc");
            }}
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-border bg-canvas px-3 py-1.5 text-xs font-semibold text-text-muted transition-colors hover:text-text-main"
          >
            <ArrowUpDown className="h-3.5 w-3.5" aria-hidden="true" />
            <span>
              Sort:{" "}
              {sortOrder === "gap-desc"
                ? "Disparity (High)"
                : sortOrder === "gap-asc"
                  ? "Disparity (Low)"
                  : "Alphabetical"}
            </span>
          </button>

          {/* Toggle Accessible Table View */}
          <button
            type="button"
            aria-pressed={isTableView}
            onClick={() => setIsTableView((prev) => !prev)}
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-border bg-canvas px-3 py-1.5 text-xs font-semibold text-text-muted transition-colors hover:text-text-main"
          >
            <TableIcon className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{isTableView ? "Show Chart" : "View as Table"}</span>
          </button>
        </div>
      </div>

      {/* Accessible Table Alternative */}
      {isTableView ? (
        <div className="overflow-x-auto rounded-lg border border-border">
          <table className="w-full text-left text-xs">
            <caption className="sr-only">
              Data table representation of {config.title} disparity chart
            </caption>
            <thead className="border-b border-border bg-canvas font-semibold text-text-main">
              <tr>
                <th scope="col" className="p-3">
                  Department &amp; Group
                </th>
                <th scope="col" className="p-3 text-right">
                  Headcount
                </th>
                <th scope="col" className="p-3 text-right">
                  Value ({config.unit})
                </th>
                <th scope="col" className="p-3 text-right">
                  Difference
                </th>
                <th scope="col" className="p-3">
                  Status
                </th>
              </tr>
            </thead>
            <tbody className="divide-border/60 divide-y font-mono">
              {displayedRows.map((row) => (
                <tr
                  key={row.id}
                  onClick={() => onSelectRow?.(row)}
                  className="hover:bg-primary-soft/50 cursor-pointer transition-colors"
                >
                  <td className="p-3 font-sans font-medium text-text-main">
                    {row.department} &bull; {row.group}
                  </td>
                  <td className="p-3 text-right tabular-nums">{row.headcount}</td>
                  <td className="p-3 text-right font-bold tabular-nums text-primary">
                    {row.formattedValue}
                  </td>
                  <td className="p-3 text-right tabular-nums">{row.formattedDifference}</td>
                  <td className="p-3 font-sans">
                    <span
                      className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                        row.status === "on_track"
                          ? "bg-success-soft text-success"
                          : row.status === "watch"
                            ? "bg-warning-soft text-warning"
                            : "bg-danger-soft text-danger"
                      }`}
                    >
                      {row.statusLabel}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        /* Visual Horizontal Diverging Bars */
        <div
          role="img"
          aria-label={`${config.title} horizontal chart showing ${displayedRows.length} cohorts with parity line at ${config.parityLabel}`}
          className="relative space-y-3 pb-2 pt-6"
        >
          {/* Vertical Parity Reference Line */}
          <div
            className="pointer-events-none absolute bottom-0 top-0 z-10 flex flex-col items-center"
            style={{ left: `${parityPercent}%` }}
          >
            <span className="text-on-primary shadow-xs -translate-y-2 rounded bg-primary px-1.5 py-0.5 font-mono text-[10px] font-bold">
              Parity: {config.parityBenchmark}
            </span>
            <div className="bg-primary/60 h-full w-[1.5px] border-l border-dashed border-primary" />
          </div>

          {/* Bar Rows */}
          {displayedRows.map((row) => {
            const isHovered = hoveredId === row.id;
            const isAnyHovered = hoveredId !== null;
            const rowPercent = getPercent(row.value as number);
            const isNegative = (row.value as number) < config.parityBenchmark;

            return (
              <div
                key={row.id}
                tabIndex={0}
                role="button"
                aria-label={`${row.department}, ${row.group}: ${row.formattedValue}, difference ${row.formattedDifference}`}
                onMouseEnter={() => setHoveredId(row.id)}
                onMouseLeave={() => setHoveredId(null)}
                onFocus={() => setHoveredId(row.id)}
                onBlur={() => setHoveredId(null)}
                onClick={() => onSelectRow?.(row)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onSelectRow?.(row);
                  }
                }}
                className={`group relative flex cursor-pointer items-center gap-3 rounded-lg p-1.5 transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
                  isHovered ? "bg-primary-soft/60" : isAnyHovered ? "opacity-40" : "opacity-100"
                }`}
              >
                {/* Cohort Label */}
                <div className="w-48 shrink-0 text-left sm:w-56">
                  <div className="truncate text-xs font-semibold text-text-main">
                    {row.department}
                  </div>
                  <div className="truncate text-[11px] text-text-muted">
                    {row.group} ({row.headcount})
                  </div>
                </div>

                {/* Track and Bar */}
                <div className="border-border/60 relative h-7 flex-1 overflow-hidden rounded-md border bg-canvas">
                  <div
                    className={`h-full rounded transition-all duration-300 ${
                      row.status === "on_track"
                        ? "bg-success"
                        : row.status === "watch"
                          ? "bg-warning"
                          : "bg-danger"
                    }`}
                    style={{
                      width: `${Math.max(4, Math.abs(rowPercent - parityPercent))}%`,
                      left: isNegative ? `${rowPercent}%` : `${parityPercent}%`,
                      position: "absolute",
                    }}
                  />
                </div>

                {/* Direct Value Label */}
                <div className="w-24 shrink-0 text-right font-mono text-xs font-bold tabular-nums text-text-main">
                  <span>{row.formattedValue}</span>
                  <span
                    className={`block text-[10px] font-normal ${
                      isNegative ? "text-danger" : "text-success"
                    }`}
                  >
                    {row.formattedDifference}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Footer Strip with Cap Notice and Suppressed Count */}
      <div className="border-border/40 flex flex-wrap items-center justify-between gap-3 border-t pt-3 text-xs text-text-muted">
        <div>
          {hasMoreThan12 && (
            <span>
              Showing top 12 of {sortedRows.length} cohorts.{" "}
              <button
                type="button"
                onClick={onSwitchToTableTab}
                className="ml-1 font-semibold text-primary hover:underline"
              >
                Show all in Table view &rarr;
              </button>
            </span>
          )}
        </div>

        {suppressedCount > 0 && (
          <div className="flex items-center gap-1.5 font-medium text-warning">
            <Lock className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>
              {suppressedCount} small cohort{suppressedCount > 1 ? "s" : ""} (&lt; 5 individuals)
              hidden to prevent re-identification.
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
