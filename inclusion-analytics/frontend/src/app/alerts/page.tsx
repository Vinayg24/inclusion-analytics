"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter, useSearchParams, usePathname } from "next/navigation";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { useAuth } from "@/components/auth/auth-provider";
import { useAlertsList, useAlertsSummary } from "@/hooks/use-alerts";
import { AlertCard } from "@/components/alerts/alert-card";
import { AlertDetailPanel } from "@/components/alerts/alert-detail-panel";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorBoundary } from "@/components/feedback/error-boundary";
import { AlertItem, AlertSeverity, AlertStatus, AlertType } from "@/types/alerts";
import {
  ShieldAlert,
  AlertTriangle,
  Eye,
  CheckCircle2,
  Sliders,
  Filter,
  X,
  ChevronLeft,
  ChevronRight,
  ShieldCheck,
  RefreshCw,
  Info,
  WifiOff,
  Download,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { ExportModal } from "@/components/export/export-modal";

const ALERT_TYPES: { value: AlertType | "all"; label: string }[] = [
  { value: "all", label: "All Rule Types" },
  { value: "promotion_gap", label: "Promotion Velocity Gap" },
  { value: "pay_gap", label: "Compensation Disparity" },
  { value: "representation_low", label: "Under-representation" },
  { value: "attrition_concentration", label: "Turnover Concentration" },
  { value: "attrition_spike", label: "Attrition Spike" },
  { value: "fairness_drift", label: "Algorithmic Fairness Drift" },
  { value: "data_quality", label: "Data Quality & Missingness" },
];

const DEPARTMENTS = [
  "All Departments",
  "Engineering",
  "Sales",
  "Operations",
  "Research",
  "Design",
  "Human Resources",
  "Legal",
];

function AlertsContent() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";

  // URL-synced filter states
  const statusParam = (searchParams.get("status") as AlertStatus) || undefined;
  const severityParam = (searchParams.get("severity") as AlertSeverity) || undefined;
  const typeParam = (searchParams.get("type") as AlertType) || undefined;
  const deptParam = searchParams.get("department") || undefined;
  const pageParam = parseInt(searchParams.get("page") || "1", 10);
  const selectedAlertId = searchParams.get("alertId") || null;

  // Online / Offline detection
  const [isOnline, setIsOnline] = React.useState(true);
  const [showExportModal, setShowExportModal] = React.useState(false);
  React.useEffect(() => {
    setIsOnline(navigator.onLine);
    const handleOnline = () => setIsOnline(true);
    const handleOffline = () => setIsOnline(false);
    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);
    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, []);

  // Live Summary Counts for tiles
  const { summary, isLoading: isSummaryLoading, refetch: refetchSummary } = useAlertsSummary();

  // Filtered Alert List
  const {
    data: listData,
    isLoading: isListLoading,
    isFetching: isListFetching,
    error: listError,
    refetch: refetchList,
  } = useAlertsList({
    status: statusParam,
    severity: severityParam,
    type: typeParam,
    department: deptParam,
    page: pageParam,
    page_size: 15,
  });

  // Update URL helper
  const updateQuery = React.useCallback(
    (updates: Record<string, string | null>) => {
      const sp = new URLSearchParams(searchParams.toString());
      Object.entries(updates).forEach(([key, val]) => {
        if (val === null || val === "" || val === "all") {
          sp.delete(key);
        } else {
          sp.set(key, val);
        }
      });
      // Reset page to 1 on filter changes unless changing page itself
      if (!("page" in updates)) {
        sp.delete("page");
      }
      router.push(`${pathname}?${sp.toString()}`);
    },
    [pathname, router, searchParams]
  );

  const handleTileClick = (statusFilter?: string, severityFilter?: string) => {
    updateQuery({
      status: statusFilter || null,
      severity: severityFilter || null,
    });
  };

  const handleSelectAlert = (alert: AlertItem) => {
    updateQuery({ alertId: alert.id });
  };

  const handleCloseDetail = () => {
    updateQuery({ alertId: null });
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6 pb-16">
      {/* ── OFFLINE BANNER ── */}
      {!isOnline && (
        <div
          role="status"
          aria-live="polite"
          className="flex items-center gap-3 rounded-xl border border-amber-500/30 bg-amber-500/15 p-3.5 text-sm font-medium text-amber-900 dark:text-amber-200"
        >
          <WifiOff className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>You are currently working offline. Cached alert records are being shown.</span>
        </div>
      )}

      {/* ── HEADER & SUMMARY TILES ── */}
      <div className="flex flex-col gap-5">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold uppercase tracking-wider text-text-muted">
                System Health & Risk Monitor
              </span>
            </div>
            <h1 className="mt-0.5 text-2xl font-extrabold tracking-tight text-text-main sm:text-3xl">
              Alerts & Disparity Watch
            </h1>
          </div>

          <div className="flex items-center gap-3">
            {isAdmin && (
              <>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setShowExportModal(true)}
                  leftIcon={<Download className="h-4 w-4" />}
                  className="min-h-[44px]"
                >
                  Export Alerts
                </Button>
                <Link href="/settings/alerts">
                  <Button
                    variant="outline"
                    size="sm"
                    leftIcon={<Sliders className="h-4 w-4" />}
                    className="min-h-[44px]"
                  >
                    Configure Thresholds
                  </Button>
                </Link>
              </>
            )}
            <Button
              variant="secondary"
              size="sm"
              onClick={() => {
                refetchSummary();
                refetchList();
              }}
              isLoading={isListFetching}
              leftIcon={<RefreshCw className="h-4 w-4" />}
              className="min-h-[44px]"
            >
              Refresh
            </Button>
          </div>
        </div>

        {/* ── INTERACTIVE SUMMARY TILES ── */}
        <div className="grid grid-cols-2 gap-3.5 sm:gap-4 md:grid-cols-4">
          {/* Tile 1: Open */}
          <button
            type="button"
            onClick={() => handleTileClick("open", undefined)}
            aria-pressed={statusParam === "open" && !severityParam}
            className={cn(
              "flex min-h-[96px] cursor-pointer flex-col rounded-xl border p-4 text-left transition-all duration-150",
              "focus-visible:ring-focus-ring hover:-translate-y-0.5 hover:shadow-md focus-visible:outline-none focus-visible:ring-2",
              statusParam === "open" && !severityParam
                ? "bg-primary-soft/50 border-primary ring-1 ring-primary"
                : "hover:border-border/80 border-border bg-surface"
            )}
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-text-muted">Open Alerts</span>
              <ShieldAlert className="h-4 w-4 text-primary" aria-hidden="true" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-text-main">
              {isSummaryLoading ? "—" : (summary?.by_status.open ?? 0)}
            </div>
            <span className="mt-0.5 text-[11px] text-text-muted">Active anomalies</span>
          </button>

          {/* Tile 2: Needs Action */}
          <button
            type="button"
            onClick={() => handleTileClick("open", "action")}
            aria-pressed={severityParam === "action"}
            className={cn(
              "flex min-h-[96px] cursor-pointer flex-col rounded-xl border p-4 text-left transition-all duration-150",
              "focus-visible:ring-focus-ring hover:-translate-y-0.5 hover:shadow-md focus-visible:outline-none focus-visible:ring-2",
              severityParam === "action"
                ? "border-[#D55E00] bg-[#D55E00]/10 ring-1 ring-[#D55E00]"
                : "hover:border-border/80 border-border bg-surface"
            )}
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-text-muted">Needs Action</span>
              <AlertTriangle className="h-4 w-4 text-[#D55E00]" aria-hidden="true" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-[#D55E00] dark:text-[#E07D38]">
              {isSummaryLoading ? "—" : (summary?.by_severity.action ?? 0)}
            </div>
            <span className="mt-0.5 text-[11px] text-text-muted">Severe disparities</span>
          </button>

          {/* Tile 3: Watching */}
          <button
            type="button"
            onClick={() => handleTileClick("open", "watch")}
            aria-pressed={severityParam === "watch"}
            className={cn(
              "flex min-h-[96px] cursor-pointer flex-col rounded-xl border p-4 text-left transition-all duration-150",
              "focus-visible:ring-focus-ring hover:-translate-y-0.5 hover:shadow-md focus-visible:outline-none focus-visible:ring-2",
              severityParam === "watch"
                ? "bg-primary-soft/50 border-[#07518A] ring-1 ring-[#07518A]"
                : "hover:border-border/80 border-border bg-surface"
            )}
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-text-muted">Watching</span>
              <Eye className="h-4 w-4 text-primary" aria-hidden="true" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-primary dark:text-[#7FB8E6]">
              {isSummaryLoading ? "—" : (summary?.by_severity.watch ?? 0)}
            </div>
            <span className="mt-0.5 text-[11px] text-text-muted">Approaching limits</span>
          </button>

          {/* Tile 4: Resolved This Month */}
          <button
            type="button"
            onClick={() => handleTileClick("resolved", undefined)}
            aria-pressed={statusParam === "resolved"}
            className={cn(
              "flex min-h-[96px] cursor-pointer flex-col rounded-xl border p-4 text-left transition-all duration-150",
              "focus-visible:ring-focus-ring hover:-translate-y-0.5 hover:shadow-md focus-visible:outline-none focus-visible:ring-2",
              statusParam === "resolved"
                ? "border-emerald-500 bg-emerald-500/10 ring-1 ring-emerald-500"
                : "hover:border-border/80 border-border bg-surface"
            )}
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-text-muted">Resolved (Month)</span>
              <CheckCircle2
                className="h-4 w-4 text-emerald-600 dark:text-emerald-400"
                aria-hidden="true"
              />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-emerald-600 dark:text-emerald-400">
              {isSummaryLoading ? "—" : (summary?.resolved_this_month ?? 0)}
            </div>
            <span className="mt-0.5 text-[11px] text-text-muted">Cleared or remediated</span>
          </button>
        </div>
      </div>

      {/* ── PRIVACY SUPPRESSION STRIP (NO COUNTS) ── */}
      <div
        role="region"
        aria-label="Privacy Protection Statement"
        className="flex items-center gap-2.5 rounded-lg border border-border bg-canvas px-4 py-2.5 text-xs text-text-muted"
      >
        <Info className="h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
        <span>
          Some groups are hidden to protect privacy. Alerts are never generated for cohorts with
          fewer than 5 individuals.
        </span>
      </div>

      {/* ── FILTER BAR (Synced to URL, Removable Chips) ── */}
      <div className="shadow-xs space-y-3 rounded-xl border border-border bg-surface p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-xs font-bold text-text-main">
            <Filter className="h-4 w-4 text-primary" aria-hidden="true" />
            <span>Filter Alerts</span>
          </div>

          {(statusParam || severityParam || typeParam || deptParam) && (
            <button
              type="button"
              onClick={() =>
                updateQuery({
                  status: null,
                  severity: null,
                  type: null,
                  department: null,
                })
              }
              className="focus-visible:ring-focus-ring rounded px-1 text-xs font-semibold text-primary hover:underline focus-visible:outline-none focus-visible:ring-2"
            >
              Reset all filters
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {/* Status select */}
          <div className="space-y-1">
            <label
              htmlFor="filter-status"
              className="block text-[11px] font-semibold text-text-muted"
            >
              Status
            </label>
            <select
              id="filter-status"
              value={statusParam || "all"}
              onChange={(e) =>
                updateQuery({ status: e.target.value === "all" ? null : e.target.value })
              }
              className="focus-visible:ring-focus-ring min-h-[44px] w-full rounded-lg border border-border bg-canvas px-3 py-2 text-xs text-text-main focus-visible:outline-none focus-visible:ring-2"
            >
              <option value="all">All Statuses</option>
              <option value="open">Open</option>
              <option value="acknowledged">Acknowledged</option>
              <option value="resolved">Resolved</option>
            </select>
          </div>

          {/* Severity select */}
          <div className="space-y-1">
            <label
              htmlFor="filter-severity"
              className="block text-[11px] font-semibold text-text-muted"
            >
              Severity Level
            </label>
            <select
              id="filter-severity"
              value={severityParam || "all"}
              onChange={(e) =>
                updateQuery({ severity: e.target.value === "all" ? null : e.target.value })
              }
              className="focus-visible:ring-focus-ring min-h-[44px] w-full rounded-lg border border-border bg-canvas px-3 py-2 text-xs text-text-main focus-visible:outline-none focus-visible:ring-2"
            >
              <option value="all">All Severities</option>
              <option value="action">Action Needed</option>
              <option value="watch">Watch</option>
              <option value="info">Info</option>
            </select>
          </div>

          {/* Type select */}
          <div className="space-y-1">
            <label
              htmlFor="filter-type"
              className="block text-[11px] font-semibold text-text-muted"
            >
              Rule Type
            </label>
            <select
              id="filter-type"
              value={typeParam || "all"}
              onChange={(e) =>
                updateQuery({ type: e.target.value === "all" ? null : e.target.value })
              }
              className="focus-visible:ring-focus-ring min-h-[44px] w-full rounded-lg border border-border bg-canvas px-3 py-2 text-xs text-text-main focus-visible:outline-none focus-visible:ring-2"
            >
              {ALERT_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>

          {/* Department select */}
          <div className="space-y-1">
            <label
              htmlFor="filter-dept"
              className="block text-[11px] font-semibold text-text-muted"
            >
              Department
            </label>
            <select
              id="filter-dept"
              value={deptParam || "all"}
              onChange={(e) =>
                updateQuery({
                  department:
                    e.target.value === "All Departments" || e.target.value === "all"
                      ? null
                      : e.target.value,
                })
              }
              className="focus-visible:ring-focus-ring min-h-[44px] w-full rounded-lg border border-border bg-canvas px-3 py-2 text-xs text-text-main focus-visible:outline-none focus-visible:ring-2"
            >
              {DEPARTMENTS.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Removable Active Filter Chips */}
        {(statusParam || severityParam || typeParam || deptParam) && (
          <div className="border-border/60 flex flex-wrap items-center gap-2 border-t pt-1">
            <span className="text-[11px] text-text-muted">Active filters:</span>
            {statusParam && (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-canvas px-2.5 py-1 text-xs font-medium text-text-main">
                Status: {statusParam}
                <button
                  type="button"
                  onClick={() => updateQuery({ status: null })}
                  aria-label="Remove status filter"
                  className="focus-visible:ring-focus-ring rounded-full p-0.5 hover:text-danger focus-visible:outline-none focus-visible:ring-1"
                >
                  <X className="h-3 w-3" aria-hidden="true" />
                </button>
              </span>
            )}
            {severityParam && (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-canvas px-2.5 py-1 text-xs font-medium text-text-main">
                Severity: {severityParam}
                <button
                  type="button"
                  onClick={() => updateQuery({ severity: null })}
                  aria-label="Remove severity filter"
                  className="focus-visible:ring-focus-ring rounded-full p-0.5 hover:text-danger focus-visible:outline-none focus-visible:ring-1"
                >
                  <X className="h-3 w-3" aria-hidden="true" />
                </button>
              </span>
            )}
            {typeParam && (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-canvas px-2.5 py-1 text-xs font-medium text-text-main">
                Type: {typeParam}
                <button
                  type="button"
                  onClick={() => updateQuery({ type: null })}
                  aria-label="Remove type filter"
                  className="focus-visible:ring-focus-ring rounded-full p-0.5 hover:text-danger focus-visible:outline-none focus-visible:ring-1"
                >
                  <X className="h-3 w-3" aria-hidden="true" />
                </button>
              </span>
            )}
            {deptParam && (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-canvas px-2.5 py-1 text-xs font-medium text-text-main">
                Dept: {deptParam}
                <button
                  type="button"
                  onClick={() => updateQuery({ department: null })}
                  aria-label="Remove department filter"
                  className="focus-visible:ring-focus-ring rounded-full p-0.5 hover:text-danger focus-visible:outline-none focus-visible:ring-1"
                >
                  <X className="h-3 w-3" aria-hidden="true" />
                </button>
              </span>
            )}
          </div>
        )}
      </div>

      {/* ── ALERT LIST SECTION ── */}
      <section aria-label="Alerts Registry List" className="space-y-4">
        {/* Loading Skeletons */}
        {isListLoading && (
          <div className="animate-pulse space-y-3.5">
            {[1, 2, 3, 4].map((i) => (
              <div
                key={i}
                className="h-28 space-y-3 rounded-xl border border-border bg-surface p-5"
              >
                <div className="flex gap-2">
                  <Skeleton className="h-5 w-24 rounded-full" />
                  <Skeleton className="h-5 w-16 rounded-full" />
                </div>
                <Skeleton className="h-6 w-3/4 rounded-md" />
                <Skeleton className="h-4 w-1/2 rounded-md" />
              </div>
            ))}
          </div>
        )}

        {/* Error State with Retry */}
        {listError && !isListLoading && (
          <EmptyState
            icon={<AlertTriangle className="h-8 w-8 text-danger" aria-hidden="true" />}
            title="Failed to Load Alerts"
            description={
              listError || "An unexpected error occurred while communicating with the alert engine."
            }
            action={
              <Button
                variant="primary"
                onClick={() => refetchList()}
                leftIcon={<RefreshCw className="h-4 w-4" />}
                className="min-h-[44px]"
              >
                Retry Loading
              </Button>
            }
          />
        )}

        {/* Empty State */}
        {!isListLoading && !listError && listData?.items.length === 0 && (
          <EmptyState
            icon={<ShieldCheck className="h-10 w-10 text-emerald-500" aria-hidden="true" />}
            title="No Alerts Detected"
            description="No alerts. Everything is within your thresholds."
            action={
              isAdmin ? (
                <Link href="/settings/alerts">
                  <Button
                    variant="primary"
                    leftIcon={<Sliders className="h-4 w-4" />}
                    className="min-h-[44px]"
                  >
                    Adjust Thresholds
                  </Button>
                </Link>
              ) : undefined
            }
          />
        )}

        {/* List of Alerts */}
        {!isListLoading && !listError && listData && listData.items.length > 0 && (
          <div className="space-y-3">
            {listData.items.map((alert) => (
              <AlertCard key={alert.id} alert={alert} onSelect={handleSelectAlert} />
            ))}
          </div>
        )}

        {/* Pagination Server-Side */}
        {!isListLoading && listData && listData.total_pages > 1 && (
          <div className="flex items-center justify-between border-t border-border pt-4">
            <span className="text-xs text-text-muted">
              Showing page <strong className="text-text-main">{listData.page}</strong> of{" "}
              <strong className="text-text-main">{listData.total_pages}</strong> ({listData.total}{" "}
              total alerts)
            </span>

            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={listData.page <= 1}
                onClick={() => updateQuery({ page: (listData.page - 1).toString() })}
                leftIcon={<ChevronLeft className="h-4 w-4" />}
                className="min-h-[44px]"
              >
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={listData.page >= listData.total_pages}
                onClick={() => updateQuery({ page: (listData.page + 1).toString() })}
                rightIcon={<ChevronRight className="h-4 w-4" />}
                className="min-h-[44px]"
              >
                Next
              </Button>
            </div>
          </div>
        )}
      </section>

      {/* ── DETAIL DRAWER PANEL ── */}
      <AlertDetailPanel
        alertId={selectedAlertId}
        isOpen={Boolean(selectedAlertId)}
        onClose={handleCloseDetail}
        isAdmin={isAdmin}
        onStatusChange={() => {
          refetchList();
          refetchSummary();
        }}
      />

      {/* ── EXPORT CONFIRMATION MODAL ── */}
      <ExportModal
        isOpen={showExportModal}
        onClose={() => setShowExportModal(false)}
        exportType="alerts"
        downloadEndpoint="/api/export/alerts"
      />
    </div>
  );
}

export default function AlertsPage() {
  return (
    <ProtectedRoute>
      <AppShell
        title="Alerts & Disparity Watch"
        breadcrumbs={[{ label: "Home", href: "/dashboard" }, { label: "Alerts" }]}
      >
        <ErrorBoundary>
          <AlertsContent />
        </ErrorBoundary>
      </AppShell>
    </ProtectedRoute>
  );
}
