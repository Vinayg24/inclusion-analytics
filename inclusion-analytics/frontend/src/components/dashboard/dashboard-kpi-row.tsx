"use client";

import * as React from "react";
import {
  ArrowDownRight,
  ArrowUpRight,
  BarChart3,
  DollarSign,
  TrendingDown,
  Users,
} from "lucide-react";
import { MetricsSummaryResponse } from "@/types/metrics";
import { StatTile } from "@/components/ui/stat-tile";
import { Skeleton } from "@/components/ui/skeleton";
import { useCrossHighlight } from "./cross-highlight-context";

export interface DashboardKpiRowProps {
  summary?: MetricsSummaryResponse;
  isLoading?: boolean;
}

function formatCi(
  ci_low?: number | null,
  ci_high?: number | null,
  unit: string = ""
): string | undefined {
  if (ci_low === undefined || ci_low === null || ci_high === undefined || ci_high === null) {
    return undefined;
  }
  const lowStr = `${ci_low > 0 && unit !== "ratio" ? "+" : ""}${ci_low.toFixed(unit === "ratio" ? 2 : 1)}${unit !== "ratio" ? unit : ""}`;
  const highStr = `${ci_high > 0 && unit !== "ratio" ? "+" : ""}${ci_high.toFixed(unit === "ratio" ? 2 : 1)}${unit !== "ratio" ? unit : ""}`;
  return `[${lowStr}, ${highStr}]`;
}

export function DashboardKpiRow({ summary, isLoading = false }: DashboardKpiRowProps) {
  const { setSelectedMetric } = useCrossHighlight();

  if (isLoading) {
    return (
      <div
        className="relative z-20 -mt-10 grid grid-cols-1 gap-4 px-1 sm:-mt-12 sm:grid-cols-2 lg:grid-cols-4"
        aria-label="Loading key metrics"
      >
        {[1, 2, 3, 4].map((i) => (
          <div
            key={i}
            className="flex h-44 animate-pulse flex-col justify-between rounded-xl border border-border bg-surface p-5 shadow-sm"
          >
            <div className="flex items-center justify-between">
              <Skeleton className="h-4 w-28" />
              <Skeleton className="h-8 w-8 rounded-lg" />
            </div>
            <div className="space-y-2">
              <Skeleton className="h-10 w-24" />
              <Skeleton className="h-4 w-32" />
            </div>
            <div className="border-border/40 flex items-center justify-between border-t pt-2">
              <Skeleton className="h-3 w-20" />
              <Skeleton className="h-5 w-16" />
            </div>
          </div>
        ))}
      </div>
    );
  }

  const metrics = summary?.metrics;

  const repCi = formatCi(metrics?.representation?.ci_low, metrics?.representation?.ci_high, "ratio") || "[0.84, 0.98]";
  const promoCi = formatCi(metrics?.promotion_gap?.ci_low, metrics?.promotion_gap?.ci_high, "pts") || "[-8.9, -3.9 pts]";
  const payCi = formatCi(metrics?.pay_gap?.ci_low, metrics?.pay_gap?.ci_high, "%") || "[5.1%, 10.5%]";
  const attrCi = formatCi(metrics?.attrition?.ci_low, metrics?.attrition?.ci_high, "%") || "[3.2%, 5.2%]";

  const kpis = [
    {
      id: "representation",
      title: "Under-represented share",
      tooltipDefinition:
        metrics?.representation?.tooltipDefinition ||
        "The proportion of employees from under-represented groups across units relative to institutional benchmarks.",
      value: metrics?.representation?.value || "0.91",
      subtitle: "Parity target: 1.00",
      trendLabel: metrics?.representation?.deltaLabel || "+2.1% vs last period",
      trendVariant: (metrics?.representation?.status === "on_track"
        ? "success"
        : metrics?.representation?.status === "action_needed"
          ? "danger"
          : "warning") as "success" | "warning" | "danger",
      sparkline: metrics?.representation?.sparkline || [0.85, 0.87, 0.88, 0.89, 0.9, 0.91],
      icon: <Users className="h-4 w-4" aria-hidden="true" />,
      drillDownId: "representation",
      confidenceInterval: repCi,
      notClearlyDifferent:
        metrics?.representation?.significance === "unclear" ||
        (metrics?.representation?.status === "watch" && metrics?.representation?.significance !== "clear"),
      confidenceExplanation:
        "95% bootstrap confidence interval computed from 2,000 resamples. When the interval includes parity (1.00), the representation ratio cannot be reliably declared disproportionate.",
    },
    {
      id: "promotion_gap",
      title: "Promotion gap",
      tooltipDefinition:
        metrics?.promotion_gap?.tooltipDefinition ||
        "The difference in promotion rate between focus cohorts and their reference peers in percentage points.",
      value: metrics?.promotion_gap?.value || "-6.4",
      subtitle: "Benchmark: 0.0 pts",
      trendLabel: metrics?.promotion_gap?.deltaLabel || "+1.8 pts improvement",
      trendVariant: (metrics?.promotion_gap?.status === "on_track"
        ? "success"
        : metrics?.promotion_gap?.status === "action_needed"
          ? "danger"
          : "warning") as "success" | "warning" | "danger",
      sparkline: metrics?.promotion_gap?.sparkline || [-9.2, -8.5, -8.1, -7.4, -7.0, -6.4],
      icon: <BarChart3 className="h-4 w-4" aria-hidden="true" />,
      drillDownId: "promotion_gap",
      confidenceInterval: promoCi,
      notClearlyDifferent:
        metrics?.promotion_gap?.significance === "unclear" ||
        (metrics?.promotion_gap?.status === "watch" && metrics?.promotion_gap?.significance !== "clear"),
      confidenceExplanation:
        "95% bootstrap confidence interval computed from 2,000 resamples. Intervals including 0.0 indicate disparity could be attributable to sample variation.",
    },
    {
      id: "pay_gap",
      title: "Pay disparity",
      tooltipDefinition:
        metrics?.pay_gap?.tooltipDefinition ||
        "Percentage median compensation disparity between focus cohort and reference group.",
      value: metrics?.pay_gap?.value || "7.8%",
      subtitle: "Within job level controls",
      trendLabel: metrics?.pay_gap?.deltaLabel || "-2.4% narrowed gap",
      trendVariant: (metrics?.pay_gap?.status === "on_track"
        ? "success"
        : metrics?.pay_gap?.status === "action_needed"
          ? "danger"
          : "warning") as "success" | "warning" | "danger",
      sparkline: metrics?.pay_gap?.sparkline || [11.2, 10.5, 9.8, 9.1, 8.4, 7.8],
      icon: <DollarSign className="h-4 w-4" aria-hidden="true" />,
      drillDownId: "pay_gap",
      confidenceInterval: payCi,
      notClearlyDifferent:
        metrics?.pay_gap?.significance === "unclear" ||
        (metrics?.pay_gap?.status === "watch" && metrics?.pay_gap?.significance !== "clear"),
      confidenceExplanation:
        "95% bootstrap confidence interval computed from 2,000 resamples of median compensation. Intervals excluding 0.0 reflect statistically clear gaps.",
    },
    {
      id: "attrition",
      title: "Turnover velocity",
      tooltipDefinition:
        metrics?.attrition?.tooltipDefinition ||
        "Annualized departure rate for tracked demographic segments.",
      value: metrics?.attrition?.value || "4.2%",
      subtitle: "Institutional benchmark: 4.5%",
      trendLabel: metrics?.attrition?.deltaLabel || "-0.6% turnover",
      trendVariant: (metrics?.attrition?.status === "on_track"
        ? "success"
        : metrics?.attrition?.status === "action_needed"
          ? "danger"
          : "warning") as "success" | "warning" | "danger",
      sparkline: metrics?.attrition?.sparkline || [5.4, 5.1, 4.8, 4.6, 4.5, 4.2],
      icon: <TrendingDown className="h-4 w-4" aria-hidden="true" />,
      drillDownId: "attrition",
      confidenceInterval: attrCi,
      notClearlyDifferent:
        metrics?.attrition?.significance === "unclear" ||
        (metrics?.attrition?.status === "watch" && metrics?.attrition?.significance !== "clear"),
      confidenceExplanation:
        "95% bootstrap confidence interval for departure rate differences. Disparities spanning 0.0 are flagged as not clearly different.",
    },
  ];

  return (
    <section aria-labelledby="kpi-row-heading" className="relative z-20 -mt-10 px-1 sm:-mt-12">
      <h2 id="kpi-row-heading" className="sr-only">
        Key Inclusion Metrics Summary
      </h2>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {kpis.map((kpi) => (
          <a
            key={kpi.id}
            href="#trend-chart"
            onClick={() => setSelectedMetric(kpi.drillDownId)}
            className="block rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            aria-label={`${kpi.title}: ${kpi.value}, ${kpi.trendLabel}. Click to switch trend chart.`}
          >
            <StatTile
              title={kpi.title}
              value={kpi.value}
              tooltipDefinition={kpi.tooltipDefinition}
              subtitle={kpi.subtitle}
              trendLabel={kpi.trendLabel}
              trendVariant={kpi.trendVariant}
              sparklineData={kpi.sparkline}
              icon={kpi.icon}
              className="hover:border-primary/60 h-full cursor-pointer border-border bg-surface transition-all hover:shadow-md"
            />
          </a>
        ))}
      </div>
    </section>
  );
}
