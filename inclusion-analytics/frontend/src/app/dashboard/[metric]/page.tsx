"use client";

import * as React from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { notFound, useParams, useRouter, useSearchParams } from "next/navigation";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { useAuth } from "@/components/auth/auth-provider";
import { isMetricParam, METRIC_CONFIGS } from "@/lib/drilldown-config";
import { DRILLDOWN_STATS, RAW_BREAKDOWN_DATA } from "@/mocks/drilldown-fixtures";
import { DrilldownHeader } from "@/components/drilldown/drilldown-header";
import { DrilldownSummaryStrip } from "@/components/drilldown/drilldown-summary-strip";
import { DrilldownFilterBar } from "@/components/drilldown/drilldown-filter-bar";
import { DrilldownDetailPanel } from "@/components/drilldown/drilldown-detail-panel";
import { BreakdownTableRow, MetricParam } from "@/types/drilldown";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import {
  AlertTriangle,
  ArrowLeft,
  BarChart3,
  Grid,
  Layers,
  LineChart,
  Lock,
  ShieldAlert,
  Table as TableIcon,
} from "lucide-react";

// ── Lazy-Load Visualisations with Fixed-Height Skeletons for Zero CLS ──
const DrilldownBarChart = dynamic(
  () => import("@/components/drilldown/drilldown-bar-chart").then((mod) => mod.DrilldownBarChart),
  {
    ssr: false,
    loading: () => (
      <div className="shadow-xs h-[460px] animate-pulse rounded-xl border border-border bg-surface p-6">
        <Skeleton className="mb-4 h-6 w-48" />
        <Skeleton className="h-80 w-full rounded-lg" />
      </div>
    ),
  }
);

const DrilldownHeatmap = dynamic(
  () => import("@/components/drilldown/drilldown-heatmap").then((mod) => mod.DrilldownHeatmap),
  {
    ssr: false,
    loading: () => (
      <div className="shadow-xs h-[460px] animate-pulse rounded-xl border border-border bg-surface p-6">
        <Skeleton className="mb-4 h-6 w-48" />
        <Skeleton className="h-80 w-full rounded-lg" />
      </div>
    ),
  }
);

const DrilldownTrendChart = dynamic(
  () =>
    import("@/components/drilldown/drilldown-trend-chart").then((mod) => mod.DrilldownTrendChart),
  {
    ssr: false,
    loading: () => (
      <div className="shadow-xs h-[460px] animate-pulse rounded-xl border border-border bg-surface p-6">
        <Skeleton className="mb-4 h-6 w-48" />
        <Skeleton className="h-80 w-full rounded-lg" />
      </div>
    ),
  }
);

const DrilldownTable = dynamic(
  () => import("@/components/drilldown/drilldown-table").then((mod) => mod.DrilldownTable),
  {
    ssr: false,
    loading: () => (
      <div className="shadow-xs h-[460px] animate-pulse rounded-xl border border-border bg-surface p-6">
        <Skeleton className="mb-4 h-6 w-48" />
        <Skeleton className="h-80 w-full rounded-lg" />
      </div>
    ),
  }
);

const DrilldownCompareView = dynamic(
  () =>
    import("@/components/drilldown/drilldown-compare-view").then((mod) => mod.DrilldownCompareView),
  {
    ssr: false,
    loading: () => (
      <div className="shadow-xs h-[460px] animate-pulse rounded-xl border border-border bg-surface p-6">
        <Skeleton className="mb-4 h-6 w-48" />
        <Skeleton className="h-80 w-full rounded-lg" />
      </div>
    ),
  }
);

const PayGapDecompositionView = dynamic(
  () =>
    import("@/components/drilldown/pay-gap-decomposition-view").then(
      (mod) => mod.PayGapDecompositionView
    ),
  {
    ssr: false,
    loading: () => (
      <div className="shadow-xs h-[460px] animate-pulse rounded-xl border border-border bg-surface p-6">
        <Skeleton className="mb-4 h-6 w-48" />
        <Skeleton className="h-80 w-full rounded-lg" />
      </div>
    ),
  }
);

const HEATMAP_DEPTS = [
  "Engineering",
  "Sales",
  "Marketing",
  "Human Resources",
  "Finance",
  "Legal & Compliance",
];

const HEATMAP_GROUPS = ["Female", "Male", "Non-Binary", "Asian", "Black", "Hispanic", "White"];

const TREND_PERIODS = ["May", "Jun", "Jul", "Aug", "Sep", "Oct"];

const TREND_SERIES = [
  {
    id: "series-female",
    name: "Female",
    color: "#07518A",
    points: [0.85, 0.87, 0.88, 0.89, 0.9, 0.91],
  },
  {
    id: "series-asian",
    name: "Asian",
    color: "#1E7A3C",
    points: [1.1, 1.12, 1.14, 1.15, 1.17, 1.18],
  },
  {
    id: "series-black",
    name: "Black or African American",
    color: "#A14607",
    points: [0.55, 0.58, 0.59, 0.6, 0.61, 0.62],
  },
  {
    id: "series-hispanic",
    name: "Hispanic or Latino",
    color: "#B45309",
    points: [0.75, 0.77, 0.78, 0.8, 0.81, 0.82],
  },
];

function DrilldownPageContent() {
  const params = useParams();
  const searchParams = useSearchParams();
  const router = useRouter();
  const { user, isLoading: isAuthLoading } = useAuth();

  const metricParam = (params?.metric as string) || "";

  // 1. Validate Metric Param (404 for unknown)
  if (!isMetricParam(metricParam)) {
    notFound();
  }

  const metricKey = metricParam as MetricParam;
  const config = METRIC_CONFIGS[metricKey];

  // 2. Validate Authorization for Pay Gap (403 for unauthorized viewer)
  const canViewPayGap = user?.role === "admin" || Boolean(user?.permissions?.can_view_pay_gap);

  const isForbidden = metricKey === "pay-gap" && !isAuthLoading && !canViewPayGap;

  // 3. Tab and Filter State synced to URL
  const activeTab = searchParams.get("tab") || "chart";
  const isCompareMode = searchParams.get("compare") === "true";

  const selectedDepts = React.useMemo(() => {
    const raw = searchParams.get("dept");
    return raw ? raw.split(",").filter(Boolean) : [];
  }, [searchParams]);

  const selectedDimension = (searchParams.get("dim") || "gender") as
    "gender" | "ethnicity" | "intersectional";
  const selectedJobLevel = searchParams.get("level") || "All Levels";
  const selectedDateRange = searchParams.get("range") || "All Snapshots";

  // Active detail panel state
  const [selectedRow, setSelectedRow] = React.useState<BreakdownTableRow | null>(null);
  const [isDetailOpen, setIsDetailOpen] = React.useState(false);
  const [hoveredRowId, setHoveredRowId] = React.useState<string | null>(null);
  const [isPublicSurveyUnsupported, setIsPublicSurveyUnsupported] = React.useState(false);

  React.useEffect(() => {
    async function checkCapabilities() {
      if (metricKey === "promotion-gap" || metricKey === "attrition") {
        try {
          const res = await fetch("/api/datasets/profile");
          if (res.ok) {
            const profile = await res.json();
            if (profile?.data_provenance === "public_survey") {
              setIsPublicSurveyUnsupported(true);
            }
          }
        } catch {
          // Ignore network errors in demo/offline mode
        }
      }
    }
    checkCapabilities();
  }, [metricKey]);

  // Update URL search parameters
  const updateQuery = React.useCallback(
    (newParams: Record<string, string | null>) => {
      const sp = new URLSearchParams(searchParams.toString());
      Object.entries(newParams).forEach(([k, v]) => {
        if (v === null || v === "" || v === undefined) {
          sp.delete(k);
        } else {
          sp.set(k, v);
        }
      });
      router.replace(`/dashboard/${metricKey}?${sp.toString()}`, { scroll: false });
    },
    [searchParams, router, metricKey]
  );

  const handleTabChange = (tab: "chart" | "heatmap" | "trend" | "table" | "decomposition") => {
    updateQuery({ tab, compare: null });
  };

  const handleToggleCompare = () => {
    updateQuery({ compare: isCompareMode ? null : "true" });
  };

  // Data
  const rawRows = React.useMemo(() => RAW_BREAKDOWN_DATA[metricKey] || [], [metricKey]);
  const stats = DRILLDOWN_STATS[metricKey] || DRILLDOWN_STATS.representation;

  // Filter Rows
  const filteredRows = React.useMemo(() => {
    return rawRows.filter((r) => {
      if (selectedDepts.length > 0 && !selectedDepts.includes(r.department)) {
        return false;
      }
      if (selectedDimension && r.dimension !== selectedDimension) {
        // Keep rows for department matching or dimension
        if (r.dimension !== selectedDimension) return false;
      }
      if (selectedJobLevel !== "All Levels" && r.jobLevel && r.jobLevel !== selectedJobLevel) {
        return false;
      }
      return true;
    });
  }, [rawRows, selectedDepts, selectedDimension, selectedJobLevel]);

  // Heatmap data matrix
  const heatmapCells = React.useMemo(() => {
    const list: any[] = [];
    HEATMAP_DEPTS.forEach((dept) => {
      HEATMAP_GROUPS.forEach((grp) => {
        const isSupp =
          (dept === "Legal & Compliance" && grp === "Non-Binary") ||
          dept === "Executive Leadership";
        list.push({
          id: `${dept}-${grp}`,
          department: dept,
          group: grp,
          value: isSupp ? null : 0.88,
          formattedValue: isSupp ? "Hidden (< 5)" : "0.88",
          isSuppressed: isSupp,
          headcount: isSupp ? 3 : 45,
          status: isSupp ? "suppressed" : "watch",
        });
      });
    });
    return list;
  }, []);

  // Trend data series
  const trendPeriods = TREND_PERIODS;
  const trendSeries = TREND_SERIES;

  const handleOpenDetail = (row: BreakdownTableRow) => {
    setSelectedRow(row);
    setIsDetailOpen(true);
  };

  // 403 Forbidden Access State for Pay Gap
  if (isForbidden) {
    return (
      <div className="border-warning/40 mx-auto my-16 max-w-2xl space-y-5 rounded-2xl border bg-surface p-8 text-center shadow-md">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-warning-soft text-warning">
          <Lock className="h-7 w-7" aria-hidden="true" />
        </div>
        <div className="space-y-2">
          <span className="text-xs font-bold uppercase tracking-wider text-warning">
            Access Restricted &bull; HTTP 403 Forbidden
          </span>
          <h1 className="text-xl font-bold text-text-main md:text-2xl">
            Institutional Compensation Data Protected
          </h1>
          <p className="mx-auto max-w-lg text-xs leading-relaxed text-text-muted">
            You are signed in as a <strong className="text-text-main">Viewer</strong>. In accordance
            with institutional compliance policies and privacy protocols, institutional salary and
            compensation disparity analytics are restricted to Institutional Administrators and
            authorized compliance officers.
          </p>
        </div>
        <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
          <Link
            href="/dashboard"
            className="text-on-primary inline-flex min-h-[44px] items-center gap-2 rounded-lg bg-primary px-4 py-2 text-xs font-semibold transition-colors hover:bg-primary-hover"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Return to Overview Dashboard</span>
          </Link>
          <Link
            href="/dashboard/representation"
            className="inline-flex min-h-[44px] items-center gap-2 rounded-lg border border-border bg-canvas px-4 py-2 text-xs font-semibold text-text-main transition-colors hover:bg-primary-soft"
          >
            <span>Explore Representation Ratio</span>
          </Link>
        </div>
      </div>
    );
  }

  // Not Supported State for Public Survey Benchmarks (cross-sectional data lacks longitudinal events)
  if (isPublicSurveyUnsupported) {
    return (
      <div className="mx-auto my-16 max-w-2xl space-y-5 rounded-2xl border border-border bg-surface p-8 text-center shadow-md">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-muted text-text-muted">
          <ShieldAlert className="h-7 w-7 text-muted-foreground" aria-hidden="true" />
        </div>
        <div className="space-y-2">
          <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
            Capability Gating &bull; Public Survey Benchmark
          </span>
          <h1 className="text-xl font-bold text-text-main md:text-2xl">
            Not Supported by This Data
          </h1>
          <p className="mx-auto max-w-lg text-xs leading-relaxed text-text-muted">
            The {config.title} metric is disabled for public cross-sectional survey benchmark datasets.
            Public surveys capture respondents at a single moment in time and do not track longitudinal career
            trajectories, promotion cycles, or verified enterprise departure events.
          </p>
        </div>
        <div className="flex flex-wrap justify-center gap-3 pt-2">
          <Link
            href="/dashboard/representation"
            className="inline-flex min-h-[44px] items-center gap-2 rounded-lg border border-border bg-canvas px-4 py-2 text-xs font-semibold text-text-main transition-colors hover:bg-primary-soft"
          >
            <span>Explore Representation Ratio</span>
          </Link>
          <Link
            href="/benchmarks"
            className="inline-flex min-h-[44px] items-center gap-2 rounded-lg bg-primary px-4 py-2 text-xs font-semibold text-primary-foreground transition-colors hover:bg-primary/90"
          >
            <span>Explore UK Reference Benchmarks</span>
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto flex max-w-7xl flex-col gap-6 pb-16 transition-colors">
      {/* 1. Metric Header and Collapsible Worked Example */}
      <DrilldownHeader config={config} />

      {/* 2. Top Summary Strip with 3 Mini Stat Tiles */}
      <DrilldownSummaryStrip
        stats={stats}
        onFilterClick={(type, val) => {
          if (type === "widest" && val) {
            updateQuery({ dept: val });
          } else if (type === "improved" && val) {
            updateQuery({ dept: val });
          } else if (type === "privacy") {
            updateQuery({ dept: "Legal & Compliance,Executive Leadership" });
          }
        }}
        activeFilter={selectedDepts.length === 1 ? selectedDepts[0] : null}
      />

      {/* 3. Interactive Filters Bar */}
      <DrilldownFilterBar
        selectedDepartments={selectedDepts}
        onDepartmentChange={(depts) => updateQuery({ dept: depts.length ? depts.join(",") : null })}
        selectedDimension={selectedDimension}
        onDimensionChange={(dim) => updateQuery({ dim })}
        selectedJobLevel={selectedJobLevel}
        onJobLevelChange={(lvl) => updateQuery({ level: lvl === "All Levels" ? null : lvl })}
        selectedDateRange={selectedDateRange}
        onDateRangeChange={(range) =>
          updateQuery({ range: range === "All Snapshots" ? null : range })
        }
        onClearFilters={() => updateQuery({ dept: null, dim: "gender", level: null, range: null })}
        resultCount={filteredRows.length}
        totalCount={rawRows.length}
      />

      {/* 4. Tab Navigation and Compare Mode Toggle */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-1">
        {/* Visualisation Tabs */}
        <div
          role="tablist"
          aria-label="Visualisation Views"
          className="flex items-center gap-1 rounded-xl border border-border bg-canvas p-1"
        >
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "chart" && !isCompareMode}
            onClick={() => handleTabChange("chart")}
            className={`inline-flex min-h-[40px] items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
              activeTab === "chart" && !isCompareMode
                ? "text-on-primary shadow-xs bg-primary"
                : "text-text-muted hover:text-text-main"
            }`}
          >
            <BarChart3 className="h-4 w-4" aria-hidden="true" />
            <span>Chart View</span>
          </button>

          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "heatmap" && !isCompareMode}
            onClick={() => handleTabChange("heatmap")}
            className={`inline-flex min-h-[40px] items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
              activeTab === "heatmap" && !isCompareMode
                ? "text-on-primary shadow-xs bg-primary"
                : "text-text-muted hover:text-text-main"
            }`}
          >
            <Grid className="h-4 w-4" aria-hidden="true" />
            <span>Disparity Heatmap</span>
          </button>

          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "trend" && !isCompareMode}
            onClick={() => handleTabChange("trend")}
            className={`inline-flex min-h-[40px] items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
              activeTab === "trend" && !isCompareMode
                ? "text-on-primary shadow-xs bg-primary"
                : "text-text-muted hover:text-text-main"
            }`}
          >
            <LineChart className="h-4 w-4" aria-hidden="true" />
            <span>Longitudinal Trend</span>
          </button>

          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "table" && !isCompareMode}
            onClick={() => handleTabChange("table")}
            className={`inline-flex min-h-[40px] items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
              activeTab === "table" && !isCompareMode
                ? "text-on-primary shadow-xs bg-primary"
                : "text-text-muted hover:text-text-main"
            }`}
          >
            <TableIcon className="h-4 w-4" aria-hidden="true" />
            <span>Breakdown Table</span>
          </button>

          {metricKey === "pay-gap" && (
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === "decomposition" && !isCompareMode}
              onClick={() => handleTabChange("decomposition")}
              className={`inline-flex min-h-[40px] items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
                activeTab === "decomposition" && !isCompareMode
                  ? "text-on-primary shadow-xs bg-primary"
                  : "text-text-muted hover:text-text-main"
              }`}
            >
              <Layers className="h-4 w-4" aria-hidden="true" />
              <span>Why is there a gap?</span>
            </button>
          )}
        </div>

        {/* Compare Mode Toggle */}
        <button
          type="button"
          aria-pressed={isCompareMode}
          onClick={handleToggleCompare}
          className={`inline-flex min-h-[40px] items-center gap-2 rounded-xl border px-3.5 py-2 text-xs font-semibold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
            isCompareMode
              ? "shadow-xs border-primary bg-primary-soft text-primary ring-1 ring-primary"
              : "hover:border-primary/40 border-border bg-surface text-text-muted hover:text-text-main"
          }`}
        >
          <span>Compare Mode</span>
          <span
            className={`h-2 w-2 rounded-full ${
              isCompareMode ? "animate-pulse bg-primary" : "bg-text-muted/40"
            }`}
          />
        </button>
      </div>

      {/* 5. Active Visualisation Panel */}
      <section aria-label="Visualisation Workspace">
        {isCompareMode ? (
          <DrilldownCompareView
            rows={filteredRows}
            config={config}
            onSelectRow={handleOpenDetail}
          />
        ) : activeTab === "decomposition" && metricKey === "pay-gap" ? (
          <PayGapDecompositionView
            dimension={selectedDimension === "ethnicity" ? "ethnicity" : "gender"}
          />
        ) : activeTab === "chart" ? (
          <DrilldownBarChart
            rows={filteredRows}
            config={config}
            onSelectRow={handleOpenDetail}
            onSwitchToTableTab={() => handleTabChange("table")}
          />
        ) : activeTab === "heatmap" ? (
          <DrilldownHeatmap
            config={config}
            departments={HEATMAP_DEPTS}
            groups={HEATMAP_GROUPS}
            cells={heatmapCells}
            onSelectCell={(c) => {
              const matchedRow = filteredRows.find(
                (r) => r.department === c.department && r.group === c.group
              );
              if (matchedRow) handleOpenDetail(matchedRow);
            }}
          />
        ) : activeTab === "trend" ? (
          <DrilldownTrendChart config={config} periods={trendPeriods} seriesList={trendSeries} />
        ) : (
          <DrilldownTable
            rows={filteredRows}
            config={config}
            isAdmin={user?.role === "admin"}
            onSelectRow={handleOpenDetail}
            hoveredRowId={hoveredRowId}
            onHoverRow={setHoveredRowId}
          />
        )}
      </section>

      {/* 6. Side Drawer Detail Panel with Focus Trap & Escape Key Listener */}
      <DrilldownDetailPanel
        row={selectedRow}
        config={config}
        isOpen={isDetailOpen}
        onClose={() => setIsDetailOpen(false)}
      />
    </div>
  );
}

export default function DrilldownPage() {
  return (
    <ProtectedRoute>
      <AppShell
        breadcrumbs={[
          { label: "Home", href: "/dashboard" },
          { label: "Overview", href: "/dashboard" },
          { label: "Analytics Drilldown" },
        ]}
      >
        <React.Suspense fallback={<div className="h-96 animate-pulse rounded-xl bg-surface" />}>
          <DrilldownPageContent />
        </React.Suspense>
      </AppShell>
    </ProtectedRoute>
  );
}
