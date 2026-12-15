"use client";

import * as React from "react";
import Link from "next/link";
import { ArrowRight, BarChart3, Scale, ShieldAlert } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { BenchmarkCompareResponse } from "@/types/benchmark";

export interface BenchmarkCardProps {
  comparison: BenchmarkCompareResponse | null;
  isLoading?: boolean;
}

export function BenchmarkCard({ comparison, isLoading = false }: BenchmarkCardProps) {
  if (isLoading) {
    return (
      <div className="rounded-xl border border-border bg-card p-4 shadow-sm animate-pulse space-y-3">
        <div className="h-4 w-36 rounded bg-muted/60" />
        <div className="h-8 w-24 rounded bg-muted/40" />
        <div className="h-3 w-48 rounded bg-muted/30" />
      </div>
    );
  }

  if (!comparison) {
    return null;
  }

  const { tenant_status, tenant_pay_gap, percentile_band, benchmark_percentiles, benchmark_status } =
    comparison;

  const bandBadgeColor = {
    below_p10: "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/30",
    p10_to_p25: "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/30",
    p25_to_p50: "bg-blue-500/10 text-blue-700 dark:text-blue-300 border-blue-500/30",
    p50_to_p75: "bg-amber-500/10 text-amber-700 dark:text-amber-300 border-amber-500/30",
    p75_to_p90: "bg-amber-500/10 text-amber-700 dark:text-amber-300 border-amber-500/30",
    above_p90: "bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/30",
    suppressed: "bg-slate-500/10 text-slate-700 dark:text-slate-300 border-slate-500/30",
    insufficient_data: "bg-slate-500/10 text-slate-700 dark:text-slate-300 border-slate-500/30",
    unavailable: "bg-slate-500/10 text-slate-700 dark:text-slate-300 border-slate-500/30",
  }[percentile_band] || "bg-muted text-muted-foreground";

  const bandReadable = {
    below_p10: "Lowest 10% Disparity",
    p10_to_p25: "10th – 25th Percentile",
    p25_to_p50: "25th – 50th Percentile",
    p50_to_p75: "50th – 75th Percentile",
    p75_to_p90: "75th – 90th Percentile",
    above_p90: "Top 10% Widest Disparity",
    suppressed: "Privacy Suppressed",
    insufficient_data: "Insufficient Reference Data",
    unavailable: "Pay Gap Not Calculated",
  }[percentile_band] || percentile_band;

  return (
    <div className="flex flex-col justify-between rounded-xl border border-border bg-card p-4 shadow-sm hover:border-primary/40 transition-colors">
      <div className="space-y-2">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            <Scale className="h-4 w-4 text-primary" aria-hidden="true" />
            <span>UK National Benchmark</span>
          </div>
          <span
            className={`inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-semibold border ${bandBadgeColor}`}
          >
            {bandReadable}
          </span>
        </div>

        <div className="flex items-baseline gap-2">
          {tenant_status === "available" && tenant_pay_gap !== null ? (
            <>
              <span className="text-2xl font-extrabold tracking-tight text-foreground font-mono">
                {tenant_pay_gap.toFixed(1)}%
              </span>
              <span className="text-xs text-muted-foreground">
                vs {benchmark_percentiles ? `${benchmark_percentiles.p50.toFixed(1)}% UK median` : "UK reference"}
              </span>
            </>
          ) : (
            <span className="text-sm font-medium text-muted-foreground italic">
              {tenant_status === "suppressed" ? "Suppressed by privacy rules" : "No pay gap record available"}
            </span>
          )}
        </div>

        <p className="text-xs text-muted-foreground line-clamp-2">
          Compares your organization&apos;s median pay gap against official UK statutory employer distributions.
        </p>
      </div>

      <div className="mt-3 pt-3 border-t border-border/50">
        <Link
          href="/benchmarks"
          className="inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
        >
          <span>Explore full distribution & sectors</span>
          <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
        </Link>
      </div>
    </div>
  );
}

