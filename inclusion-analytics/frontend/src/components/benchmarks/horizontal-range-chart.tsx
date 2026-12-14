"use client";

import * as React from "react";
import { Table, BarChart2, Info } from "lucide-react";
import { BenchmarkPercentiles } from "@/types/benchmark";
import { Button } from "@/components/ui/button";

export interface HorizontalRangeChartProps {
  percentiles: BenchmarkPercentiles;
  tenantValue: number | null;
  tenantStatus: "available" | "suppressed" | "unavailable";
  percentileBand: string;
  measureLabel?: string;
  sectorLabel?: string;
  year?: number;
  nEmployers?: number;
}

export function HorizontalRangeChart({
  percentiles,
  tenantValue,
  tenantStatus,
  percentileBand,
  measureLabel = "Median",
  sectorLabel,
  year = 2024,
  nEmployers,
}: HorizontalRangeChartProps) {
  const [showTable, setShowTable] = React.useState(false);

  // Compute visual bounds: ensure chart scale covers min(p10, tenantValue, 0) to max(p90, tenantValue) with padding
  const { p10, p25, p50, p75, p90 } = percentiles;
  const valuesToScale = [p10, p25, p50, p75, p90, 0];
  if (tenantValue !== null && tenantStatus === "available") {
    valuesToScale.push(tenantValue);
  }

  const rawMin = Math.min(...valuesToScale);
  const rawMax = Math.max(...valuesToScale);
  const padding = Math.max(5, (rawMax - rawMin) * 0.1);
  const scaleMin = Math.floor(rawMin - padding);
  const scaleMax = Math.ceil(rawMax + padding);
  const range = scaleMax - scaleMin || 1;

  const toPercent = (val: number) => {
    const clamped = Math.max(scaleMin, Math.min(scaleMax, val));
    return ((clamped - scaleMin) / range) * 100;
  };

  const p10Pos = toPercent(p10);
  const p25Pos = toPercent(p25);
  const p50Pos = toPercent(p50);
  const p75Pos = toPercent(p75);
  const p90Pos = toPercent(p90);
  const zeroPos = toPercent(0);
  const tenantPos = tenantValue !== null ? toPercent(tenantValue) : null;

  // Accessible summary for role="img" aria-label
  const bandReadable = {
    below_p10: "in the lowest 10% (below p10)",
    p10_to_p25: "between the 10th and 25th percentiles (lower quartile)",
    p25_to_p50: "between the 25th percentile and national median (p25 to p50)",
    p50_to_p75: "between the national median and 75th percentile (p50 to p75)",
    p75_to_p90: "between the 75th and 90th percentiles (upper quartile)",
    above_p90: "in the top 10% widest pay gaps (above p90)",
    suppressed: "suppressed for statistical privacy",
  }[percentileBand] || percentileBand;

  const ariaDescription = `UK Gender Pay Gap ${measureLabel} Distribution (${year}${
    sectorLabel ? `, ${sectorLabel}` : ""
  }): 10th percentile is ${p10.toFixed(1)}%, 25th percentile is ${p25.toFixed(
    1
  )}%, median is ${p50.toFixed(1)}%, 75th percentile is ${p75.toFixed(
    1
  )}%, 90th percentile is ${p90.toFixed(1)}%. Sample size: ${
    nEmployers ?? "multiple"
  } employers. ${
    tenantStatus === "available" && tenantValue !== null
      ? `Your institution's ${measureLabel.toLowerCase()} pay gap of ${tenantValue.toFixed(
          1
        )}% places ${bandReadable}.`
      : `Your institution's pay gap is ${tenantStatus}.`
  }`;

  return (
    <div className="w-full space-y-4 rounded-xl border border-border bg-card p-5 text-card-foreground shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/60 pb-3">
        <div>
          <h2 className="text-base font-semibold tracking-tight text-foreground">
            Reference Distribution ({measureLabel} Hourly Gap)
          </h2>
          <p className="text-xs text-muted-foreground">
            Reporting Year {year} {sectorLabel ? `• ${sectorLabel}` : ""}
            {nEmployers ? ` • ${nEmployers.toLocaleString()} employers` : ""}
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => setShowTable(!showTable)}
          className="flex items-center gap-1.5 text-xs font-medium"
          aria-expanded={showTable}
        >
          {showTable ? (
            <>
              <BarChart2 className="h-3.5 w-3.5" aria-hidden="true" />
              <span>View chart</span>
            </>
          ) : (
            <>
              <Table className="h-3.5 w-3.5" aria-hidden="true" />
              <span>View as table</span>
            </>
          )}
        </Button>
      </div>

      {!showTable ? (
        <div
          role="img"
          aria-label={ariaDescription}
          tabIndex={0}
          className="relative pt-8 pb-10 outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 rounded"
        >
          {/* ── Zero Parity Line ── */}
          {scaleMin <= 0 && 0 <= scaleMax && (
            <div
              className="absolute top-4 bottom-2 z-0 flex flex-col items-center"
              style={{ left: `${zeroPos}%` }}
            >
              <span className="text-[10px] font-semibold tracking-wider text-muted-foreground/80 uppercase">
                0% Parity
              </span>
              <div className="h-full w-px border-l border-dashed border-muted-foreground/40" />
            </div>
          )}

          {/* ── Track Bar (p10 to p90 band) ── */}
          <div className="relative my-8 h-8 w-full rounded-full bg-muted/40 shadow-inner">
            {/* p10 to p90 Outer Band */}
            <div
              className="absolute top-2 h-4 rounded bg-primary/20 transition-all dark:bg-primary/30"
              style={{
                left: `${p10Pos}%`,
                width: `${Math.max(2, p90Pos - p10Pos)}%`,
              }}
              title={`10th to 90th percentile: ${p10.toFixed(1)}% to ${p90.toFixed(1)}%`}
            />

            {/* p25 to p75 Interquartile Range (IQR) Box */}
            <div
              className="absolute top-1 h-6 rounded-md border border-primary/40 bg-primary/35 shadow-sm transition-all dark:bg-primary/50"
              style={{
                left: `${p25Pos}%`,
                width: `${Math.max(2, p75Pos - p25Pos)}%`,
              }}
              title={`Interquartile Range (p25 - p75): ${p25.toFixed(1)}% to ${p75.toFixed(1)}%`}
            />

            {/* Median Marker (p50) */}
            <div
              className="absolute -top-1 bottom-0 z-10 flex flex-col items-center"
              style={{ left: `${p50Pos}%` }}
              title={`Median (p50): ${p50.toFixed(1)}%`}
            >
              <div className="h-10 w-1 rounded bg-[#07518A] shadow dark:bg-[#F5E500]" />
              <span className="mt-1 text-[11px] font-bold text-foreground">
                {p50.toFixed(1)}%
              </span>
              <span className="text-[9px] text-muted-foreground">Median</span>
            </div>

            {/* Institution Marker (if available) */}
            {tenantStatus === "available" && tenantPos !== null && tenantValue !== null && (
              <div
                className="absolute -top-9 z-20 flex -translate-x-1/2 flex-col items-center"
                style={{ left: `${tenantPos}%` }}
              >
                <div className="flex items-center gap-1 rounded-full border border-amber-600 bg-amber-500 px-2 py-0.5 text-[11px] font-extrabold text-white shadow-md dark:border-amber-400 dark:bg-amber-600">
                  <span>Your Org: {tenantValue.toFixed(1)}%</span>
                </div>
                <div className="h-3 w-0.5 bg-amber-600 dark:bg-amber-400" />
                <div className="h-2 w-2 rounded-full border-2 border-white bg-amber-600 dark:border-slate-900 dark:bg-amber-400" />
              </div>
            )}
          </div>

          {/* ── Key Percentiles Footer Legend ── */}
          <div className="mt-6 flex flex-wrap items-center justify-between text-xs text-muted-foreground">
            <div className="flex flex-col items-start">
              <span className="font-medium text-foreground">p10</span>
              <span>{p10.toFixed(1)}%</span>
            </div>
            <div className="flex flex-col items-center">
              <span className="font-medium text-foreground">p25</span>
              <span>{p25.toFixed(1)}%</span>
            </div>
            <div className="flex flex-col items-center">
              <span className="font-medium text-foreground">Median</span>
              <span className="font-bold text-foreground">{p50.toFixed(1)}%</span>
            </div>
            <div className="flex flex-col items-center">
              <span className="font-medium text-foreground">p75</span>
              <span>{p75.toFixed(1)}%</span>
            </div>
            <div className="flex flex-col items-end">
              <span className="font-medium text-foreground">p90</span>
              <span>{p90.toFixed(1)}%</span>
            </div>
          </div>
        </div>
      ) : (
        /* ── Accessible Alternative Table ── */
        <div className="overflow-x-auto py-2">
          <table className="w-full text-left text-xs">
            <caption className="sr-only">{ariaDescription}</caption>
            <thead>
              <tr className="border-b border-border bg-muted/30">
                <th className="py-2.5 px-3 font-semibold text-foreground">Metric / Percentile</th>
                <th className="py-2.5 px-3 font-semibold text-foreground">Value (%)</th>
                <th className="py-2.5 px-3 font-semibold text-foreground">Description</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/60">
              <tr>
                <td className="py-2 px-3 font-medium">10th Percentile (p10)</td>
                <td className="py-2 px-3 font-mono">{p10.toFixed(1)}%</td>
                <td className="py-2 px-3 text-muted-foreground">10% of employers have a smaller or more negative gap</td>
              </tr>
              <tr>
                <td className="py-2 px-3 font-medium">Lower Quartile (p25)</td>
                <td className="py-2 px-3 font-mono">{p25.toFixed(1)}%</td>
                <td className="py-2 px-3 text-muted-foreground">25% of employers fall below this mark</td>
              </tr>
              <tr className="bg-primary/5 font-semibold dark:bg-primary/10">
                <td className="py-2 px-3">National Median (p50)</td>
                <td className="py-2 px-3 font-mono">{p50.toFixed(1)}%</td>
                <td className="py-2 px-3 text-muted-foreground">Central tendency across all reporting organizations</td>
              </tr>
              <tr>
                <td className="py-2 px-3 font-medium">Upper Quartile (p75)</td>
                <td className="py-2 px-3 font-mono">{p75.toFixed(1)}%</td>
                <td className="py-2 px-3 text-muted-foreground">75% of employers fall below this threshold</td>
              </tr>
              <tr>
                <td className="py-2 px-3 font-medium">90th Percentile (p90)</td>
                <td className="py-2 px-3 font-mono">{p90.toFixed(1)}%</td>
                <td className="py-2 px-3 text-muted-foreground">Top 10% highest disparities</td>
              </tr>
              {tenantStatus === "available" && tenantValue !== null && (
                <tr className="bg-amber-500/10 font-bold text-amber-900 dark:bg-amber-500/20 dark:text-amber-200">
                  <td className="py-2 px-3">Your Institution</td>
                  <td className="py-2 px-3 font-mono">{tenantValue.toFixed(1)}%</td>
                  <td className="py-2 px-3 font-normal">Places {bandReadable} in benchmark reference cohort</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* ── Legend ── */}
      <div className="flex flex-wrap items-center gap-4 pt-3 border-t border-border/50 text-[11px] text-muted-foreground">
        <div className="flex items-center gap-1.5">
          <div className="h-2.5 w-6 rounded bg-primary/25 border border-primary/40" />
          <span>Interquartile Range (p25 – p75)</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="h-2.5 w-6 rounded bg-muted/60" />
          <span>Outer Range (p10 – p90)</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="h-3 w-1 bg-[#07518A] dark:bg-[#F5E500]" />
          <span>National Median</span>
        </div>
        {tenantStatus === "available" && (
          <div className="flex items-center gap-1.5">
            <div className="h-2.5 w-2.5 rounded-full bg-amber-500" />
            <span className="font-medium text-foreground">Your Organization</span>
          </div>
        )}
      </div>
    </div>
  );
}
