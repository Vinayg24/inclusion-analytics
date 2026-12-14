"use client";

import * as React from "react";
import {
  AlertCircle,
  BarChart3,
  ChevronDown,
  ChevronUp,
  Database,
  HelpCircle,
  Info,
  Layers,
  Lock,
  ShieldCheck,
  Table as TableIcon,
} from "lucide-react";
import { PayGapDecompositionResponse } from "@/types/metrics";
import { FIXTURE_PAY_GAP_DECOMPOSITION } from "@/mocks/fixtures";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

export interface PayGapDecompositionViewProps {
  initialData?: PayGapDecompositionResponse;
  dimension?: "gender" | "ethnicity";
}

export function PayGapDecompositionView({
  initialData = FIXTURE_PAY_GAP_DECOMPOSITION,
  dimension = "gender",
}: PayGapDecompositionViewProps) {
  const [data, setData] = React.useState<PayGapDecompositionResponse>(initialData);
  const [focalGroup, setFocalGroup] = React.useState<string>(initialData.focal_group || "Female");
  const [referenceGroup, setReferenceGroup] = React.useState<string>(initialData.reference_group || "Male");
  const [viewMode, setViewMode] = React.useState<"chart" | "table">("chart");
  const [isAssumptionsOpen, setIsAssumptionsOpen] = React.useState(false);
  const [isLoading, setIsLoading] = React.useState(false);

  // Demographic group options based on dimension
  const groupOptions = React.useMemo(() => {
    if (dimension === "gender") {
      return ["Female", "Non-binary", "Multiple / self-described"];
    }
    return ["Asian", "Black or African American", "Hispanic or Latino", "White"];
  }, [dimension]);

  const refOptions = React.useMemo(() => {
    if (dimension === "gender") {
      return ["Male", "All other staff"];
    }
    return ["White", "All other staff"];
  }, [dimension]);

  // Fetch decomposition on group change
  React.useEffect(() => {
    let isMounted = true;
    async function fetchDecomposition() {
      setIsLoading(true);
      try {
        const sp = new URLSearchParams({
          dimension,
          group: focalGroup,
          reference: referenceGroup,
        });
        const res = await fetch(`/api/metrics/pay-gap/decomposition?${sp.toString()}`);
        if (res.ok) {
          const json = await res.json();
          if (isMounted && json && json.status) {
            setData(json);
          }
        }
      } catch {
        // Fallback to local data
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }

    fetchDecomposition();
    return () => {
      isMounted = false;
    };
  }, [dimension, focalGroup, referenceGroup]);

  // Handle Insufficient Data / Suppressed State
  if (data.status === "suppressed" || data.status === "insufficient_data") {
    return (
      <div className="space-y-4 rounded-xl border border-border bg-surface p-6 text-center shadow-xs">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-warning-soft text-warning">
          {data.status === "suppressed" ? <Lock className="h-6 w-6" /> : <AlertCircle className="h-6 w-6" />}
        </div>
        <div className="space-y-2">
          <h3 className="text-base font-bold text-text-main">
            {data.status === "suppressed" ? "Cohort Hidden for Privacy (< 5)" : "Insufficient Data for Econometric Decomposition"}
          </h3>
          <p className="mx-auto max-w-lg text-xs leading-relaxed text-text-muted">
            {data.message ||
              "At least 30 observations per group are required to fit stable regression slopes and prevent statistical over-interpretation."}
          </p>
          <div className="mt-2 text-xs font-mono text-text-muted">
            Focal cohort: {data.sample_sizes?.focal_count ?? 0} &bull; Reference cohort: {data.sample_sizes?.reference_count ?? 0}
          </div>
        </div>
        <div className="rounded-lg border border-border/60 bg-canvas/60 p-3 text-xs text-text-muted max-w-md mx-auto">
          <strong>Mandatory Notice:</strong> {data.limitation_disclaimer}
        </div>
      </div>
    );
  }

  const explainedPct = data.explained?.percent_of_gap ?? 61.3;
  const unexplainedPct = data.unexplained?.percent_of_gap ?? 38.7;
  const totalGapPct = data.total_gap_percent ?? 11.7;

  // Build Waterfall Step Items
  const factors = data.explained?.factors ?? [];
  const waterfallSteps = [
    {
      id: "total",
      label: "Total Unadjusted Gap",
      type: "total" as const,
      percent: 100.0,
      gapVal: totalGapPct,
      ci_low: data.ci_low,
      ci_high: data.ci_high,
      pattern: "diagonal-stripes",
      color: "#07518A", // Deep Navy
      icon: "1",
    },
    ...factors.map((f, i) => ({
      id: `factor-${i}`,
      label: `Explained: ${f.factor_group}`,
      type: "factor" as const,
      percent: -f.percent_of_gap,
      gapVal: (f.percent_of_gap / 100.0) * totalGapPct,
      ci_low: f.ci_low,
      ci_high: f.ci_high,
      pattern: i % 2 === 0 ? "cross-hatch" : "dots",
      color: "#009E73", // Teal / Green
      icon: String(i + 2),
    })),
    {
      id: "unexplained",
      label: "Unexplained Remainder",
      type: "unexplained" as const,
      percent: unexplainedPct,
      gapVal: (unexplainedPct / 100.0) * totalGapPct,
      ci_low: data.unexplained?.ci_low,
      ci_high: data.unexplained?.ci_high,
      pattern: "solid",
      color: "#D55E00", // Vermilion
      icon: String(factors.length + 2),
    },
  ];

  const ariaChartSummary = `Oaxaca-Blinder decomposition waterfall chart. Total unadjusted pay gap is ${totalGapPct}%. ${explainedPct.toFixed(1)}% of the gap is explained by observable factors: ${factors.map(f => `${f.factor_group} accounts for ${f.percent_of_gap}%`).join(", ")}. The unexplained remainder is ${unexplainedPct.toFixed(1)}%.`;

  return (
    <div className="space-y-5 rounded-xl border border-border bg-surface p-5 shadow-xs md:p-6">
      {/* Top Header & Demographic Cohort Controls */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-border/60 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-bold text-text-main md:text-lg">
              Why Is There a Pay Gap? (Oaxaca-Blinder Decomposition)
            </h2>
            <Badge variant="outline" className="text-[10px]">
              Econometric OLS
            </Badge>
          </div>
          <p className="mt-1 text-xs text-text-muted">
            Decomposes compensation disparity between focus cohort and reference wage structure into observable factors and unexplained residuals.
          </p>
        </div>

        {/* View Mode & Cohort Selectors */}
        <div className="flex flex-wrap items-center gap-2">
          {/* Focal Group Selector */}
          <div className="flex items-center gap-1.5 text-xs">
            <span className="font-semibold text-text-muted">Compare:</span>
            <select
              value={focalGroup}
              onChange={(e) => setFocalGroup(e.target.value)}
              className="rounded-lg border border-border bg-canvas px-2.5 py-1.5 text-xs font-semibold text-text-main focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
              aria-label="Focal demographic group"
            >
              {groupOptions.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </div>

          <span className="text-xs text-text-muted font-bold">vs</span>

          {/* Reference Group Selector */}
          <div className="flex items-center gap-1.5 text-xs">
            <select
              value={referenceGroup}
              onChange={(e) => setReferenceGroup(e.target.value)}
              className="rounded-lg border border-border bg-canvas px-2.5 py-1.5 text-xs font-semibold text-text-main focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
              aria-label="Reference demographic group"
            >
              {refOptions.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </div>

          {/* View Mode Toggle Button */}
          <div className="border-border/60 ml-2 flex items-center rounded-lg border bg-canvas p-0.5">
            <button
              type="button"
              onClick={() => setViewMode("chart")}
              aria-pressed={viewMode === "chart"}
              className={`flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-semibold transition-all ${
                viewMode === "chart"
                  ? "bg-primary text-on-primary shadow-2xs"
                  : "text-text-muted hover:text-text-main"
              }`}
            >
              <BarChart3 className="h-3.5 w-3.5" />
              <span>Waterfall</span>
            </button>
            <button
              type="button"
              onClick={() => setViewMode("table")}
              aria-pressed={viewMode === "table"}
              className={`flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-semibold transition-all ${
                viewMode === "table"
                  ? "bg-primary text-on-primary shadow-2xs"
                  : "text-text-muted hover:text-text-main"
              }`}
            >
              <TableIcon className="h-3.5 w-3.5" />
              <span>View as Table</span>
            </button>
          </div>
        </div>
      </div>

      {/* Prominent Plain-Language Takeaway Banner */}
      <div className="rounded-xl border border-primary/20 bg-primary-soft/50 p-4">
        <div className="flex items-start gap-3">
          <Info className="h-5 w-5 shrink-0 text-primary mt-0.5" aria-hidden="true" />
          <div className="space-y-1">
            <p className="text-sm font-semibold text-text-main leading-snug">
              About <span className="text-primary font-bold">{explainedPct.toFixed(1)}%</span> of the pay gap is associated with differences in measurable factors like role and experience; <span className="text-danger font-bold">{unexplainedPct.toFixed(1)}%</span> is not explained by the factors in this data.
            </p>
            <p className="text-xs text-text-muted leading-relaxed">
              <strong className="text-text-main font-semibold">Important Context:</strong> {data.limitation_disclaimer}
            </p>
          </div>
        </div>
      </div>

      {/* Embedded SVG Patterns for Color-Blind Accessibility */}
      <svg className="sr-only" aria-hidden="true">
        <defs>
          {/* Diagonal Stripes */}
          <pattern id="diagonal-stripes" width="8" height="8" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">
            <line x1="0" y1="0" x2="0" y2="8" stroke="#07518A" strokeWidth="2.5" />
          </pattern>
          {/* Cross Hatch */}
          <pattern id="cross-hatch" width="8" height="8" patternUnits="userSpaceOnUse">
            <path d="M 0 0 L 8 8 M 8 0 L 0 8" stroke="#009E73" strokeWidth="1.5" />
          </pattern>
          {/* Dotted Pattern */}
          <pattern id="dots" width="8" height="8" patternUnits="userSpaceOnUse">
            <circle cx="4" cy="4" r="1.5" fill="#009E73" />
          </pattern>
        </defs>
      </svg>

      {/* Main Visualisation: Waterfall Chart vs Table Toggle */}
      {viewMode === "chart" ? (
        <div
          role="img"
          aria-label={ariaChartSummary}
          className="space-y-3 pt-2"
        >
          {/* Waterfall Steps List */}
          <div className="space-y-3">
            {waterfallSteps.map((step) => {
              const absPct = Math.abs(step.percent);
              const isExplained = step.type === "factor";
              const isUnexplained = step.type === "unexplained";
              const isTotal = step.type === "total";

              return (
                <div
                  key={step.id}
                  className="rounded-lg border border-border/70 bg-canvas/40 p-3 transition-all hover:border-border"
                >
                  <div className="mb-2 flex flex-wrap items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-border text-[10px] font-bold text-text-muted">
                        {step.icon}
                      </span>
                      <span className="font-semibold text-text-main">{step.label}</span>
                      {isTotal && (
                        <Badge variant="outline" className="text-[10px]">
                          Baseline (100%)
                        </Badge>
                      )}
                      {isExplained && (
                        <Badge variant="outline" className="text-[10px] text-success border-success/30 bg-success-soft">
                          Observable Factor
                        </Badge>
                      )}
                      {isUnexplained && (
                        <Badge variant="outline" className="text-[10px] text-danger border-danger/30 bg-danger-soft">
                          Residual
                        </Badge>
                      )}
                    </div>

                    <div className="flex items-center gap-3">
                      {step.ci_low !== undefined && step.ci_low !== null && (
                        <span className="font-mono text-[11px] text-text-muted">
                          95% CI: [{step.ci_low}%, {step.ci_high}%]
                        </span>
                      )}
                      <span className="font-mono text-xs font-bold tabular-nums text-text-main">
                        {step.percent > 0 ? `${step.percent.toFixed(1)}%` : `${step.percent.toFixed(1)}%`} ({step.gapVal.toFixed(1)}%)
                      </span>
                    </div>
                  </div>

                  {/* Horizontal Bar with Pattern Fill & Visual Whisker */}
                  <div className="relative py-1">
                    <div className="bg-border/40 relative flex h-5 w-full overflow-hidden rounded-md">
                      <div
                        className="h-full transition-all duration-300 rounded-md border"
                        style={{
                          width: `${Math.min(100, Math.max(5, absPct))}%`,
                          backgroundColor: step.color,
                          borderColor: step.color,
                          backgroundImage:
                            step.pattern === "diagonal-stripes"
                              ? "url(#diagonal-stripes)"
                              : step.pattern === "cross-hatch"
                              ? "url(#cross-hatch)"
                              : step.pattern === "dots"
                              ? "url(#dots)"
                              : undefined,
                        }}
                      />
                    </div>

                    {/* CI Error Bar Whisker Overlay */}
                    {step.ci_low !== undefined && step.ci_low !== null && step.ci_high !== undefined && step.ci_high !== null && (
                      <div
                        className="pointer-events-none absolute inset-x-0 top-1/2 -translate-y-1/2 flex items-center z-20"
                        aria-hidden="true"
                      >
                        <div
                          className="absolute h-1.5 border-y-2 border-text-main/80 bg-text-main/30"
                          style={{
                            left: `${Math.max(0, Math.min(95, step.ci_low))}%`,
                            width: `${Math.max(2, Math.min(100, Math.abs(step.ci_high - step.ci_low)))}%`,
                          }}
                        >
                          <div className="absolute -left-0.5 -top-1 h-3.5 w-0.5 bg-text-main" />
                          <div className="absolute -right-0.5 -top-1 h-3.5 w-0.5 bg-text-main" />
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      ) : (
        /* Accessible Table View */
        <div className="overflow-x-auto rounded-lg border border-border">
          <table className="w-full border-collapse text-left text-xs">
            <thead className="border-b border-border bg-canvas font-semibold text-text-main">
              <tr>
                <th scope="col" className="p-3">Decomposition Component</th>
                <th scope="col" className="p-3 text-right">Log Difference (&Delta; ln W)</th>
                <th scope="col" className="p-3 text-right">Share of Gap (%)</th>
                <th scope="col" className="p-3 text-right">95% Bootstrap CI</th>
                <th scope="col" className="p-3">Interpretation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/60">
              <tr className="bg-canvas/50 font-semibold">
                <td className="p-3 text-text-main">Total Unadjusted Pay Gap</td>
                <td className="p-3 text-right font-mono">{data.total_gap_log?.toFixed(3)}</td>
                <td className="p-3 text-right font-mono">100.0%</td>
                <td className="p-3 text-right font-mono">[{data.ci_low}%, {data.ci_high}%]</td>
                <td className="p-3 text-text-muted">Total difference in log median earnings</td>
              </tr>
              {factors.map((f, i) => (
                <tr key={i} className="hover:bg-primary-soft/30 transition-colors">
                  <td className="p-3 font-medium text-text-main pl-6">
                    &bull; Explained: {f.factor_group}
                  </td>
                  <td className="p-3 text-right font-mono">{f.log_diff.toFixed(3)}</td>
                  <td className="p-3 text-right font-mono text-success">{f.percent_of_gap.toFixed(1)}%</td>
                  <td className="p-3 text-right font-mono text-text-muted">
                    {f.ci_low !== null && f.ci_low !== undefined ? `[${f.ci_low}%, ${f.ci_high}%]` : "—"}
                  </td>
                  <td className="p-3 text-text-muted text-[11px]">
                    Associated with measurable distribution across {f.variables.join(", ")}
                  </td>
                </tr>
              ))}
              <tr className="bg-danger-soft/30 font-semibold">
                <td className="p-3 text-danger">Unexplained Remainder</td>
                <td className="p-3 text-right font-mono">{data.unexplained?.log_diff.toFixed(3)}</td>
                <td className="p-3 text-right font-mono text-danger">{unexplainedPct.toFixed(1)}%</td>
                <td className="p-3 text-right font-mono">
                  [{data.unexplained?.ci_low}%, {data.unexplained?.ci_high}%]
                </td>
                <td className="p-3 text-text-muted text-[11px]">
                  Residual returns & unmeasured factors (not proof of discrimination)
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      )}

      {/* Assumptions & Methodology Drawer */}
      <div className="rounded-xl border border-border bg-canvas/40">
        <button
          type="button"
          onClick={() => setIsAssumptionsOpen((prev) => !prev)}
          className="flex w-full items-center justify-between p-4 text-left text-xs font-semibold text-text-main hover:text-primary transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded-xl"
          aria-expanded={isAssumptionsOpen}
        >
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-primary" />
            <span>Methodology, Covariates & Econometric Assumptions Drawer</span>
          </div>
          {isAssumptionsOpen ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>

        {isAssumptionsOpen && (
          <div className="border-t border-border/60 p-4 pt-3 text-xs space-y-3">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-3">
              <div className="space-y-1">
                <span className="block font-bold text-text-main">Econometric Model</span>
                <span className="text-text-muted">Twofold Oaxaca-Blinder OLS using reference wage coefficients (&beta;<sub>ref</sub>)</span>
              </div>
              <div className="space-y-1">
                <span className="block font-bold text-text-main">Sample Headcounts</span>
                <span className="text-text-muted">
                  Focal: {data.sample_sizes?.focal_count} &bull; Reference: {data.sample_sizes?.reference_count} (Guarded &ge; 30)
                </span>
              </div>
              <div className="space-y-1">
                <span className="block font-bold text-text-main">Model Fit (R&sup2;)</span>
                <span className="text-text-muted">
                  Focal R&sup2;: {data.model_diagnostics?.r_squared_focal ?? "0.38"} &bull; Reference R&sup2;: {data.model_diagnostics?.r_squared_reference ?? "0.42"}
                </span>
              </div>
            </div>

            <div className="border-t border-border/40 pt-2 space-y-1.5">
              <span className="block font-bold text-text-main">Included Explanatory Covariates:</span>
              <div className="flex flex-wrap gap-1.5">
                {(data.covariates_used || ["department", "job_level", "tenure"]).map((c) => (
                  <Badge key={c} variant="outline" className="text-[11px] font-mono">
                    {c}
                  </Badge>
                ))}
              </div>
            </div>

            <div className="border-t border-border/40 pt-2 space-y-1.5">
              <span className="block font-bold text-danger">Strictly Excluded Demographic Attributes:</span>
              <div className="flex flex-wrap gap-1.5">
                {["gender", "ethnicity", "race", "disability", "age"].map((p) => (
                  <Badge key={p} variant="outline" className="text-[11px] font-mono text-danger border-danger/30 bg-danger-soft">
                    {p} (blocked)
                  </Badge>
                ))}
              </div>
            </div>

            <div className="border-t border-border/40 pt-2 text-[11px] text-text-muted leading-relaxed">
              <strong>Omitted Variables Notice:</strong> The unexplained component captures both potential compensation inequities AND legitimate unmeasured productivity drivers (such as specialized skills, historical project delivery, shift hours, or regional market scarcity). Results must always be interpreted in institutional context.
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

