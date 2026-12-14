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
import { MetricsCompositionResponse } from "@/types/metrics";
import { useCrossHighlight } from "./cross-highlight-context";

export interface WorkforceCompositionChartProps {
  compositionData?: MetricsCompositionResponse;
  isLoading?: boolean;
  onDimensionChange?: (dim: "gender" | "ethnicity") => void;
}

export function WorkforceCompositionChart({
  compositionData,
  isLoading = false,
  onDimensionChange,
}: WorkforceCompositionChartProps) {
  const { highlightedSeries, setHighlightedSeries } = useCrossHighlight();
  const [activeDimension, setActiveDimension] = React.useState<"gender" | "ethnicity">("gender");

  if (isLoading || !compositionData) {
    return (
      <div className="shadow-xs h-96 animate-pulse rounded-xl border border-border bg-surface p-6">
        <div className="bg-border/60 mb-4 h-6 w-48 rounded" />
        <div className="bg-canvas/60 flex h-72 items-center justify-center rounded-lg">
          <span className="text-xs text-text-muted">Loading composition data...</span>
        </div>
      </div>
    );
  }

  const { total_headcount, segments } = compositionData;

  const handleDimChange = (dim: "gender" | "ethnicity") => {
    setActiveDimension(dim);
    if (onDimensionChange) onDimensionChange(dim);
  };

  // SVG Donut Math
  const size = 240;
  const strokeWidth = 32;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;

  let accumulatedPercent = 0;

  const takeaway =
    "Workforce headcount totals 1,500 active employees: Men represent 51.3%, Women 45.3%, and Non-binary / Other cohorts 3.4%.";

  return (
    <ChartCard
      title="Workforce Composition"
      takeaway={takeaway}
      headerAction={
        <div className="flex items-center gap-1 rounded-lg border border-border bg-canvas p-0.5 text-xs">
          <button
            type="button"
            onClick={() => handleDimChange("gender")}
            className={`rounded-md px-2.5 py-1 font-semibold transition-all ${
              activeDimension === "gender"
                ? "text-on-primary shadow-xs bg-primary"
                : "text-text-muted hover:text-text-main"
            }`}
          >
            Gender
          </button>
          <button
            type="button"
            onClick={() => handleDimChange("ethnicity")}
            className={`rounded-md px-2.5 py-1 font-semibold transition-all ${
              activeDimension === "ethnicity"
                ? "text-on-primary shadow-xs bg-primary"
                : "text-text-muted hover:text-text-main"
            }`}
          >
            Ethnicity
          </button>
        </div>
      }
      tableContent={
        <TableContainer>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Demographic Segment</TableHead>
                <TableHead className="text-right">Headcount</TableHead>
                <TableHead className="text-right">Percentage Share</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {segments.map((seg) => (
                <TableRow key={seg.id}>
                  <TableCell className="font-semibold text-text-main">{seg.label}</TableCell>
                  <TableCell className="text-right tabular-nums">
                    {seg.headcount.toLocaleString()}
                  </TableCell>
                  <TableCell className="text-right font-bold tabular-nums">
                    {seg.percentage.toFixed(1)}%
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      }
    >
      <div className="flex select-none flex-col items-center justify-around gap-6 py-2 sm:flex-row">
        {/* SVG Donut with Center Total */}
        <div className="relative h-48 w-48 shrink-0 sm:h-56 sm:w-56">
          <svg
            viewBox={`0 0 ${size} ${size}`}
            className="h-full w-full -rotate-90 transform overflow-visible"
            role="img"
            aria-label={`Donut chart of workforce distribution. Total ${total_headcount} employees.`}
          >
            {segments.map((seg) => {
              const strokeDasharray = `${(seg.percentage / 100) * circumference} ${circumference}`;
              const strokeDashoffset = -((accumulatedPercent / 100) * circumference);
              accumulatedPercent += seg.percentage;

              const isHighlighted = highlightedSeries === seg.id;
              const isOtherHighlighted = highlightedSeries && !isHighlighted;

              return (
                <circle
                  key={seg.id}
                  cx={size / 2}
                  cy={size / 2}
                  r={radius}
                  fill="transparent"
                  stroke={seg.color}
                  strokeWidth={isHighlighted ? strokeWidth + 4 : strokeWidth}
                  strokeDasharray={strokeDasharray}
                  strokeDashoffset={strokeDashoffset}
                  className="cursor-pointer transition-all duration-200"
                  style={{
                    opacity: isOtherHighlighted ? 0.35 : 1,
                  }}
                  onMouseEnter={() => setHighlightedSeries(seg.id)}
                  onMouseLeave={() => setHighlightedSeries(null)}
                />
              );
            })}
          </svg>

          {/* Centre Total Label */}
          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
            <span className="font-display text-2xl tabular-nums tracking-tight text-text-main sm:text-3xl">
              {total_headcount.toLocaleString()}
            </span>
            <span className="text-[11px] font-semibold uppercase tracking-wider text-text-muted">
              Total Headcount
            </span>
          </div>
        </div>

        {/* Direct Slices Breakdown Legend */}
        <div className="flex w-full max-w-xs flex-col gap-3 text-xs">
          {segments.map((seg) => {
            const isHighlighted = highlightedSeries === seg.id;
            return (
              <button
                key={seg.id}
                type="button"
                onMouseEnter={() => setHighlightedSeries(seg.id)}
                onMouseLeave={() => setHighlightedSeries(null)}
                onFocus={() => setHighlightedSeries(seg.id)}
                onBlur={() => setHighlightedSeries(null)}
                className={`flex w-full cursor-pointer items-center justify-between rounded-lg border p-2.5 text-left transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
                  isHighlighted
                    ? "shadow-xs border-primary bg-primary-soft"
                    : "border-border/60 hover:border-primary/40 bg-canvas/40"
                }`}
              >
                <div className="flex items-center gap-2.5">
                  <span
                    className="h-3 w-3 shrink-0 rounded-full border border-black/30"
                    style={{ backgroundColor: seg.color }}
                    aria-hidden="true"
                  />
                  <div>
                    <div className="font-semibold text-text-main">{seg.label}</div>
                    <div className="text-[10px] text-text-muted">
                      {seg.headcount.toLocaleString()} individuals
                    </div>
                  </div>
                </div>

                <div className="font-mono text-sm font-bold tabular-nums text-text-main">
                  {seg.percentage.toFixed(1)}%
                </div>
              </button>
            );
          })}
        </div>
      </div>
    </ChartCard>
  );
}
