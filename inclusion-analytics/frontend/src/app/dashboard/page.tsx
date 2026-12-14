"use client";

import * as React from "react";
import dynamic from "next/dynamic";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { useAuth } from "@/components/auth/auth-provider";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { AlertCircle, RefreshCw } from "lucide-react";
import {
  useMetricsSummary,
  useMetricsTrend,
  useMetricsInsights,
  useMetricsHeatmap,
  useMetricsComposition,
} from "@/hooks/use-metrics";
import { MetricType } from "@/types/metrics";
import { CrossHighlightProvider } from "@/components/dashboard/cross-highlight-context";
import { OnboardingBanner } from "@/components/dashboard/onboarding-banner";
import { DashboardHero } from "@/components/dashboard/dashboard-hero";
import { DashboardKpiRow } from "@/components/dashboard/dashboard-kpi-row";
import { DashboardFilterBar } from "@/components/dashboard/dashboard-filter-bar";
import { GapsInsightList } from "@/components/dashboard/gaps-insight-list";
import { DepartmentTable } from "@/components/dashboard/department-table";
import { DataProtectionStrip } from "@/components/dashboard/data-protection-strip";
import { NeedsAttentionWidget } from "@/components/dashboard/needs-attention-widget";
import { BenchmarkCard } from "@/components/benchmarks/benchmark-card";
import { useBenchmarkCompare } from "@/hooks/use-benchmark";
import { useAlertsSummary } from "@/hooks/use-alerts";

// ── Lazy-Load SVG Charts with Fixed-Height Skeletons for Zero CLS ──
const TrendChart = dynamic(
  () => import("@/components/dashboard/trend-chart").then((mod) => mod.TrendChart),
  {
    ssr: false,
    loading: () => (
      <div className="h-[420px] animate-pulse rounded-xl border border-border bg-surface p-6">
        <Skeleton className="mb-4 h-6 w-48" />
        <Skeleton className="h-72 w-full rounded-lg" />
      </div>
    ),
  }
);

const DivergingBarChart = dynamic(
  () => import("@/components/dashboard/diverging-bar-chart").then((mod) => mod.DivergingBarChart),
  {
    ssr: false,
    loading: () => (
      <div className="h-[380px] animate-pulse rounded-xl border border-border bg-surface p-6">
        <Skeleton className="mb-4 h-6 w-44" />
        <Skeleton className="h-64 w-full rounded-lg" />
      </div>
    ),
  }
);

const DepartmentHeatmap = dynamic(
  () => import("@/components/dashboard/department-heatmap").then((mod) => mod.DepartmentHeatmap),
  {
    ssr: false,
    loading: () => (
      <div className="h-[440px] animate-pulse rounded-xl border border-border bg-surface p-6">
        <Skeleton className="mb-4 h-6 w-60" />
        <Skeleton className="h-80 w-full rounded-lg" />
      </div>
    ),
  }
);

const WorkforceCompositionChart = dynamic(
  () =>
    import("@/components/dashboard/workforce-composition-chart").then(
      (mod) => mod.WorkforceCompositionChart
    ),
  {
    ssr: false,
    loading: () => (
      <div className="h-[380px] animate-pulse rounded-xl border border-border bg-surface p-6">
        <Skeleton className="mb-4 h-6 w-48" />
        <Skeleton className="h-64 w-full rounded-lg" />
      </div>
    ),
  }
);

function DashboardContent() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const { summary: alertsSummary } = useAlertsSummary();
  const { comparison: benchmarkComp, isLoading: isBenchmarkLoading } = useBenchmarkCompare();

  const [currentMetric, setCurrentMetric] = React.useState<MetricType>("representation");
  const [compositionDim, setCompositionDim] = React.useState<"gender" | "ethnicity">("gender");

  // Parallel data fetching with TanStack Query
  const {
    data: summaryData,
    isLoading: isSummaryLoading,
    isError: isSummaryError,
    refetch: refetchSummary,
    isFetching: isSummaryFetching,
  } = useMetricsSummary();

  const {
    data: trendData,
    isLoading: isTrendLoading,
    refetch: refetchTrend,
  } = useMetricsTrend(currentMetric);

  const {
    data: insightsData,
    isLoading: isInsightsLoading,
    refetch: refetchInsights,
  } = useMetricsInsights();

  const {
    data: heatmapData,
    isLoading: isHeatmapLoading,
    refetch: refetchHeatmap,
  } = useMetricsHeatmap();

  const {
    data: compositionData,
    isLoading: isCompositionLoading,
    refetch: refetchComposition,
  } = useMetricsComposition(compositionDim);

  const handleRefreshAll = () => {
    refetchSummary();
    refetchTrend();
    refetchInsights();
    refetchHeatmap();
    refetchComposition();
  };

  // Error State with Retry
  if (isSummaryError) {
    return (
      <div className="border-danger/40 mx-auto my-16 max-w-xl space-y-4 rounded-2xl border bg-surface p-8 text-center shadow-md">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-danger-soft text-danger">
          <AlertCircle className="h-6 w-6" aria-hidden="true" />
        </div>
        <div className="space-y-1">
          <h2 className="text-lg font-bold text-text-main">Failed to load inclusion metrics</h2>
          <p className="text-xs text-text-muted">
            The analytics service was temporarily unreachable. Please check your network connection
            and retry.
          </p>
        </div>
        <Button
          variant="primary"
          size="sm"
          onClick={handleRefreshAll}
          leftIcon={<RefreshCw className="h-4 w-4" />}
        >
          Retry Loading
        </Button>
      </div>
    );
  }

  return (
    <div className="mx-auto flex max-w-7xl flex-col gap-6 pb-12 transition-colors">
      {/* ── G. Compact Onboarding Banner (Admin Only, Dismissible) ── */}
      <OnboardingBanner isAdmin={isAdmin} hasUploadedData={true} />

      {/* ── A. Executive Hero Band (Poster Mode Display Banner) ── */}
      <DashboardHero
        summary={summaryData}
        isAdmin={isAdmin}
        onRefresh={handleRefreshAll}
        isRefreshing={isSummaryFetching}
        openAlertsCount={alertsSummary?.total_open}
      />

      {/* ── B. KPI Row (4 Cards Overlapping Hero by ~40px) ── */}
      <DashboardKpiRow summary={summaryData} isLoading={isSummaryLoading} />

      {/* ── C. Sticky Filter Bar (Synced to URL, Removable Chips) ── */}
      <DashboardFilterBar
        totalEmployees={summaryData?.total_headcount || 1500}
        facultiesCount={6}
      />

      {/* ── D. Main Analytics (12-Col Grid: 8 Cols Trend, 4 Cols Needs Attention & Gaps List) ── */}
      <section
        aria-label="Core Analytical Visualizations"
        className="grid grid-cols-1 gap-6 lg:grid-cols-12"
      >
        <div className="flex flex-col lg:col-span-8">
          <TrendChart
            trendData={trendData}
            isLoading={isTrendLoading}
            onMetricChange={(m) => setCurrentMetric(m)}
          />
        </div>

        <div className="flex flex-col gap-6 lg:col-span-4">
          <NeedsAttentionWidget />
          <BenchmarkCard comparison={benchmarkComp} isLoading={isBenchmarkLoading} />
          <GapsInsightList insightsData={insightsData} isLoading={isInsightsLoading} />
        </div>
      </section>

      {/* ── E. Second Analytical Row (Diverging Bars & Workforce Donut) ── */}
      <section
        aria-label="Comparative Demographics and Gaps"
        className="grid grid-cols-1 gap-6 lg:grid-cols-12"
      >
        <div className="flex flex-col lg:col-span-6">
          <DivergingBarChart />
        </div>

        <div className="flex flex-col lg:col-span-6">
          <WorkforceCompositionChart
            compositionData={compositionData}
            isLoading={isCompositionLoading}
            onDimensionChange={(dim) => setCompositionDim(dim)}
          />
        </div>
      </section>

      {/* ── E. Heatmap Grid (Department x Group Disparity Matrix) ── */}
      <section aria-label="Department Disparity Matrix">
        <DepartmentHeatmap heatmapData={heatmapData} isLoading={isHeatmapLoading} />
      </section>

      {/* ── F. Department Breakdown Table (Compact, Privacy Protected) ── */}
      <section aria-label="Departmental Breakdown Audit">
        <DepartmentTable />
      </section>

      {/* ── H. Data Protection Privacy Strip (k >= 5 Protection Notice) ── */}
      <DataProtectionStrip suppressedCount={summaryData?.suppressed_count || 2} />
    </div>
  );
}

export default function DashboardPage() {
  return (
    <ProtectedRoute>
      <AppShell breadcrumbs={[{ label: "Home", href: "/dashboard" }, { label: "Overview" }]}>
        <CrossHighlightProvider>
          <DashboardContent />
        </CrossHighlightProvider>
      </AppShell>
    </ProtectedRoute>
  );
}
