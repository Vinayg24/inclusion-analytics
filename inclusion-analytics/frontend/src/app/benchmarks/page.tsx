"use client";

import * as React from "react";
import { useRouter, useSearchParams, usePathname } from "next/navigation";
import {
  AlertTriangle,
  ArrowRight,
  ExternalLink,
  HelpCircle,
  Info,
  RefreshCw,
  Scale,
  ShieldAlert,
  SlidersHorizontal,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { HorizontalRangeChart } from "@/components/benchmarks/horizontal-range-chart";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/ui/empty-state";
import {
  BenchmarkCompareResponse,
  BenchmarkDistributionResponse,
  BenchmarkMetaResponse,
} from "@/types/benchmark";

function BenchmarksContent() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  // URL state parameters
  const selectedYear = searchParams.get("year") || "2024";
  const selectedSector = searchParams.get("sector") || "all";
  const selectedSizeBand = searchParams.get("size_band") || "all";
  const selectedMeasure = (searchParams.get("measure") as "median" | "mean") || "median";

  // Data fetching states
  const [meta, setMeta] = React.useState<BenchmarkMetaResponse | null>(null);
  const [comparison, setComparison] = React.useState<BenchmarkCompareResponse | null>(null);
  const [isLoading, setIsLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [isSourceDrawerOpen, setIsSourceDrawerOpen] = React.useState(false);

  // Helper to sync query params to URL
  const updateQuery = (key: string, value: string) => {
    const current = new URLSearchParams(Array.from(searchParams.entries()));
    if (value === "all" || !value) {
      current.delete(key);
    } else {
      current.set(key, value);
    }
    const search = current.toString();
    const query = search ? `?${search}` : "";
    router.push(`${pathname}${query}`);
  };

  // 1. Load metadata once on mount
  React.useEffect(() => {
    let cancelled = false;
    async function loadMeta() {
      try {
        const metaRes = await fetch("/api/benchmarks/meta");
        if (metaRes.ok && !cancelled) {
          const metaData: BenchmarkMetaResponse = await metaRes.json();
          setMeta(metaData);
        }
      } catch {
        // Fallback options available in UI
      }
    }
    loadMeta();
    return () => {
      cancelled = true;
    };
  }, []);

  // 2. Load comparison data when filters change
  const fetchComparison = React.useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      params.set("year", selectedYear);
      params.set("measure", selectedMeasure);
      if (selectedSector !== "all") params.set("sector", selectedSector);
      if (selectedSizeBand !== "all") params.set("size_band", selectedSizeBand);

      const compRes = await fetch(`/api/benchmarks/compare?${params.toString()}`);
      if (!compRes.ok) {
        if (compRes.status === 403) {
          throw new Error("Viewing pay gap benchmarks is restricted for your role. Contact an administrator.");
        }
        throw new Error(`Failed to load benchmark comparison (HTTP ${compRes.status})`);
      }
      const compData: BenchmarkCompareResponse = await compRes.json();
      setComparison(compData);
    } catch (err: any) {
      setError(err?.message || "Failed to load benchmark reference distribution");
    } finally {
      setIsLoading(false);
    }
  }, [selectedYear, selectedSector, selectedSizeBand, selectedMeasure]);

  React.useEffect(() => {
    fetchComparison();
  }, [fetchComparison]);

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-8 p-4 sm:p-6 lg:p-8 max-w-7xl mx-auto">
          {/* ── Page Header ── */}
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-border pb-6">
            <div>
              <div className="flex items-center gap-2.5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10 text-primary">
                  <Scale className="h-5 w-5" aria-hidden="true" />
                </div>
                <div>
                  <h1 className="text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
                    Public Benchmarking
                  </h1>
                  <p className="text-sm text-muted-foreground">
                    UK Government Gender Pay Gap Service reference distribution & comparability
                  </p>
                </div>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setIsSourceDrawerOpen(true)}
                className="flex items-center gap-1.5 text-xs"
              >
                <Info className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Data source & licence</span>
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={fetchComparison}
                disabled={isLoading}
                className="flex items-center gap-1.5 text-xs"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? "animate-spin" : ""}`} aria-hidden="true" />
                <span>Refresh</span>
              </Button>
            </div>
          </div>

          {/* ── Controls Filter Bar ── */}
          <div className="rounded-xl border border-border bg-card p-4 shadow-sm space-y-4">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              <SlidersHorizontal className="h-4 w-4 text-primary" aria-hidden="true" />
              <span>Benchmark Filters & Measure</span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {/* Reporting Year */}
              <div>
                <label htmlFor="select-year" className="block text-xs font-medium text-foreground mb-1">
                  Reporting Year
                </label>
                <select
                  id="select-year"
                  value={selectedYear}
                  onChange={(e) => updateQuery("year", e.target.value)}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-xs text-foreground focus:outline-none focus:ring-2 focus:ring-primary"
                >
                  {(meta?.years || [2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017]).map((yr) => (
                    <option key={yr} value={yr}>
                      {yr} Snapshot
                    </option>
                  ))}
                </select>
              </div>

              {/* Sector (SIC Section) */}
              <div>
                <label htmlFor="select-sector" className="block text-xs font-medium text-foreground mb-1">
                  Industrial Sector (SIC Section)
                </label>
                <select
                  id="select-sector"
                  value={selectedSector}
                  onChange={(e) => updateQuery("sector", e.target.value)}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-xs text-foreground focus:outline-none focus:ring-2 focus:ring-primary"
                >
                  <option value="all">All Sectors (National Reference)</option>
                  {(meta?.sectors || []).map((sec) => (
                    <option key={sec} value={sec}>
                      {sec}
                    </option>
                  ))}
                </select>
              </div>

              {/* Size Band */}
              <div>
                <label htmlFor="select-size-band" className="block text-xs font-medium text-foreground mb-1">
                  Employer Size Band
                </label>
                <select
                  id="select-size-band"
                  value={selectedSizeBand}
                  onChange={(e) => updateQuery("size_band", e.target.value)}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-xs text-foreground focus:outline-none focus:ring-2 focus:ring-primary"
                >
                  <option value="all">All Size Bands</option>
                  {(meta?.size_bands || [
                    "250 to 499",
                    "500 to 999",
                    "1000 to 4999",
                    "5000 to 19,999",
                    "20,000 or more",
                    "Less than 250",
                  ]).map((sz) => (
                    <option key={sz} value={sz}>
                      {sz}
                    </option>
                  ))}
                </select>
              </div>

              {/* Measure Toggle: Median vs Mean */}
              <div>
                <span className="block text-xs font-medium text-foreground mb-1">Calculation Measure</span>
                <div className="flex rounded-lg border border-border p-0.5 bg-muted/40">
                  <button
                    type="button"
                    onClick={() => updateQuery("measure", "median")}
                    className={`flex-1 rounded-md py-1.5 text-xs font-semibold transition-all ${
                      selectedMeasure === "median"
                        ? "bg-primary text-primary-foreground shadow-sm"
                        : "text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    Median Hourly Gap
                  </button>
                  <button
                    type="button"
                    onClick={() => updateQuery("measure", "mean")}
                    className={`flex-1 rounded-md py-1.5 text-xs font-semibold transition-all ${
                      selectedMeasure === "mean"
                        ? "bg-primary text-primary-foreground shadow-sm"
                        : "text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    Mean Hourly Gap
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* ── Main Content Area ── */}
          {isLoading ? (
            <div className="space-y-6">
              <Skeleton className="h-64 w-full rounded-xl" />
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <Skeleton className="h-48 rounded-xl" />
                <Skeleton className="h-48 rounded-xl" />
              </div>
            </div>
          ) : error ? (
            <div className="rounded-xl border border-destructive/40 bg-destructive/5 p-6 text-center space-y-3">
              <AlertTriangle className="h-8 w-8 text-destructive mx-auto" aria-hidden="true" />
              <h2 className="text-base font-bold text-destructive">Benchmark Query Error</h2>
              <p className="text-xs text-muted-foreground max-w-md mx-auto">{error}</p>
              <Button size="sm" variant="outline" onClick={fetchComparison}>
                Try Again
              </Button>
            </div>
          ) : comparison?.benchmark_status === "insufficient_data" ? (
            <EmptyState
              icon={<ShieldAlert className="h-8 w-8 text-muted-foreground" />}
              title="Insufficient Reference Cohort (< 30 Employers)"
              description={
                "Fewer than 30 reporting UK employers meet the selected sector and size band criteria. To prevent identification and statistical skew, aggregate percentiles are suppressed. Try selecting 'All Sectors' or 'All Size Bands'."
              }
              action={
                <Button size="sm" onClick={() => router.push(pathname)}>
                  Reset to National Benchmark
                </Button>
              }
            />
          ) : comparison?.benchmark_percentiles ? (
            <div className="space-y-8">
              {/* Range Chart Component */}
              <HorizontalRangeChart
                percentiles={comparison.benchmark_percentiles}
                tenantValue={comparison.tenant_pay_gap}
                tenantStatus={comparison.tenant_status}
                percentileBand={comparison.percentile_band}
                measureLabel={selectedMeasure === "median" ? "Median" : "Mean"}
                sectorLabel={selectedSector !== "all" ? selectedSector : "All UK Sectors"}
                year={parseInt(selectedYear, 10)}
                nEmployers={comparison.benchmark_n_employers}
              />

              {/* Status Banner when Tenant Value is Suppressed */}
              {comparison.tenant_status === "suppressed" && (
                <div className="flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-900 dark:text-amber-200">
                  <ShieldAlert className="h-5 w-5 shrink-0 text-amber-600 dark:text-amber-400 mt-0.5" />
                  <div>
                    <span className="font-bold">Institution Pay Gap Suppressed by Privacy Floor: </span>
                    <span>
                      Your organization&apos;s pay gap is currently masked because one or more demographic subgroups do not
                      meet the minimum privacy threshold (k &ge; 5). In accordance with differential privacy principles,
                      no false-precision proxy value is displayed.
                    </span>
                  </div>
                </div>
              )}

              {/* ── Two Informational Cards: "How to Read" & "Not Like-for-Like" ── */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* How to Read This */}
                <div className="rounded-xl border border-border bg-card p-5 space-y-3">
                  <div className="flex items-center gap-2 text-sm font-bold text-foreground">
                    <HelpCircle className="h-4 w-4 text-primary" aria-hidden="true" />
                    <span>How to Read This Distribution</span>
                  </div>
                  <ul className="space-y-2 text-xs text-muted-foreground leading-relaxed list-disc list-inside">
                    <li>
                      <strong className="text-foreground">Percentiles:</strong> An employer at the 25th percentile (lower
                      quartile) has a smaller pay gap than 75% of reporting organizations.
                    </li>
                    <li>
                      <strong className="text-foreground">Median Tick:</strong> The national central tendency across all
                      reporting UK organizations with 250+ employees.
                    </li>
                    <li>
                      <strong className="text-foreground">Positive vs Negative:</strong> Positive percentages mean men earn
                      more; negative percentages mean women earn more; 0% represents pay parity.
                    </li>
                    <li>
                      <strong className="text-foreground">Categorical Position:</strong> Rather than reporting an arbitrary
                      ranking number, your institution is placed in a statistically robust percentile band (e.g. 25th to 50th
                      percentile).
                    </li>
                  </ul>
                </div>

                {/* Not Like-for-Like Prominent Notice */}
                <div className="rounded-xl border border-primary/20 bg-primary/5 p-5 space-y-3 dark:bg-primary/10">
                  <div className="flex items-center gap-2 text-sm font-bold text-primary">
                    <Info className="h-4 w-4" aria-hidden="true" />
                    <span>Not Like-for-Like: Comparability Differences</span>
                  </div>
                  <ul className="space-y-2 text-xs text-muted-foreground leading-relaxed">
                    {comparison.comparability.map((item, idx) => (
                      <li key={idx} className="flex items-start gap-1.5">
                        <span className="text-primary font-bold">•</span>
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>

                  <div className="mt-2 rounded-lg border border-border/60 bg-background/80 p-3 text-[11px] text-muted-foreground">
                    <strong className="text-foreground">Important:</strong> Benchmarking provides macro external context. It
                    does <span className="underline font-semibold">not</span> represent a standard of fairness, legal
                    compliance, or absence of pay discrimination.
                  </div>
                </div>
              </div>
            </div>
          ) : null}

          {/* ── Statutory Attribution Footer ── */}
          <footer className="pt-8 border-t border-border flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-muted-foreground">
            <div>
              <p>
                Contains public sector information licensed under the{" "}
                <a
                  href="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-medium text-foreground underline hover:text-primary"
                >
                  Open Government Licence v3.0 (OGL v3.0)
                </a>
                .
              </p>
              <p className="text-[11px] text-muted-foreground/80">
                Source: UK Government Gender Pay Gap Service • Database contains 94,000+ validated filings (2017–2025).
              </p>
            </div>

            <Button
              variant="outline"
              size="sm"
              onClick={() => setIsSourceDrawerOpen(true)}
              className="text-xs shrink-0"
            >
              Inspect Source & Methodology
            </Button>
          </footer>
        </div>

        {/* ── Source Metadata Drawer Modal ── */}
        {isSourceDrawerOpen && (
          <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm"
            role="dialog"
            aria-modal="true"
            aria-labelledby="source-drawer-title"
          >
            <div className="w-full max-w-xl rounded-2xl border border-border bg-card p-6 shadow-2xl text-card-foreground space-y-4 max-h-[85vh] overflow-y-auto">
              <div className="flex items-center justify-between border-b border-border pb-3">
                <div className="flex items-center gap-2">
                  <Scale className="h-5 w-5 text-primary" />
                  <h2 id="source-drawer-title" className="text-lg font-bold text-foreground">
                    UK Gender Pay Gap Reference Register
                  </h2>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setIsSourceDrawerOpen(false)}
                  className="h-8 w-8 p-0"
                  aria-label="Close dialog"
                >
                  ✕
                </Button>
              </div>

              <div className="space-y-3 text-xs text-muted-foreground">
                <p>
                  <strong className="text-foreground">Official Publisher:</strong> Government Equalities Office / Department
                  for Business and Trade, United Kingdom.
                </p>
                <p>
                  <strong className="text-foreground">Statutory Mandate:</strong> The Equality Act 2010 (Gender Pay Gap
                  Information) Regulations 2017. Requires all UK employers with 250 or more employees to publish annual
                  gender pay gap calculations.
                </p>
                <p>
                  <strong className="text-foreground">Licence:</strong> Open Government Licence v3.0. Permitted for public,
                  commercial, and research use with statutory attribution.
                </p>
                <p>
                  <strong className="text-foreground">Privacy & Data Minimisation:</strong>
                  Individual employer names, Company Numbers, and contact information are stripped during streaming ingestion.
                  The reference database retains only aggregate distribution variables (year, size band, derived SIC sector,
                  hourly gap percentages, and quartiles).
                </p>
                <p>
                  <strong className="text-foreground">Portal URL:</strong>{" "}
                  <a
                    href="https://gender-pay-gap.service.gov.uk"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-primary underline inline-flex items-center gap-0.5"
                  >
                    gender-pay-gap.service.gov.uk
                    <ExternalLink className="h-3 w-3" />
                  </a>
                </p>
              </div>

              <div className="pt-3 border-t border-border flex justify-end">
                <Button size="sm" onClick={() => setIsSourceDrawerOpen(false)}>
                  Close
                </Button>
              </div>
            </div>
          </div>
        )}
      </AppShell>
    </ProtectedRoute>
  );
}

export default function BenchmarksPage() {
  return (
    <React.Suspense fallback={<div className="p-8 text-sm text-text-muted">Loading benchmarks...</div>}>
      <BenchmarksContent />
    </React.Suspense>
  );
}
