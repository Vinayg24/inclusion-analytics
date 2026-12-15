"use client";

import * as React from "react";
import { useRouter, useSearchParams } from "next/navigation";
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Check,
  ChevronDown,
  ChevronUp,
  Copy,
  Info,
  Layers,
  LineChart,
  Lock,
  RefreshCw,
  RotateCcw,
  Sliders,
  Table as TableIcon,
  TrendingUp,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { AssumptionsDrawer } from "./assumptions-drawer";
import {
  SimulationRequest,
  SimulationResponse,
  YearlyProjection,
} from "@/types/simulation";

export interface ScenarioSimulatorProps {
  initialDimension?: "gender" | "ethnicity";
  initialFocalGroup?: string;
}

export function ScenarioSimulator({
  initialDimension = "gender",
  initialFocalGroup = "Female",
}: ScenarioSimulatorProps) {
  const router = useRouter();
  const searchParams = useSearchParams();

  // Read initial parameters from URL if present
  const paramPromo = searchParams.get("promo");
  const paramAtt = searchParams.get("att");
  const paramHire = searchParams.get("hire");
  const paramYears = searchParams.get("years");
  const paramDim = (searchParams.get("dim") as "gender" | "ethnicity") || initialDimension;
  const paramFocal = searchParams.get("focal") || initialFocalGroup;

  const [dimension, setDimension] = React.useState<"gender" | "ethnicity">(paramDim);
  const [focalGroup, setFocalGroup] = React.useState<string>(paramFocal);
  const [promotionGapPct, setPromotionGapPct] = React.useState<number>(
    paramPromo ? Number(paramPromo) : 0
  );
  const [attritionDeltaPct, setAttritionDeltaPct] = React.useState<number>(
    paramAtt ? Number(paramAtt) : 0
  );
  const [targetHiringPct, setTargetHiringPct] = React.useState<number | undefined>(
    paramHire !== null ? Number(paramHire) : undefined
  );
  const [years, setYears] = React.useState<number>(paramYears ? Number(paramYears) : 5);

  const [viewMode, setViewMode] = React.useState<"chart" | "table">("chart");
  const [isAssumptionsOpen, setIsAssumptionsOpen] = React.useState(false);
  const [copiedLink, setCopiedLink] = React.useState(false);

  const [data, setData] = React.useState<SimulationResponse | null>(null);
  const [isLoading, setIsLoading] = React.useState<boolean>(true);
  const [isGated, setIsGated] = React.useState<boolean>(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);

  // Fetch simulation results
  const fetchSimulation = React.useCallback(async () => {
    setIsLoading(true);
    setErrorMessage(null);
    setIsGated(false);

    try {
      const payload: SimulationRequest = {
        dimension,
        focal_group: focalGroup,
        years,
        promotion_gap_reduction_pct: promotionGapPct,
        attrition_delta_pct: attritionDeltaPct,
        target_hiring_pct: targetHiringPct,
        n_simulations: 500,
        seed: 42,
      };

      const res = await fetch("/api/simulate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        if (
          errorData.code === "SIMULATION_CAPABILITY_GATED" ||
          errorData.error === "SIMULATION_CAPABILITY_GATED" ||
          String(errorData.detail).includes("longitudinal") ||
          String(errorData.error).includes("longitudinal")
        ) {
          setIsGated(true);
          return;
        }
        setErrorMessage(errorData.detail || errorData.error || `Simulation request failed with status ${res.status}`);
        return;
      }

      const result: SimulationResponse = await res.json();
      setData(result);
    } catch (err) {
      setErrorMessage("Network error occurred while calculating simulation.");
    } finally {
      setIsLoading(false);
    }
  }, [dimension, focalGroup, years, promotionGapPct, attritionDeltaPct, targetHiringPct]);

  // Execute on parameter changes (immediate on mount, debounced on slider edits)
  const isFirstMount = React.useRef(true);
  React.useEffect(() => {
    if (isFirstMount.current) {
      isFirstMount.current = false;
      fetchSimulation();
      return;
    }
    const timer = setTimeout(() => {
      fetchSimulation();
    }, 200);
    return () => clearTimeout(timer);
  }, [fetchSimulation]);

  // Reset to Baseline
  const handleReset = () => {
    setPromotionGapPct(0);
    setAttritionDeltaPct(0);
    setTargetHiringPct(undefined);
    setYears(5);
  };

  // Copy shareable link
  const handleCopyLink = async () => {
    try {
      const params = new URLSearchParams();
      if (promotionGapPct > 0) params.set("promo", promotionGapPct.toString());
      if (attritionDeltaPct !== 0) params.set("att", attritionDeltaPct.toString());
      if (targetHiringPct !== undefined) params.set("hire", targetHiringPct.toString());
      if (years !== 5) params.set("years", years.toString());
      params.set("dim", dimension);
      params.set("focal", focalGroup);

      const url = `${window.location.origin}${window.location.pathname}?${params.toString()}`;
      await navigator.clipboard.writeText(url);
      setCopiedLink(true);
      setTimeout(() => setCopiedLink(false), 2000);
    } catch {
      // Ignore clipboard write failures
    }
  };

  // Capability Gated Screen
  if (isGated) {
    return (
      <div className="rounded-2xl border border-warning/40 bg-warning-soft/20 p-8 text-center space-y-4 max-w-2xl mx-auto my-8">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-warning-soft text-warning">
          <Lock className="h-6 w-6" aria-hidden="true" />
        </div>
        <div className="space-y-2">
          <h2 className="text-lg font-bold text-text-main">Scenario Simulator Gated</h2>
          <p className="text-xs text-text-muted leading-relaxed">
            Scenario projection requires longitudinal promotion and departure event tracking. The currently active dataset is a cross-sectional public survey which lacks longitudinal progression history.
          </p>
        </div>
        <div className="pt-2">
          <Button variant="outline" onClick={() => router.push("/dashboard")}>
            Return to Dashboard
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* 1. Permanent Transparency Banner */}
      <div
        role="note"
        aria-label="Forecast disclaimer"
        className="flex items-center justify-between gap-3 rounded-xl border border-border bg-canvas/80 px-4 py-2.5 text-xs text-text-muted shadow-2xs"
      >
        <div className="flex items-center gap-2">
          <Info className="h-4 w-4 text-primary shrink-0" aria-hidden="true" />
          <span className="font-semibold text-text-main">
            Illustrative scenario, not a forecast.
          </span>
          <span className="hidden sm:inline">
            Projects mathematical cohort transitions given chosen parameter interventions.
          </span>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setIsAssumptionsOpen(true)}
            className="h-7 text-xs font-medium text-primary hover:text-primary-dark"
          >
            <BookOpen className="mr-1.5 h-3.5 w-3.5" />
            View Assumptions
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={handleCopyLink}
            className="h-7 text-xs"
            aria-label="Share scenario as URL"
          >
            {copiedLink ? (
              <>
                <Check className="mr-1.5 h-3.5 w-3.5 text-success" />
                Copied!
              </>
            ) : (
              <>
                <Copy className="mr-1.5 h-3.5 w-3.5" />
                Share Link
              </>
            )}
          </Button>
        </div>
      </div>

      {/* 2. Interactive Control Sliders */}
      <div className="rounded-2xl border border-border bg-surface p-5 shadow-xs space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/80 pb-3">
          <div className="flex items-center gap-2">
            <Sliders className="h-4 w-4 text-primary" aria-hidden="true" />
            <h2 className="text-sm font-bold text-text-main">Adjust Intervention Assumptions</h2>
          </div>
          <Button
            variant="ghost"
            size="sm"
            onClick={handleReset}
            className="h-7 text-xs text-text-muted hover:text-text-main"
          >
            <RotateCcw className="mr-1.5 h-3 w-3" />
            Reset to Baseline
          </Button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {/* Slider A: Promotion Gap Reduction */}
          <div className="space-y-2">
            <div className="flex items-center justify-between text-xs">
              <label htmlFor="slider-promo" className="font-semibold text-text-main">
                Close Promotion-Rate Gap
              </label>
              <Badge variant="outline" className="text-xs font-mono font-bold text-primary">
                {promotionGapPct}%
              </Badge>
            </div>
            <input
              id="slider-promo"
              type="range"
              min="0"
              max="100"
              step="5"
              value={promotionGapPct}
              onChange={(e) => setPromotionGapPct(Number(e.target.value))}
              className="w-full accent-primary h-2 bg-canvas rounded-lg cursor-pointer"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={promotionGapPct}
              aria-valuetext={`${promotionGapPct}% promotion gap closed`}
            />
            <p className="text-[11px] text-text-muted">
              Closes {promotionGapPct}% of disparity with {data?.reference_group || "reference"} promotion rate.
            </p>
          </div>

          {/* Slider B: Attrition Shift */}
          <div className="space-y-2">
            <div className="flex items-center justify-between text-xs">
              <label htmlFor="slider-att" className="font-semibold text-text-main">
                Shift Focal Attrition Rate
              </label>
              <Badge
                variant="outline"
                className={`text-xs font-mono font-bold ${
                  attritionDeltaPct < 0 ? "text-success" : attritionDeltaPct > 0 ? "text-danger" : "text-text-muted"
                }`}
              >
                {attritionDeltaPct > 0 ? `+${attritionDeltaPct}%` : `${attritionDeltaPct}%`}
              </Badge>
            </div>
            <input
              id="slider-att"
              type="range"
              min="-10"
              max="10"
              step="0.5"
              value={attritionDeltaPct}
              onChange={(e) => setAttritionDeltaPct(Number(e.target.value))}
              className="w-full accent-primary h-2 bg-canvas rounded-lg cursor-pointer"
              aria-valuemin={-10}
              aria-valuemax={10}
              aria-valuenow={attritionDeltaPct}
              aria-valuetext={`${attritionDeltaPct} percentage point shift in attrition`}
            />
            <p className="text-[11px] text-text-muted">
              {attritionDeltaPct < 0
                ? `Reduces annual departures by ${Math.abs(attritionDeltaPct)} percentage points.`
                : attritionDeltaPct > 0
                ? `Increases annual departures by ${attritionDeltaPct} percentage points.`
                : "Maintains current baseline turnover rate."}
            </p>
          </div>

          {/* Slider C: Target Hiring Share */}
          <div className="space-y-2">
            <div className="flex items-center justify-between text-xs">
              <label htmlFor="slider-hire" className="font-semibold text-text-main">
                Target Hiring Mix
              </label>
              <Badge variant="outline" className="text-xs font-mono font-bold text-primary">
                {targetHiringPct !== undefined ? `${targetHiringPct}%` : "Baseline Mix"}
              </Badge>
            </div>
            <input
              id="slider-hire"
              type="range"
              min="0"
              max="100"
              step="5"
              value={targetHiringPct !== undefined ? targetHiringPct : (data?.assumptions?.baseline_hiring_mix[focalGroup] || 0.38) * 100}
              onChange={(e) => setTargetHiringPct(Number(e.target.value))}
              className="w-full accent-primary h-2 bg-canvas rounded-lg cursor-pointer"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={targetHiringPct !== undefined ? targetHiringPct : 38}
              aria-valuetext={`${targetHiringPct !== undefined ? targetHiringPct : 38}% hiring mix target`}
            />
            <p className="text-[11px] text-text-muted">
              Target share of incoming replacement hires allocated to {focalGroup}.
            </p>
          </div>

          {/* Slider D: Projection Horizon */}
          <div className="space-y-2">
            <div className="flex items-center justify-between text-xs">
              <label htmlFor="slider-years" className="font-semibold text-text-main">
                Projection Horizon
              </label>
              <Badge variant="default" className="text-xs font-mono font-bold text-primary">
                {years} {years === 1 ? "Year" : "Years"}
              </Badge>
            </div>
            <input
              id="slider-years"
              type="range"
              min="1"
              max="10"
              step="1"
              value={years}
              onChange={(e) => setYears(Number(e.target.value))}
              className="w-full accent-primary h-2 bg-canvas rounded-lg cursor-pointer"
              aria-valuemin={1}
              aria-valuemax={10}
              aria-valuenow={years}
              aria-valuetext={`${years} year projection horizon`}
            />
            <p className="text-[11px] text-text-muted">
              Simulation horizon in annual cycles (1 to 10 years).
            </p>
          </div>
        </div>
      </div>

      {/* 3. Projection Visualization: Chart or Table */}
      <div className="rounded-2xl border border-border bg-surface shadow-xs overflow-hidden">
        {/* Subheader & View Mode Toggles */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border p-4 sm:px-6 bg-canvas/30">
          <div>
            <div className="flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-primary" aria-hidden="true" />
              <h2 className="text-sm font-bold text-text-main">
                {focalGroup} Representation Trajectory ({years}-Year Horizon)
              </h2>
            </div>
            <p className="text-xs text-text-muted">
              Comparing policy scenario (solid line with 80% CI) against baseline counterfactual (dashed line)
            </p>
          </div>

          <div className="flex items-center gap-2">
            <div className="inline-flex rounded-lg border border-border bg-surface p-0.5 text-xs">
              <button
                type="button"
                onClick={() => setViewMode("chart")}
                className={`flex items-center gap-1.5 px-3 py-1 rounded-md font-medium transition-colors ${
                  viewMode === "chart"
                    ? "bg-primary text-on-primary shadow-xs"
                    : "text-text-muted hover:text-text-main"
                }`}
                aria-pressed={viewMode === "chart"}
              >
                <LineChart className="h-3.5 w-3.5" />
                Chart
              </button>
              <button
                type="button"
                onClick={() => setViewMode("table")}
                className={`flex items-center gap-1.5 px-3 py-1 rounded-md font-medium transition-colors ${
                  viewMode === "table"
                    ? "bg-primary text-on-primary shadow-xs"
                    : "text-text-muted hover:text-text-main"
                }`}
                aria-pressed={viewMode === "table"}
              >
                <TableIcon className="h-3.5 w-3.5" />
                Table
              </button>
            </div>
          </div>
        </div>

        {/* Visualization Body */}
        <div className="p-4 sm:p-6">
          {isLoading && !data ? (
            <div className="space-y-4 py-8">
              <Skeleton className="h-8 w-48 mx-auto" />
              <Skeleton className="h-64 w-full" />
            </div>
          ) : errorMessage ? (
            <div className="p-6 text-center text-xs text-danger space-y-2">
              <AlertTriangle className="h-6 w-6 mx-auto text-danger" />
              <p>{errorMessage}</p>
              <Button size="sm" variant="outline" onClick={fetchSimulation}>
                Retry Simulation
              </Button>
            </div>
          ) : data ? (
            viewMode === "chart" ? (
              /* SVG Chart View */
              <div className="space-y-4">
                <div className="relative h-72 w-full overflow-hidden">
                  <svg
                    viewBox="0 0 600 240"
                    className="h-full w-full overflow-visible"
                    role="img"
                    aria-label="Workforce representation trajectory comparison chart"
                  >
                    {/* Gridlines */}
                    {[0, 0.25, 0.5, 0.75, 1.0].map((v, idx) => {
                      const y = 200 - v * 160;
                      return (
                        <g key={idx}>
                          <line x1="40" y1={y} x2="580" y2={y} stroke="currentColor" strokeOpacity="0.1" />
                          <text x="32" y={y + 4} textAnchor="end" className="text-[10px] fill-text-muted">
                            {(v * 100).toFixed(0)}%
                          </text>
                        </g>
                      );
                    })}

                    {/* X-axis year labels */}
                    {data.scenario.map((s, idx) => {
                      const x = 50 + (idx / (data.scenario.length - 1)) * 520;
                      return (
                        <g key={idx}>
                          <line x1={x} y1="200" x2={x} y2="205" stroke="currentColor" strokeOpacity="0.2" />
                          <text x={x} y="220" textAnchor="middle" className="text-[10px] fill-text-muted">
                            {s.year === 0 ? "Today" : `Yr ${s.year}`}
                          </text>
                        </g>
                      );
                    })}

                    {/* Scenario 80% Uncertainty Band (Shaded Area between p10 and p90) */}
                    {(() => {
                      const pointsUpper = data.scenario.map((s, idx) => {
                        const x = 50 + (idx / (data.scenario.length - 1)) * 520;
                        const y = 200 - (s.representation_p90 || s.representation_median || 0) * 160;
                        return `${x},${y}`;
                      });
                      const pointsLower = data.scenario
                        .slice()
                        .reverse()
                        .map((s, idx) => {
                          const originalIdx = data.scenario.length - 1 - idx;
                          const x = 50 + (originalIdx / (data.scenario.length - 1)) * 520;
                          const y = 200 - (s.representation_p10 || s.representation_median || 0) * 160;
                          return `${x},${y}`;
                        });
                      const d = `M ${pointsUpper.join(" L ")} L ${pointsLower.join(" L ")} Z`;
                      return <path d={d} fill="currentColor" className="text-primary" fillOpacity="0.15" />;
                    })()}

                    {/* Baseline Line (Dashed) */}
                    {(() => {
                      const path = data.baseline
                        .map((b, idx) => {
                          const x = 50 + (idx / (data.baseline.length - 1)) * 520;
                          const y = 200 - (b.representation_median || 0) * 160;
                          return `${idx === 0 ? "M" : "L"} ${x} ${y}`;
                        })
                        .join(" ");
                      return (
                        <path
                          d={path}
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2"
                          strokeDasharray="4 4"
                          className="text-text-muted"
                        />
                      );
                    })()}

                    {/* Scenario Line (Solid) */}
                    {(() => {
                      const path = data.scenario
                        .map((s, idx) => {
                          const x = 50 + (idx / (data.scenario.length - 1)) * 520;
                          const y = 200 - (s.representation_median || 0) * 160;
                          return `${idx === 0 ? "M" : "L"} ${x} ${y}`;
                        })
                        .join(" ");
                      return <path d={path} fill="none" stroke="currentColor" strokeWidth="2.5" className="text-primary" />;
                    })()}

                    {/* Baseline Markers */}
                    {data.baseline.map((b, idx) => {
                      const x = 50 + (idx / (data.baseline.length - 1)) * 520;
                      const y = 200 - (b.representation_median || 0) * 160;
                      return <circle key={`b-${idx}`} cx={x} cy={y} r="3" className="fill-surface stroke-text-muted stroke-2" />;
                    })}

                    {/* Scenario Markers */}
                    {data.scenario.map((s, idx) => {
                      const x = 50 + (idx / (data.scenario.length - 1)) * 520;
                      const y = 200 - (s.representation_median || 0) * 160;
                      return <circle key={`s-${idx}`} cx={x} cy={y} r="3.5" className="fill-primary stroke-surface stroke-2" />;
                    })}
                  </svg>
                </div>

                {/* Accessible Legend */}
                <div className="flex flex-wrap items-center justify-center gap-6 pt-2 text-xs border-t border-border">
                  <div className="flex items-center gap-2">
                    <span className="h-0.5 w-5 bg-text-muted border-t-2 border-dashed border-text-muted" />
                    <span className="text-text-muted">Baseline (&quot;If Nothing Changes&quot;)</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="h-1 w-5 bg-primary rounded-full" />
                    <span className="font-semibold text-text-main">Policy Scenario (Median)</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="h-3 w-5 bg-primary/20 rounded-xs border border-primary/40" />
                    <span className="text-text-muted">80% Uncertainty Band (p10 to p90)</span>
                  </div>
                </div>
              </div>
            ) : (
              /* High-Contrast Table View */
              <div className="overflow-x-auto rounded-lg border border-border">
                <table className="w-full text-left border-collapse" aria-label="Yearly representation projections table">
                  <thead>
                    <tr className="border-b border-border bg-canvas text-[11px] font-semibold text-text-muted">
                      <th scope="col" className="p-3">Timeline</th>
                      <th scope="col" className="p-3">Baseline Median</th>
                      <th scope="col" className="p-3 text-primary">Scenario Median</th>
                      <th scope="col" className="p-3">Scenario 80% Band</th>
                      <th scope="col" className="p-3">Focal Staff</th>
                      <th scope="col" className="p-3">Total Staff</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border text-xs">
                    {data.scenario.map((scen, idx) => {
                      const base = data.baseline[idx];
                      return (
                        <tr key={idx} className="hover:bg-canvas/40 transition-colors">
                          <td className="p-3 font-semibold text-text-main">
                            {scen.year === 0 ? "Current (Baseline)" : `Year ${scen.year}`}
                          </td>
                          <td className="p-3 font-mono text-text-muted">
                            {base?.suppressed ? "Suppressed (< 5)" : `${((base?.representation_median || 0) * 100).toFixed(1)}%`}
                          </td>
                          <td className="p-3 font-mono font-bold text-primary">
                            {scen.suppressed ? "Suppressed (< 5)" : `${((scen.representation_median || 0) * 100).toFixed(1)}%`}
                          </td>
                          <td className="p-3 font-mono text-text-muted">
                            {scen.suppressed
                              ? "—"
                              : `[${((scen.representation_p10 || 0) * 100).toFixed(1)}%, ${((scen.representation_p90 || 0) * 100).toFixed(1)}%]`}
                          </td>
                          <td className="p-3 text-text-main">
                            {scen.suppressed ? "< 5" : scen.focal_headcount_median}
                          </td>
                          <td className="p-3 text-text-muted">
                            {scen.total_headcount_median}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )
          ) : null}
        </div>
      </div>

      {/* 4. Level Breakdown Comparison */}
      {data && (
        <div className="rounded-2xl border border-border bg-surface p-5 shadow-xs space-y-4">
          <div className="flex items-center gap-2 border-b border-border/80 pb-3">
            <Layers className="h-4 w-4 text-primary" aria-hidden="true" />
            <h2 className="text-sm font-bold text-text-main">
              Projected Representation by Job Level (Year {years})
            </h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
            {data.scenario[data.scenario.length - 1].levels.map((lvl, idx) => {
              const baseLvl = data.baseline[data.baseline.length - 1].levels[idx];
              const scenPct = lvl.representation_median !== null ? (lvl.representation_median * 100).toFixed(1) : null;
              const basePct = baseLvl?.representation_median !== null ? (baseLvl.representation_median * 100).toFixed(1) : null;

              return (
                <div key={idx} className="rounded-xl border border-border bg-canvas/40 p-4 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-xs text-text-main">{lvl.level}</span>
                    {lvl.suppressed ? (
                      <Badge variant="outline" className="text-[10px] text-text-muted">
                        Suppressed (&lt; 5)
                      </Badge>
                    ) : (
                      <Badge variant="outline" className="text-xs font-mono font-bold text-primary">
                        {scenPct}%
                      </Badge>
                    )}
                  </div>
                  {!lvl.suppressed && (
                    <div className="flex items-center justify-between text-[11px] text-text-muted pt-1">
                      <span>Baseline: {basePct}%</span>
                      <span>
                        {lvl.focal_headcount_median} / {lvl.total_headcount_median} staff
                      </span>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Assumptions Drawer Modal */}
      {data && (
        <AssumptionsDrawer
          isOpen={isAssumptionsOpen}
          onClose={() => setIsAssumptionsOpen(false)}
          assumptions={data.assumptions}
          notModelled={data.not_modelled}
          focalGroup={focalGroup}
          referenceGroup={data.reference_group}
        />
      )}
    </div>
  );
}

