"use client";

import * as React from "react";
import { ChartCard } from "@/components/ui/chart-card";
import {
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { FIXTURE_DIVERGING_GAPS } from "@/mocks/fixtures";
import { useCrossHighlight } from "./cross-highlight-context";

export interface DivergingBarChartProps {
  data?: typeof FIXTURE_DIVERGING_GAPS;
}

export function DivergingBarChart({ data = FIXTURE_DIVERGING_GAPS }: DivergingBarChartProps) {
  const { highlightedDepartment, setHighlightedDepartment } = useCrossHighlight();

  // Find max absolute gap for symmetrical diverging domain
  const maxAbs = Math.max(...data.map((d) => Math.abs(d.gap)), 12);

  const takeaway =
    "Engineering female faculty compensation (-12.0%) and URG promotion rates (-10.4 pts) represent the widest disparities requiring targeted intervention.";

  return (
    <ChartCard
      title="Where Gaps Are Widest"
      takeaway={takeaway}
      tableContent={
        <TableContainer>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Faculty / Department</TableHead>
                <TableHead>Demographic Cohort</TableHead>
                <TableHead className="text-right">Observed Disparity</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.map((item, i) => (
                <TableRow key={i}>
                  <TableCell className="font-semibold text-text-main">{item.department}</TableCell>
                  <TableCell>{item.cohort}</TableCell>
                  <TableCell className="text-right font-bold tabular-nums">
                    {item.gap > 0 ? `+${item.gap.toFixed(1)}` : item.gap.toFixed(1)} {item.unit}
                  </TableCell>
                  <TableCell>
                    <Badge
                      variant={
                        item.status === "action_needed"
                          ? "danger"
                          : item.status === "watch"
                            ? "warning"
                            : "success"
                      }
                      dot
                    >
                      {item.status === "action_needed"
                        ? "Action needed"
                        : item.status === "watch"
                          ? "Watch"
                          : "On track"}
                    </Badge>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      }
    >
      <div
        className="flex select-none flex-col gap-2 pt-1"
        role="img"
        aria-label={`Diverging horizontal bar chart of disparity sizes. ${takeaway}`}
      >
        {/* Diverging Reference Line Labels */}
        <div className="border-border/50 flex items-center justify-between border-b px-2 pb-1 text-[10px] text-text-muted">
          <span>Disadvantage (Negative)</span>
          <span className="font-bold text-text-main">0 Parity</span>
          <span>Advantage (Positive)</span>
        </div>

        {/* Diverging Bars List */}
        <div className="space-y-2.5 pt-1">
          {data.map((item: any, idx) => {
            const isNegative = item.gap < 0;
            const barWidthPercent = (Math.abs(item.gap) / maxAbs) * 50;
            const isHighlighted = highlightedDepartment === item.department;
            const isOtherHighlighted = highlightedDepartment && !isHighlighted;
            const hasCi = item.ci_low !== undefined && item.ci_high !== undefined;
            const ciLeft = hasCi ? Math.max(0, Math.min(100, 50 + (item.ci_low / maxAbs) * 50)) : 50;
            const ciRight = hasCi ? Math.max(0, Math.min(100, 50 + (item.ci_high / maxAbs) * 50)) : 50;
            const isUnclear = item.significance === "unclear" || (hasCi && item.ci_low <= 0 && item.ci_high >= 0);

            return (
              <button
                key={idx}
                type="button"
                onMouseEnter={() => setHighlightedDepartment(item.department)}
                onMouseLeave={() => setHighlightedDepartment(null)}
                onFocus={() => setHighlightedDepartment(item.department)}
                onBlur={() => setHighlightedDepartment(null)}
                className={`group w-full cursor-pointer rounded-lg border p-2 text-left transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
                  isHighlighted
                    ? "shadow-xs border-primary bg-primary-soft"
                    : isOtherHighlighted
                      ? "bg-canvas/30 border-transparent opacity-35"
                      : "border-border/40 bg-canvas/50 hover:border-border"
                }`}
                aria-label={`${item.department} ${item.cohort}: ${item.gap > 0 ? `+${item.gap}` : item.gap} ${item.unit}. 95% Confidence Interval: [${item.ci_low ?? ""}, ${item.ci_high ?? ""}]. ${isUnclear ? "Not clearly different from parity." : "Statistically clear disparity."} Status: ${item.status}`}
              >
                <div className="mb-1 flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-text-main">{item.department}</span>
                    <span className="text-[11px] text-text-muted">· {item.cohort}</span>
                    {isUnclear && (
                      <span className="rounded bg-warning-soft px-1.5 py-0.2 text-[9px] font-semibold text-warning">
                        Not clearly different
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    {hasCi && (
                      <span className="font-mono text-[10px] text-text-muted">
                        CI: [{item.ci_low > 0 ? "+" : ""}{item.ci_low.toFixed(1)}, {item.ci_high > 0 ? "+" : ""}{item.ci_high.toFixed(1)}]
                      </span>
                    )}
                    <span
                      className={`font-mono text-xs font-bold tabular-nums ${
                        isNegative ? "text-danger" : "text-success"
                      }`}
                    >
                      {item.gap > 0 ? `+${item.gap.toFixed(1)}` : item.gap.toFixed(1)} {item.unit}
                    </span>
                  </div>
                </div>

                {/* The Diverging Bar Scale with Error Band Whisker */}
                <div className="relative py-1">
                  <div className="bg-border/40 relative flex h-3.5 w-full overflow-hidden rounded-full">
                    {/* Left half (Negative) */}
                    <div className="flex h-full w-1/2 justify-end">
                      {isNegative && (
                        <div
                          className="h-full rounded-l-full transition-all duration-300"
                          style={{
                            width: `${barWidthPercent * 2}%`,
                            backgroundColor: "#D55E00", // Color-blind safe vermilion
                          }}
                        />
                      )}
                    </div>

                    {/* Center Parity Zero Line */}
                    <div className="bg-text-main/80 z-10 h-full w-0.5" />

                    {/* Right half (Positive) */}
                    <div className="flex h-full w-1/2 justify-start">
                      {!isNegative && (
                        <div
                          className="h-full rounded-r-full transition-all duration-300"
                          style={{
                            width: `${barWidthPercent * 2}%`,
                            backgroundColor: "#009E73", // Color-blind safe bluish green
                          }}
                        />
                      )}
                    </div>
                  </div>

                  {/* Range Band / Error Bar Whisker Overlay */}
                  {hasCi && (
                    <div
                      className="pointer-events-none absolute inset-x-0 top-1/2 -translate-y-1/2 flex items-center z-20"
                      aria-hidden="true"
                    >
                      <div
                        className="absolute h-1.5 border-y-2 border-text-main/70 bg-text-main/20"
                        style={{
                          left: `${Math.min(ciLeft, ciRight)}%`,
                          width: `${Math.max(1, Math.abs(ciRight - ciLeft))}%`,
                        }}
                      >
                        {/* Left Endcap */}
                        <div className="absolute -left-0.5 -top-1 h-3.5 w-0.5 bg-text-main" />
                        {/* Right Endcap */}
                        <div className="absolute -right-0.5 -top-1 h-3.5 w-0.5 bg-text-main" />
                      </div>
                    </div>
                  )}
                </div>
              </button>
            );
          })}
        </div>
      </div>
    </ChartCard>
  );
}
