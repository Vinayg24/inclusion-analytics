"use client";

import * as React from "react";
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  Download,
  Info,
  Lock,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { BreakdownTableRow, MetricDefinitionConfig } from "@/types/drilldown";
import { Button } from "@/components/ui/button";

export interface DrilldownTableProps {
  rows: BreakdownTableRow[];
  config: MetricDefinitionConfig;
  isAdmin?: boolean;
  onSelectRow?: (row: BreakdownTableRow) => void;
  hoveredRowId?: string | null;
  onHoverRow?: (rowId: string | null) => void;
}

export function DrilldownTable({
  rows,
  config,
  isAdmin = false,
  onSelectRow,
  hoveredRowId,
  onHoverRow,
}: DrilldownTableProps) {
  const [sortField, setSortField] = React.useState<keyof BreakdownTableRow>("difference");
  const [sortDirection, setSortDirection] = React.useState<"asc" | "desc">("desc");
  const [page, setPage] = React.useState(1);
  const pageSize = 8;

  // Sorting
  const sortedRows = React.useMemo(() => {
    return [...rows].sort((a, b) => {
      let aVal = a[sortField];
      let bVal = b[sortField];

      if (aVal === null || aVal === undefined) return 1;
      if (bVal === null || bVal === undefined) return -1;

      if (typeof aVal === "string") {
        return sortDirection === "asc"
          ? (aVal as string).localeCompare(bVal as string)
          : (bVal as string).localeCompare(aVal as string);
      }

      return sortDirection === "asc"
        ? (aVal as number) - (bVal as number)
        : (bVal as number) - (aVal as number);
    });
  }, [rows, sortField, sortDirection]);

  // Pagination
  const totalPages = Math.ceil(sortedRows.length / pageSize) || 1;
  const paginatedRows = React.useMemo(() => {
    const start = (page - 1) * pageSize;
    return sortedRows.slice(start, start + pageSize);
  }, [sortedRows, page, pageSize]);

  const handleSort = (field: keyof BreakdownTableRow) => {
    if (sortField === field) {
      setSortDirection((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortField(field);
      setSortDirection("desc");
    }
  };

  const getAriaSort = (field: keyof BreakdownTableRow) => {
    if (sortField !== field) return "none";
    return sortDirection === "asc" ? "ascending" : "descending";
  };

  // CSV Export with Privacy Suppression Preserved
  const handleDownloadCsv = () => {
    const headers = [
      "Department",
      "Demographic Group",
      "Headcount",
      `Value (${config.unit})`,
      "Benchmark Reference",
      "Difference",
      "95% Confidence Interval",
      "Status",
    ];

    const csvLines = [headers.join(",")];
    sortedRows.forEach((r) => {
      let ciStr = "—";
      if (!r.isSuppressed && r.ci_low !== null && r.ci_low !== undefined && r.ci_high !== null && r.ci_high !== undefined) {
        ciStr = `[${r.ci_low.toFixed(1)}, ${r.ci_high.toFixed(1)}]`;
      }
      const line = [
        `"${r.department}"`,
        `"${r.group}"`,
        r.headcount,
        r.isSuppressed ? '"Hidden (< 5)"' : `"${r.formattedValue}"`,
        `"${r.formattedReference}"`,
        r.isSuppressed ? '"—"' : `"${r.formattedDifference}"`,
        `"${ciStr}"`,
        `"${r.statusLabel}"`,
      ];
      csvLines.push(line.join(","));
    });

    const blob = new Blob([csvLines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `${config.id}_breakdown_report.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="shadow-xs space-y-4 rounded-xl border border-border bg-surface p-5 md:p-6">
      {/* Table Header Controls */}
      <div className="border-border/40 flex flex-wrap items-center justify-between gap-3 border-b pb-3">
        <div>
          <h2 className="text-base font-bold text-text-main">
            {config.title} Detailed Cohort Breakdown
          </h2>
          <p className="text-xs text-text-muted">
            All cohorts meeting privacy thresholds ($k \ge 5$). Micro-cohorts smaller than 5
            individuals are systematically masked.
          </p>
        </div>

        {isAdmin && (
          <Button
            variant="outline"
            size="sm"
            onClick={handleDownloadCsv}
            leftIcon={<Download className="h-4 w-4" />}
            className="min-h-[40px]"
          >
            Download CSV
          </Button>
        )}
      </div>

      {/* Desktop / Tablet Scroll Container */}
      <div className="hidden max-h-[520px] overflow-x-auto rounded-lg border border-border md:block">
        <table className="w-full border-collapse text-left text-xs">
          <thead className="shadow-2xs sticky top-0 z-10 border-b border-border bg-canvas font-semibold text-text-main">
            <tr>
              <th scope="col" className="p-3" aria-sort={getAriaSort("department")}>
                <button
                  type="button"
                  onClick={() => handleSort("department")}
                  className="-m-1 flex items-center gap-1 rounded p-1 font-semibold hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                >
                  <span>Department</span>
                  <ArrowUpDown className="h-3 w-3 text-text-muted" aria-hidden="true" />
                </button>
              </th>
              <th scope="col" className="p-3" aria-sort={getAriaSort("group")}>
                <button
                  type="button"
                  onClick={() => handleSort("group")}
                  className="-m-1 flex items-center gap-1 rounded p-1 font-semibold hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                >
                  <span>Demographic Group</span>
                  <ArrowUpDown className="h-3 w-3 text-text-muted" aria-hidden="true" />
                </button>
              </th>
              <th scope="col" className="p-3 text-right" aria-sort={getAriaSort("headcount")}>
                <button
                  type="button"
                  onClick={() => handleSort("headcount")}
                  className="-m-1 ml-auto inline-flex items-center gap-1 rounded p-1 font-semibold hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                >
                  <span>Headcount</span>
                  <ArrowUpDown className="h-3 w-3 text-text-muted" aria-hidden="true" />
                </button>
              </th>
              <th scope="col" className="p-3 text-right" aria-sort={getAriaSort("value")}>
                <button
                  type="button"
                  onClick={() => handleSort("value")}
                  className="-m-1 ml-auto inline-flex items-center gap-1 rounded p-1 font-semibold hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                >
                  <span>Group Value</span>
                  <ArrowUpDown className="h-3 w-3 text-text-muted" aria-hidden="true" />
                </button>
              </th>
              <th scope="col" className="p-3 text-right">
                Benchmark
              </th>
              <th scope="col" className="p-3 text-right" aria-sort={getAriaSort("difference")}>
                <button
                  type="button"
                  onClick={() => handleSort("difference")}
                  className="-m-1 ml-auto inline-flex items-center gap-1 rounded p-1 font-semibold hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                >
                  <span>Disparity (Diff)</span>
                  <ArrowUpDown className="h-3 w-3 text-text-muted" aria-hidden="true" />
                </button>
              </th>
              <th scope="col" className="p-3 text-right">
                <span>95% Conf. Interval</span>
              </th>
              <th scope="col" className="p-3">
                Status
              </th>
            </tr>
          </thead>
          <tbody className="divide-border/60 divide-y">
            {paginatedRows.map((row) => {
              const isHovered = hoveredRowId === row.id;
              const isNegative = (row.difference ?? 0) < 0;
              const isUnclear =
                row.significance === "unclear" ||
                (row.status === "watch" && row.significance !== "clear");

              return (
                <tr
                  key={row.id}
                  onClick={() => onSelectRow?.(row)}
                  onMouseEnter={() => onHoverRow?.(row.id)}
                  onMouseLeave={() => onHoverRow?.(null)}
                  className={`group cursor-pointer transition-colors ${
                    isHovered ? "bg-primary-soft/70" : "hover:bg-primary-soft/40"
                  }`}
                >
                  <td className="p-3 font-semibold text-text-main">{row.department}</td>
                  <td className="p-3 font-medium text-text-muted">{row.group}</td>
                  <td className="p-3 text-right font-mono tabular-nums text-text-muted">
                    {row.headcount}
                  </td>
                  <td className="p-3 text-right font-mono font-bold tabular-nums text-text-main">
                    {row.isSuppressed ? (
                      <span className="inline-flex items-center gap-1 font-sans text-xs font-normal text-warning">
                        <Lock className="h-3 w-3" aria-hidden="true" />
                        <span>Hidden (&lt; 5)</span>
                      </span>
                    ) : (
                      <span>{row.formattedValue}</span>
                    )}
                  </td>
                  <td className="p-3 text-right font-mono tabular-nums text-text-muted">
                    {row.formattedReference}
                  </td>
                  <td className="p-3 text-right font-mono tabular-nums">
                    {row.isSuppressed ? (
                      <span className="text-text-muted">—</span>
                    ) : (
                      <div className="flex items-center justify-end gap-2">
                        {/* Inline Micro Difference Bar */}
                        <div className="border-border/60 flex h-1.5 w-12 overflow-hidden rounded-full border bg-canvas">
                          <div
                            className={`h-full ${isNegative ? "bg-danger" : "bg-success"}`}
                            style={{
                              width: `${Math.min(100, Math.abs(row.difference ?? 0) * 15)}%`,
                            }}
                          />
                        </div>
                        <span
                          className={`font-semibold ${isNegative ? "text-danger" : "text-success"}`}
                        >
                          {row.formattedDifference}
                        </span>
                      </div>
                    )}
                  </td>
                  <td className="p-3 text-right font-mono tabular-nums">
                    {row.isSuppressed ? (
                      <span className="text-text-muted">—</span>
                    ) : row.ci_low !== null && row.ci_low !== undefined && row.ci_high !== null && row.ci_high !== undefined ? (
                      <div className="flex flex-col items-end">
                        <span className="text-text-main text-[11px] font-medium">
                          [{row.ci_low > 0 ? "+" : ""}{row.ci_low.toFixed(1)}, {row.ci_high > 0 ? "+" : ""}{row.ci_high.toFixed(1)}]
                        </span>
                        {isUnclear && (
                          <span
                            className="inline-flex items-center gap-0.5 text-[9px] text-warning"
                            title="The gap could be due to chance in a group this size"
                          >
                            <Info className="h-2.5 w-2.5" />
                            <span>Not clearly diff</span>
                          </span>
                        )}
                      </div>
                    ) : row.significance === "insufficient_data" ? (
                      <span className="text-[10px] text-text-muted" title="Group too small for stable bootstrap interval (n < 30)">
                        n &lt; 30
                      </span>
                    ) : (
                      <span className="text-text-muted">—</span>
                    )}
                  </td>
                  <td className="p-3 font-sans">
                    <span
                      className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                        row.status === "on_track"
                          ? "bg-success-soft text-success"
                          : row.status === "watch"
                            ? "bg-warning-soft text-warning"
                            : row.status === "action_needed"
                              ? "bg-danger-soft text-danger"
                              : "bg-warning-soft/60 text-warning"
                      }`}
                    >
                      {row.statusLabel}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Mobile Stacked Cards View */}
      <div className="block space-y-3 md:hidden">
        {paginatedRows.map((row) => (
          <button
            key={row.id}
            type="button"
            onClick={() => onSelectRow?.(row)}
            className="hover:border-primary/60 w-full cursor-pointer space-y-2.5 rounded-xl border border-border bg-canvas p-4 text-left transition-all"
          >
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-xs font-bold text-text-main">{row.department}</h3>
                <p className="text-[11px] text-text-muted">{row.group}</p>
              </div>
              <span
                className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                  row.status === "on_track"
                    ? "bg-success-soft text-success"
                    : row.status === "watch"
                      ? "bg-warning-soft text-warning"
                      : row.status === "action_needed"
                        ? "bg-danger-soft text-danger"
                        : "bg-warning-soft text-warning"
                }`}
              >
                {row.statusLabel}
              </span>
            </div>

            <div className="border-border/40 grid grid-cols-3 gap-2 border-t pt-1 font-mono text-xs">
              <div>
                <span className="block font-sans text-[10px] text-text-muted">Headcount</span>
                <span className="font-semibold tabular-nums">{row.headcount}</span>
              </div>
              <div>
                <span className="block font-sans text-[10px] text-text-muted">Value</span>
                {row.isSuppressed ? (
                  <span className="flex items-center gap-0.5 font-sans text-[10px] font-medium text-warning">
                    <Lock className="h-3 w-3" />
                    <span>Hidden</span>
                  </span>
                ) : (
                  <span className="font-bold tabular-nums text-primary">{row.formattedValue}</span>
                )}
              </div>
              <div>
                <span className="block font-sans text-[10px] text-text-muted">Disparity</span>
                <span
                  className={`font-semibold tabular-nums ${
                    (row.difference ?? 0) < 0 ? "text-danger" : "text-success"
                  }`}
                >
                  {row.formattedDifference}
                </span>
              </div>
            </div>

            {!row.isSuppressed && row.ci_low !== null && row.ci_low !== undefined && (
              <div className="border-border/40 border-t pt-1 flex items-center justify-between text-[11px] font-mono text-text-muted">
                <span>95% CI: [{row.ci_low > 0 ? "+" : ""}{row.ci_low.toFixed(1)}, {row.ci_high !== null && row.ci_high !== undefined && row.ci_high > 0 ? "+" : ""}{row.ci_high?.toFixed(1)}]</span>
                {(row.significance === "unclear" || (row.status === "watch" && row.significance !== "clear")) && (
                  <span className="text-[10px] text-warning font-sans flex items-center gap-0.5">
                    <Info className="h-2.5 w-2.5" /> Not clearly different
                  </span>
                )}
              </div>
            )}
          </button>
        ))}
      </div>

      {/* Pagination Footer */}
      <div className="border-border/40 flex flex-wrap items-center justify-between gap-3 border-t pt-3 text-xs text-text-muted">
        <span>
          Showing {(page - 1) * pageSize + 1} to {Math.min(page * pageSize, sortedRows.length)} of{" "}
          {sortedRows.length} cohorts
        </span>

        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            leftIcon={<ChevronLeft className="h-3.5 w-3.5" />}
          >
            Previous
          </Button>
          <span className="px-1 font-mono font-semibold tabular-nums text-text-main">
            Page {page} of {totalPages}
          </span>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
            rightIcon={<ChevronRight className="h-3.5 w-3.5" />}
          >
            Next
          </Button>
        </div>
      </div>
    </div>
  );
}
