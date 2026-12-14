"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  Filter,
  Info,
  Lock,
  RefreshCw,
  Search,
  ShieldAlert,
  Sparkles,
  Users,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/components/auth/auth-provider";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/ui/empty-state";
import { Alert } from "@/components/ui/alert";
import {
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { DepartmentRiskStackedBar } from "@/components/charts/DepartmentRiskStackedBar";
import { GlobalImportanceBar } from "@/components/charts/GlobalImportanceBar";
import { apiClient } from "@/lib/apiClient";
import {
  GlobalImportanceResponse,
  PredictionItem,
  PredictionsListResponse,
  RescoreResponse,
  RiskSummaryResponse,
} from "@/types/ml";

function AttritionRiskContent() {
  const { user, isLoading: isAuthLoading } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();

  // State management
  const [riskSummary, setRiskSummary] = React.useState<RiskSummaryResponse | null>(null);
  const [globalImportance, setGlobalImportance] = React.useState<GlobalImportanceResponse | null>(
    null
  );
  const [predictions, setPredictions] = React.useState<PredictionsListResponse | null>(null);

  const [isLoading, setIsLoading] = React.useState(true);
  const [isRescoring, setIsRescoring] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [isModelUnavailable, setIsModelUnavailable] = React.useState(false);
  const [isNotSupported, setIsNotSupported] = React.useState(false);

  // Filters for Admin list
  const selectedDept = searchParams.get("dept") || "All";
  const selectedRisk = searchParams.get("risk") || "All";
  const currentPage = parseInt(searchParams.get("page") || "1", 10);
  const pageSize = 10;

  const isAdmin = user?.role === "admin";

  const fetchData = React.useCallback(async () => {
    setIsLoading(true);
    setError(null);
    setIsModelUnavailable(false);
    setIsNotSupported(false);

    try {
      // Check dataset profile capabilities
      try {
        const profile = await apiClient<any>("/api/datasets/profile");
        if (
          profile?.capabilities?.can_run_ml === false ||
          profile?.data_provenance === "public_survey" ||
          profile?.data_nature === "public_survey"
        ) {
          setIsNotSupported(true);
          setIsLoading(false);
          return;
        }
      } catch {
        // Proceed to direct API check
      }

      // 1. Fetch risk summary & global importance (all users)
      const [summaryRes, importanceRes] = await Promise.all([
        apiClient<RiskSummaryResponse>("/api/ml/risk-summary"),
        apiClient<GlobalImportanceResponse>("/api/ml/importance/global"),
      ]);

      if (summaryRes.state === "model_unavailable" || importanceRes.state === "model_unavailable") {
        setIsModelUnavailable(true);
      }

      setRiskSummary(summaryRes);
      setGlobalImportance(importanceRes);

      // 2. If Admin, fetch individual predictions list
      if (isAdmin) {
        try {
          const predsRes = await apiClient<PredictionsListResponse>("/api/ml/predictions", {
            params: {
              department: selectedDept !== "All" ? selectedDept : undefined,
              risk_band: selectedRisk !== "All" ? selectedRisk : undefined,
              page: currentPage,
              page_size: pageSize,
            },
          });
          setPredictions(predsRes);
        } catch (err: any) {
          if (err?.status !== 403) {
            console.error("Failed to load predictions:", err);
          }
        }
      }
    } catch (err: any) {
      console.error("Error fetching ML risk data:", err);
      const detail = err?.data?.detail || err?.message || "";
      if (err?.status === 422 || detail.toLowerCase().includes("public survey") || detail.toLowerCase().includes("disabled")) {
        setIsNotSupported(true);
      } else {
        setError(
          "Unable to load retention risk analytics. Please check network connectivity and try again."
        );
      }
    } finally {
      setIsLoading(false);
    }
  }, [isAdmin, selectedDept, selectedRisk, currentPage]);

  React.useEffect(() => {
    if (!isAuthLoading) {
      fetchData();
    }
  }, [isAuthLoading, fetchData]);

  // Handle Rescoring
  const handleTriggerRescore = async () => {
    setIsRescoring(true);
    try {
      await apiClient<RescoreResponse>("/api/ml/rescore", { method: "POST" });
      await fetchData();
    } catch (err) {
      console.error("Failed to trigger rescore:", err);
      setError("Could not complete scoring batch. Please try again later.");
    } finally {
      setIsRescoring(false);
    }
  };

  // Compute total high risk headcount for Hero headline
  const totalHighRiskCount = React.useMemo(() => {
    if (!riskSummary?.departments) return 0;
    return riskSummary.departments.reduce((acc, d) => acc + (d.high_risk_count || 0), 0);
  }, [riskSummary]);

  // Departments list for dropdown filter
  const departmentOptions = React.useMemo(() => {
    if (!riskSummary?.departments) return ["All"];
    const list = riskSummary.departments.filter((d) => !d.suppressed).map((d) => d.department);
    return ["All", ...list];
  }, [riskSummary]);

  const updateFilter = (param: string, value: string) => {
    const params = new URLSearchParams(searchParams.toString());
    if (value === "All" || !value) {
      params.delete(param);
    } else {
      params.set(param, value);
    }
    params.set("page", "1");
    router.push(`/insights/attrition-risk?${params.toString()}`);
  };

  // ── 1. LOADING SKELETON STATE ──
  if (isLoading || isAuthLoading) {
    return (
      <div className="animate-in fade-in mx-auto max-w-7xl space-y-6 pb-12 duration-200">
        {/* Hero Skeleton */}
        <div className="rounded-2xl border border-border bg-[#07518A]/30 p-6 dark:bg-[#1A3654]/40 sm:p-8">
          <Skeleton className="mb-4 h-6 w-32" />
          <Skeleton className="mb-3 h-12 w-3/4" />
          <Skeleton className="mb-4 h-4 w-1/2" />
          <Skeleton className="h-1 w-20" />
        </div>

        {/* Charts Grid Skeleton */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-border bg-surface p-6">
            <Skeleton className="mb-4 h-6 w-48" />
            <Skeleton className="mb-3 h-32 w-full" />
            <Skeleton className="h-32 w-full" />
          </div>
          <div className="rounded-xl border border-border bg-surface p-6">
            <Skeleton className="mb-4 h-6 w-48" />
            <Skeleton className="mb-3 h-32 w-full" />
            <Skeleton className="h-32 w-full" />
          </div>
        </div>

        {/* List Skeleton */}
        <div className="rounded-xl border border-border bg-surface p-6">
          <Skeleton className="mb-4 h-6 w-56" />
          <div className="space-y-3">
            {[1, 2, 3, 4, 5].map((i) => (
              <Skeleton key={i} className="h-12 w-full" />
            ))}
          </div>
        </div>
      </div>
    );
  }

  // ── 2. ERROR STATE ──
  if (error) {
    return (
      <div className="mx-auto max-w-2xl py-12">
        <EmptyState
          icon={<AlertTriangle className="h-7 w-7 text-danger" aria-hidden="true" />}
          title="Unable to Load Risk Insights"
          description={error}
          action={
            <Button
              variant="primary"
              onClick={fetchData}
              leftIcon={<RefreshCw className="h-4 w-4" />}
            >
              Retry Loading
            </Button>
          }
        />
      </div>
    );
  }

  // ── 3. MODEL UNAVAILABLE STATE (Graceful Degradation) ──
  if (isModelUnavailable) {
    return (
      <div className="mx-auto max-w-2xl space-y-4 py-12">
        <Alert
          variant="warning"
          title="Retention Risk Model Currently Unavailable"
          className="shadow-sm"
        >
          The predictive machine learning service is performing routine calibration. The remainder
          of your inclusion dashboard and compliance reports continue to function normally.
        </Alert>
        <div className="pt-4 text-center">
          <Button
            variant="secondary"
            onClick={fetchData}
            leftIcon={<RefreshCw className="h-4 w-4" />}
          >
            Check Status Again
          </Button>
        </div>
      </div>
    );
  }

  // ── 3.5. NOT SUPPORTED STATE (Public survey benchmark datasets) ──
  if (isNotSupported) {
    return (
      <div className="mx-auto max-w-2xl py-12">
        <EmptyState
          icon={<ShieldAlert className="h-7 w-7 text-text-muted" aria-hidden="true" />}
          title="Not Supported by This Data"
          description="Machine learning predictive risk scoring is disabled for public survey benchmark datasets. Public cross-sectional surveys do not track longitudinal enterprise employment histories or departure events."
          action={
            <Button variant="secondary" onClick={() => router.push("/benchmarks")}>
              View Reference Benchmarks
            </Button>
          }
        />
      </div>
    );
  }

  // ── 4. EMPTY STATE (No predictions evaluated yet) ──
  if (!riskSummary || riskSummary.total_evaluated === 0) {
    return (
      <div className="mx-auto max-w-2xl py-12">
        <EmptyState
          icon={<Sparkles className="h-7 w-7 text-primary" aria-hidden="true" />}
          title="No Risk Predictions Evaluated Yet"
          description="Retention risk scoring has not been run on this dataset snapshot. Run scoring to analyze statistical retention drivers across departments."
          action={
            isAdmin ? (
              <Button
                variant="primary"
                onClick={handleTriggerRescore}
                isLoading={isRescoring}
                leftIcon={<RefreshCw className="h-4 w-4" />}
              >
                Run Scoring Batch
              </Button>
            ) : (
              <p className="text-xs italic text-text-muted">
                Contact your institutional administrator to trigger an initial risk scoring
                evaluation.
              </p>
            )
          }
        />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl space-y-8 pb-16">
      {/* ── 1. HERO BAND (Poster Mode) ── */}
      <section
        aria-label="Risk Insights Summary Banner"
        className="relative overflow-hidden rounded-2xl border border-[#054270] bg-[#07518A] p-6 text-[#FFF0D5] shadow-lg dark:border-[#234970] dark:bg-[#1A3654] dark:text-[#EAF1F7] sm:p-8 md:p-10"
      >
        <div className="relative z-10 max-w-3xl space-y-3">
          <div className="backdrop-blur-xs inline-flex items-center gap-2 rounded-full bg-black/20 px-3 py-1 text-xs font-semibold text-[#FFF0D5] dark:bg-white/10 dark:text-[#EAF1F7]">
            <Sparkles className="h-3.5 w-3.5 text-[#F5E500]" aria-hidden="true" />
            <span>Organizational Retention Insights</span>
          </div>

          <h1 className="font-anton text-3xl uppercase leading-none tracking-tight text-[#FFF0D5] dark:text-[#EAF1F7] sm:text-4xl md:text-5xl">
            {totalHighRiskCount > 0
              ? `${totalHighRiskCount} Staff Members May Need Support.`
              : "Retention Indicators Are Stable."}
          </h1>

          <p className="text-base font-medium leading-relaxed text-[#B3D1E8] dark:text-[#9DB3C7] sm:text-lg">
            A decision-support tool, not a decision.
          </p>

          {/* Yellow Highlight Accent Bar on Deep Blue */}
          <div className="h-1 w-20 rounded-full bg-[#F5E500]" aria-hidden="true" />
        </div>

        {/* Decorative Watermark SVG */}
        <div className="pointer-events-none absolute -bottom-6 right-4 hidden select-none text-[#FFF0D5] opacity-10 dark:text-[#EAF1F7] sm:block">
          <Sparkles className="h-44 w-44" aria-hidden="true" />
        </div>
      </section>

      {/* ── 2. AGGREGATE CHARTS (Risk Summary & Global Drivers) ── */}
      <section
        aria-label="Department Profiles & Drivers"
        className="grid grid-cols-1 gap-6 lg:grid-cols-2"
      >
        {/* A. Department Stacked Bars */}
        <DepartmentRiskStackedBar departments={riskSummary.departments} className="h-full" />

        {/* B. Global SHAP Feature Importance */}
        {globalImportance && (
          <GlobalImportanceBar items={globalImportance.items} className="h-full" />
        )}
      </section>

      {/* ── 3. EMPLOYEE RISK LIST (Admin Full Access vs Viewer Aggregate View) ── */}
      <section aria-label="Staff Retention Registry" className="space-y-4">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <h2 className="flex items-center gap-2 text-lg font-bold text-text-main">
              <Users className="h-5 w-5 text-primary dark:text-[#7FB8E6]" aria-hidden="true" />
              <span>Staff Retention Registry</span>
            </h2>
            <p className="text-xs text-text-muted">
              Pseudonymous identifiers with associated predictive risk bands. Names and protected
              demographics are strictly excluded.
            </p>
          </div>

          {isAdmin && (
            <Button
              variant="secondary"
              size="sm"
              onClick={handleTriggerRescore}
              isLoading={isRescoring}
              leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
              className="min-h-[44px] self-start sm:self-auto"
            >
              Re-score Snapshot
            </Button>
          )}
        </div>

        {isAdmin ? (
          /* ── ADMIN: FILTERABLE TABLE & MOBILE CARDS ── */
          <Card className="overflow-hidden border border-border bg-surface">
            {/* Filter Bar */}
            <div className="border-border/50 bg-surface-elevated/40 flex flex-wrap items-center gap-4 border-b p-4 text-xs">
              <div className="flex items-center gap-2">
                <Filter className="h-4 w-4 text-text-muted" aria-hidden="true" />
                <span className="font-semibold text-text-main">Filter by:</span>
              </div>

              {/* Department Dropdown */}
              <div className="flex items-center gap-1.5">
                <label htmlFor="dept-select" className="font-medium text-text-muted">
                  Department:
                </label>
                <select
                  id="dept-select"
                  value={selectedDept}
                  onChange={(e) => updateFilter("dept", e.target.value)}
                  className="focus:ring-focus-ring min-h-[36px] rounded-lg border border-border bg-surface px-2.5 py-1.5 text-xs font-medium text-text-main focus:outline-none focus:ring-2"
                >
                  {departmentOptions.map((dept) => (
                    <option key={dept} value={dept}>
                      {dept}
                    </option>
                  ))}
                </select>
              </div>

              {/* Risk Band Filter */}
              <div className="flex items-center gap-1.5">
                <label htmlFor="risk-select" className="font-medium text-text-muted">
                  Risk Level:
                </label>
                <select
                  id="risk-select"
                  value={selectedRisk}
                  onChange={(e) => updateFilter("risk", e.target.value)}
                  className="focus:ring-focus-ring min-h-[36px] rounded-lg border border-border bg-surface px-2.5 py-1.5 text-xs font-medium text-text-main focus:outline-none focus:ring-2"
                >
                  <option value="All">All Risk Levels</option>
                  <option value="High">High Risk (&ge; 45%)</option>
                  <option value="Medium">Medium Risk (20–45%)</option>
                  <option value="Low">Low Risk (&lt; 20%)</option>
                </select>
              </div>

              {(selectedDept !== "All" || selectedRisk !== "All") && (
                <button
                  type="button"
                  onClick={() => router.push("/insights/attrition-risk")}
                  className="ml-auto text-xs font-semibold text-primary hover:underline dark:text-[#7FB8E6]"
                >
                  Clear Filters
                </button>
              )}
            </div>

            {/* Desktop Table View (>= 768px) */}
            <div className="hidden md:block">
              <TableContainer>
                <Table aria-label="Individual employee retention risk register">
                  <TableHeader>
                    <TableRow>
                      <TableHead>Employee Reference</TableHead>
                      <TableHead>Department</TableHead>
                      <TableHead>Job Level</TableHead>
                      <TableHead>Retention Risk Band</TableHead>
                      <TableHead>Top Predictive Driver</TableHead>
                      <TableHead className="text-right">Action</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {predictions && predictions.items.length > 0 ? (
                      predictions.items.map((emp) => {
                        const isSuppressed = emp.suppressed;
                        return (
                          <TableRow
                            key={emp.employee_ref}
                            tabIndex={isSuppressed ? -1 : 0}
                            onClick={() => {
                              if (!isSuppressed) {
                                router.push(`/insights/explain/${emp.employee_ref}`);
                              }
                            }}
                            onKeyDown={(e) => {
                              if ((e.key === "Enter" || e.key === " ") && !isSuppressed) {
                                e.preventDefault();
                                router.push(`/insights/explain/${emp.employee_ref}`);
                              }
                            }}
                            className={cn(
                              "transition-colors",
                              !isSuppressed
                                ? "hover:bg-surface-elevated/80 cursor-pointer focus-visible:bg-surface-elevated focus-visible:outline-none"
                                : "bg-canvas/30 opacity-60"
                            )}
                          >
                            <TableCell className="font-mono font-bold text-text-main">
                              {emp.employee_ref}
                            </TableCell>
                            <TableCell className="font-medium text-text-main">
                              {emp.department || "—"}
                            </TableCell>
                            <TableCell className="text-text-muted">
                              {emp.job_level || "—"}
                            </TableCell>
                            <TableCell>
                              {isSuppressed ? (
                                <Badge variant="warning" dot>
                                  Hidden (&lt; 5)
                                </Badge>
                              ) : emp.risk_band === "High" ? (
                                <Badge variant="danger" dot>
                                  High Risk
                                </Badge>
                              ) : emp.risk_band === "Medium" ? (
                                <Badge variant="warning" dot>
                                  Medium Risk
                                </Badge>
                              ) : (
                                <Badge variant="success" dot>
                                  Low Risk
                                </Badge>
                              )}
                            </TableCell>
                            <TableCell className="text-xs text-text-muted">
                              {isSuppressed
                                ? "Omitted to protect privacy"
                                : emp.top_factor_label || "Multivariate baseline"}
                            </TableCell>
                            <TableCell className="text-right">
                              {!isSuppressed ? (
                                <Link
                                  href={`/insights/explain/${emp.employee_ref}`}
                                  onClick={(e) => e.stopPropagation()}
                                  className="inline-flex min-h-[44px] items-center gap-1 p-1 text-xs font-semibold text-primary hover:underline dark:text-[#7FB8E6]"
                                  aria-label={`View attribution breakdown for ${emp.employee_ref}`}
                                >
                                  <span>View Breakdown</span>
                                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                                </Link>
                              ) : (
                                <span className="flex items-center justify-end gap-1 text-xs italic text-text-muted">
                                  <Lock className="h-3 w-3" aria-hidden="true" />
                                  Protected
                                </span>
                              )}
                            </TableCell>
                          </TableRow>
                        );
                      })
                    ) : (
                      <TableRow>
                        <TableCell colSpan={6} className="py-8 text-center text-text-muted">
                          No employee records match the selected filter criteria.
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
              </TableContainer>
            </div>

            {/* Mobile Cards View (< 768px) */}
            <div className="divide-border/60 block divide-y md:hidden">
              {predictions && predictions.items.length > 0 ? (
                predictions.items.map((emp) => {
                  const isSuppressed = emp.suppressed;
                  return (
                    <button
                      key={emp.employee_ref}
                      type="button"
                      disabled={isSuppressed}
                      onClick={() => {
                        if (!isSuppressed) {
                          router.push(`/insights/explain/${emp.employee_ref}`);
                        }
                      }}
                      className={cn(
                        "w-full space-y-2 p-4 text-left transition-colors",
                        !isSuppressed
                          ? "focus:outline-hidden cursor-pointer focus:ring-2 focus:ring-primary active:bg-surface-elevated"
                          : "bg-canvas/30 cursor-not-allowed opacity-60"
                      )}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-sm font-bold text-text-main">
                          {emp.employee_ref}
                        </span>
                        {isSuppressed ? (
                          <Badge variant="warning" dot>
                            Hidden (&lt; 5)
                          </Badge>
                        ) : emp.risk_band === "High" ? (
                          <Badge variant="danger" dot>
                            High Risk
                          </Badge>
                        ) : emp.risk_band === "Medium" ? (
                          <Badge variant="warning" dot>
                            Medium Risk
                          </Badge>
                        ) : (
                          <Badge variant="success" dot>
                            Low Risk
                          </Badge>
                        )}
                      </div>

                      <div className="flex items-center justify-between text-xs text-text-muted">
                        <span>{emp.department || "No Dept"}</span>
                        <span>{emp.job_level || "—"}</span>
                      </div>

                      <p className="text-xs text-text-muted">
                        <strong className="text-text-main">Top driver: </strong>
                        {isSuppressed
                          ? "Omitted for privacy"
                          : emp.top_factor_label || "Multivariate"}
                      </p>

                      {!isSuppressed && (
                        <div className="flex justify-end pt-1">
                          <span className="inline-flex min-h-[44px] items-center gap-1 text-xs font-semibold text-primary dark:text-[#7FB8E6]">
                            <span>View Breakdown</span>
                            <ArrowRight className="h-3 w-3" aria-hidden="true" />
                          </span>
                        </div>
                      )}
                    </button>
                  );
                })
              ) : (
                <div className="p-6 text-center text-xs text-text-muted">
                  No records match the selected filters.
                </div>
              )}
            </div>

            {/* Pagination Controls */}
            {predictions && predictions.total > pageSize && (
              <div className="border-border/50 flex items-center justify-between border-t p-4 text-xs text-text-muted">
                <span>
                  Showing {(currentPage - 1) * pageSize + 1}–
                  {Math.min(currentPage * pageSize, predictions.total)} of {predictions.total} staff
                </span>
                <div className="flex items-center gap-2">
                  <Button
                    variant="secondary"
                    size="sm"
                    disabled={currentPage <= 1}
                    onClick={() => updateFilter("page", String(currentPage - 1))}
                    className="min-h-[44px]"
                  >
                    Previous
                  </Button>
                  <Button
                    variant="secondary"
                    size="sm"
                    disabled={currentPage * pageSize >= predictions.total}
                    onClick={() => updateFilter("page", String(currentPage + 1))}
                    className="min-h-[44px]"
                  >
                    Next
                  </Button>
                </div>
              </div>
            )}
          </Card>
        ) : (
          /* ── VIEWER: CALM AGGREGATE SUMMARY BANNER ── */
          <Card className="border-border/80 shadow-xs mx-auto max-w-2xl border bg-surface p-6 text-center">
            <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-primary-soft text-primary dark:text-[#7FB8E6]">
              <ShieldAlert className="h-6 w-6" aria-hidden="true" />
            </div>
            <CardTitle className="text-base font-semibold text-text-main">
              Institutional Aggregate Mode
            </CardTitle>
            <CardDescription className="mt-2 text-xs leading-relaxed text-text-muted">
              Individual staff turnover predictions are restricted to administrative officers to
              preserve confidentiality and ensure compliance with university data governance
              policies. You are viewing high-level departmental distributions.
            </CardDescription>
          </Card>
        )}
      </section>
    </div>
  );
}

export default function AttritionRiskPage() {
  return (
    <ProtectedRoute>
      <AppShell
        title="Risk insights"
        breadcrumbs={[{ label: "Home", href: "/dashboard" }, { label: "Risk insights" }]}
      >
        <AttritionRiskContent />
      </AppShell>
    </ProtectedRoute>
  );
}
