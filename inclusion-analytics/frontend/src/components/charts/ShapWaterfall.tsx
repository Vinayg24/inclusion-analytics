"use client";

import * as React from "react";
import {
  ArrowDown,
  ArrowUp,
  HelpCircle,
  Info,
  ShieldCheck,
  Table as TableIcon,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { ChartCard } from "@/components/ui/chart-card";
import {
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { WaterfallStep } from "@/types/ml";

export interface ShapWaterfallProps {
  waterfall: WaterfallStep[];
  baseValue: number;
  finalScore: number;
  activeFactorFeature?: string | null;
  onSelectFactor?: (feature: string | null) => void;
  className?: string;
}

export function ShapWaterfall({
  waterfall,
  baseValue,
  finalScore,
  activeFactorFeature,
  onSelectFactor,
  className,
}: ShapWaterfallProps) {
  const [focusedIndex, setFocusedIndex] = React.useState<number | null>(null);
  const [isReducedMotion, setIsReducedMotion] = React.useState(false);

  // Check prefers-reduced-motion
  React.useEffect(() => {
    if (typeof window !== "undefined") {
      const mediaQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
      setIsReducedMotion(mediaQuery.matches);
      const listener = (e: MediaQueryListEvent) => setIsReducedMotion(e.matches);
      mediaQuery.addEventListener("change", listener);
      return () => mediaQuery.removeEventListener("change", listener);
    }
  }, []);

  // Compute maximum risk value for scaling (min 0%, max at least 60% or highest point)
  const maxVal = React.useMemo(() => {
    let m = Math.max(0.6, finalScore, baseValue);
    for (const step of waterfall) {
      m = Math.max(m, step.start, step.end);
    }
    return Math.ceil((m + 0.08) * 10) / 10; // round up to nearest 10% with headroom
  }, [waterfall, finalScore, baseValue]);

  // Chart layout dimensions
  const height = 360;
  const paddingLeft = 140; // label margin on left
  const paddingRight = 60;
  const paddingTop = 32;
  const paddingBottom = 48;
  const width = 760;

  const chartWidth = width - paddingLeft - paddingRight;
  const stepHeight = Math.max(
    28,
    Math.min(38, (height - paddingTop - paddingBottom) / waterfall.length)
  );

  const scaleX = (val: number) => {
    const clamped = Math.max(0, Math.min(maxVal, val));
    return paddingLeft + (clamped / maxVal) * chartWidth;
  };

  const takeaway = `Starting from an institutional baseline of ${(baseValue * 100).toFixed(1)}%, observed factors net a predicted turnover probability of ${(finalScore * 100).toFixed(1)}%.`;

  // Accessible Table Alternative content
  const tableContent = (
    <TableContainer>
      <Table aria-label="Waterfall attribution step breakdown">
        <TableHeader>
          <TableRow>
            <TableHead>Attribution Step</TableHead>
            <TableHead>Direction & Pattern</TableHead>
            <TableHead className="text-right">Risk Impact (Delta)</TableHead>
            <TableHead className="text-right">Cumulative Probability</TableHead>
            <TableHead>Statistical Context</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {waterfall.map((step, idx) => {
            const isRaise = step.direction === "increases_risk";
            const isBase = step.direction === "base";
            const isFinal = step.direction === "final";
            return (
              <TableRow key={idx}>
                <TableCell className="font-semibold text-text-main">{step.label}</TableCell>
                <TableCell>
                  {isBase ? (
                    <Badge variant="default">Baseline</Badge>
                  ) : isFinal ? (
                    <Badge variant="primary">Final Net Risk</Badge>
                  ) : isRaise ? (
                    <span className="inline-flex items-center gap-1.5 font-bold text-[#D55E00]">
                      <ArrowUp className="h-4 w-4" aria-hidden="true" />+ Increases Risk (Striped
                      Pattern)
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1.5 font-bold text-primary dark:text-[#7FB8E6]">
                      <ArrowDown className="h-4 w-4" aria-hidden="true" />- Decreases Risk (Solid
                      Fill)
                    </span>
                  )}
                </TableCell>
                <TableCell className="text-right font-bold tabular-nums">
                  {isBase
                    ? `${(step.end * 100).toFixed(1)}%`
                    : isRaise
                      ? `+${(step.delta * 100).toFixed(1)}%`
                      : `-${(Math.abs(step.delta) * 100).toFixed(1)}%`}
                </TableCell>
                <TableCell className="text-right font-semibold tabular-nums">
                  {(step.end * 100).toFixed(1)}%
                </TableCell>
                <TableCell className="text-xs text-text-muted">
                  {step.plain_text || "Statistical association observed in dataset."}
                </TableCell>
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </TableContainer>
  );

  return (
    <ChartCard
      title="Attribution Breakdown (SHAP Waterfall)"
      takeaway={takeaway}
      tableContent={tableContent}
      className={className}
    >
      <div className="flex flex-col gap-3">
        {/* Visual Accessibility Legend */}
        <div
          role="region"
          aria-label="Waterfall Chart Legend"
          className="border-border/60 flex flex-wrap items-center gap-4 rounded-lg border bg-surface px-3 py-2 text-xs text-text-muted"
        >
          <span className="font-semibold text-text-main">Legend:</span>

          {/* Raises risk: Color-blind safe #D55E00 + diagonal stripes + (+) label + up arrow */}
          <div className="flex items-center gap-1.5">
            <span
              className="inline-block h-3.5 w-6 rounded border border-[#B34700]"
              style={{
                backgroundColor: "#D55E00",
                backgroundImage:
                  "repeating-linear-gradient(45deg, transparent, transparent 3px, rgba(255,255,255,0.4) 3px, rgba(255,255,255,0.4) 6px)",
              }}
              aria-hidden="true"
            />
            <span className="flex items-center gap-0.5 font-semibold text-text-main">
              <ArrowUp className="h-3 w-3 text-[#D55E00]" aria-hidden="true" />
              <span>[+] Raises Risk</span>
            </span>
          </div>

          {/* Lowers risk: Solid blue + (-) label + down arrow */}
          <div className="flex items-center gap-1.5">
            <span
              className="inline-block h-3.5 w-6 rounded border border-primary bg-[#07518A] dark:bg-[#7FB8E6]"
              aria-hidden="true"
            />
            <span className="flex items-center gap-0.5 font-semibold text-text-main">
              <ArrowDown className="h-3 w-3 text-primary dark:text-[#7FB8E6]" aria-hidden="true" />
              <span>[-] Lowers Risk</span>
            </span>
          </div>

          {/* Baseline */}
          <div className="flex items-center gap-1.5">
            <span
              className="inline-block h-3.5 w-6 rounded border border-border bg-slate-400 dark:bg-slate-600"
              aria-hidden="true"
            />
            <span>[=] Baseline Rate</span>
          </div>

          <span className="ml-auto text-[11px] italic text-text-muted">
            Tab or click bars to inspect factors
          </span>
        </div>

        {/* SVG Waterfall Visual Representation */}
        <div className="relative w-full overflow-x-auto pb-2">
          <svg
            role="group"
            aria-roledescription="chart"
            aria-label={`Attribution waterfall chart from ${(baseValue * 100).toFixed(1)}% base rate to ${(finalScore * 100).toFixed(1)}% final turnover probability.`}
            viewBox={`0 0 ${width} ${height}`}
            className="h-auto w-full min-w-[620px] max-w-full select-none"
          >
            <defs>
              {/* Accessible Diagonal Stripe Pattern for Risk Increases */}
              <pattern
                id="diagonal-stripe-raise"
                width="8"
                height="8"
                patternTransform="rotate(45 0 0)"
                patternUnits="userSpaceOnUse"
              >
                <rect width="8" height="8" fill="#D55E00" />
                <line x1="0" y1="0" x2="0" y2="8" stroke="rgba(255,255,255,0.45)" strokeWidth="3" />
              </pattern>

              {/* Highlighted Pattern */}
              <pattern
                id="diagonal-stripe-raise-active"
                width="8"
                height="8"
                patternTransform="rotate(45 0 0)"
                patternUnits="userSpaceOnUse"
              >
                <rect width="8" height="8" fill="#E66A0D" />
                <line x1="0" y1="0" x2="0" y2="8" stroke="#FFFFFF" strokeWidth="3.5" />
              </pattern>
            </defs>

            {/* Background Grid Lines & Vertical Axis Ticks */}
            {[0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
              .filter((t) => t <= maxVal)
              .map((tick) => {
                const xPos = scaleX(tick);
                return (
                  <g key={tick} className="text-text-muted">
                    <line
                      x1={xPos}
                      y1={paddingTop - 10}
                      x2={xPos}
                      y2={height - paddingBottom}
                      stroke="currentColor"
                      strokeOpacity="0.15"
                      strokeDasharray="3 3"
                    />
                    <text
                      x={xPos}
                      y={height - paddingBottom + 16}
                      textAnchor="middle"
                      className="select-none fill-text-muted font-mono text-[11px]"
                    >
                      {(tick * 100).toFixed(0)}%
                    </text>
                  </g>
                );
              })}

            {/* X-Axis Title */}
            <text
              x={paddingLeft + chartWidth / 2}
              y={height - 12}
              textAnchor="middle"
              className="select-none fill-text-main text-xs font-semibold uppercase tracking-wide"
            >
              Predicted risk of leaving (0% to {(maxVal * 100).toFixed(0)}%)
            </text>

            {/* Left Vertical Divider */}
            <line
              x1={paddingLeft}
              y1={paddingTop - 12}
              x2={paddingLeft}
              y2={height - paddingBottom}
              stroke="currentColor"
              className="text-border"
              strokeWidth="1.5"
            />

            {/* Baseline Vertical Reference Line */}
            <line
              x1={scaleX(baseValue)}
              y1={paddingTop - 12}
              x2={scaleX(baseValue)}
              y2={height - paddingBottom}
              stroke="#07518A"
              strokeWidth="1.5"
              strokeDasharray="4 4"
              opacity="0.6"
            />

            {/* Waterfall Step Bars */}
            {waterfall.map((step, idx) => {
              const y = paddingTop + idx * (stepHeight + 8);
              const isBase = step.direction === "base";
              const isRaise = step.direction === "increases_risk";
              const isLow = step.direction === "decreases_risk";

              const x1 = isBase ? scaleX(0) : scaleX(step.start);
              const x2 = scaleX(step.end);
              const barLeft = Math.min(x1, x2);
              const barWidth = Math.max(3, Math.abs(x2 - x1));

              // Active / cross-highlight check
              const isHighlighted =
                activeFactorFeature &&
                step.feature &&
                (activeFactorFeature === step.feature ||
                  (activeFactorFeature === "salary_vs_job_level_median" &&
                    step.feature.includes("salary")) ||
                  (activeFactorFeature === "tenure" && step.feature.includes("tenure")));

              const isFocused = focusedIndex === idx;

              // Previous connector line
              let connector = null;
              if (idx > 0) {
                const prevStep = waterfall[idx - 1];
                const prevX = scaleX(prevStep.end);
                const prevY = paddingTop + (idx - 1) * (stepHeight + 8) + stepHeight / 2;
                const currentY = y + stepHeight / 2;
                connector = (
                  <path
                    d={`M ${prevX} ${prevY} L ${barLeft} ${prevY} L ${barLeft} ${currentY}`}
                    fill="none"
                    stroke="currentColor"
                    className="text-border"
                    strokeWidth="1.2"
                    strokeDasharray="2 2"
                    opacity="0.8"
                  />
                );
              }

              // Value badge text
              let deltaLabel = `${(step.end * 100).toFixed(1)}%`;
              if (!isBase) {
                const sign = step.delta >= 0 ? "+" : "-";
                deltaLabel = `${sign}${(Math.abs(step.delta) * 100).toFixed(1)}%`;
              }

              // Color configuration
              let fillValue = "currentColor";
              let strokeColor = "#1B2A3A";

              if (isBase) {
                fillValue = "#4A5A6A";
                strokeColor = "#334155";
              } else if (isRaise) {
                fillValue = isHighlighted
                  ? "url(#diagonal-stripe-raise-active)"
                  : "url(#diagonal-stripe-raise)";
                strokeColor = "#A83800";
              } else if (isLow) {
                fillValue = isHighlighted ? "#0B66AC" : "#07518A";
                strokeColor = "#053E6B";
              }

              const animationDelay = isReducedMotion ? "0ms" : `${idx * 40}ms`;

              return (
                <g
                  key={idx}
                  tabIndex={0}
                  role="button"
                  aria-label={`${step.label}: ${deltaLabel}, ending at ${(step.end * 100).toFixed(1)}%. ${step.plain_text || ""}`}
                  onMouseEnter={() => {
                    if (step.feature) onSelectFactor?.(step.feature);
                    setFocusedIndex(idx);
                  }}
                  onMouseLeave={() => {
                    onSelectFactor?.(null);
                    setFocusedIndex(null);
                  }}
                  onFocus={() => {
                    if (step.feature) onSelectFactor?.(step.feature);
                    setFocusedIndex(idx);
                  }}
                  onBlur={() => {
                    onSelectFactor?.(null);
                    setFocusedIndex(null);
                  }}
                  onClick={() => {
                    if (step.feature) onSelectFactor?.(step.feature);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      if (step.feature) onSelectFactor?.(step.feature);
                    }
                  }}
                  className={cn(
                    "group cursor-pointer outline-none transition-all duration-150",
                    isHighlighted && "drop-shadow-md filter"
                  )}
                >
                  {connector}

                  {/* Left Label */}
                  <text
                    x={paddingLeft - 10}
                    y={y + stepHeight / 2 + 4}
                    textAnchor="end"
                    className={cn(
                      "select-none text-xs transition-colors duration-150",
                      isHighlighted || isFocused
                        ? "fill-primary font-bold dark:fill-[#7FB8E6]"
                        : "fill-text-main font-medium"
                    )}
                  >
                    {step.label}
                  </text>

                  {/* Waterfall Bar Rectangle */}
                  <rect
                    x={barLeft}
                    y={y}
                    width={barWidth}
                    height={stepHeight}
                    rx="4"
                    fill={fillValue}
                    stroke={isHighlighted || isFocused ? "#F5E500" : strokeColor}
                    strokeWidth={isHighlighted || isFocused ? 2.5 : 1.2}
                    style={{
                      transformOrigin: `${barLeft}px ${y}px`,
                      animationName: isReducedMotion ? "none" : "fadeSlideRight",
                      animationDuration: "500ms",
                      animationTimingFunction: "ease-out",
                      animationFillMode: "forwards",
                      animationDelay,
                    }}
                    className="transition-transform duration-150 group-hover:scale-y-105"
                  />

                  {/* Direct Label inside / adjacent to bar */}
                  <g
                    transform={`translate(${barLeft + barWidth + 6}, ${y + stepHeight / 2 + 4})`}
                    className="select-none"
                  >
                    {/* Direction Icon Symbol */}
                    {isRaise && (
                      <text
                        x="-2"
                        y="0"
                        className="fill-[#D55E00] text-[11px] font-bold"
                        aria-hidden="true"
                      >
                        ↑
                      </text>
                    )}
                    {isLow && (
                      <text
                        x="-2"
                        y="0"
                        className="fill-[#07518A] text-[11px] font-bold dark:fill-[#7FB8E6]"
                        aria-hidden="true"
                      >
                        ↓
                      </text>
                    )}
                    <text
                      x={isRaise || isLow ? 8 : 0}
                      y="0"
                      className={cn(
                        "text-[11px] font-bold tabular-nums",
                        isRaise
                          ? "fill-[#D55E00]"
                          : isLow
                            ? "fill-[#07518A] dark:fill-[#7FB8E6]"
                            : "fill-text-muted"
                      )}
                    >
                      {deltaLabel}
                    </text>
                  </g>

                  {/* Active Tooltip Popover inside SVG when focused or hovered */}
                  {(isFocused || isHighlighted) && (
                    <g
                      transform={`translate(${Math.max(paddingLeft + 10, barLeft + barWidth / 2 - 80)}, ${Math.max(2, y - 28)})`}
                      className="pointer-events-none z-30"
                    >
                      <rect
                        width="180"
                        height="26"
                        rx="4"
                        fill="#0A1B2C"
                        stroke="#F5E500"
                        strokeWidth="1"
                        className="shadow-lg"
                      />
                      <text
                        x="90"
                        y="17"
                        textAnchor="middle"
                        fill="#FFF0D5"
                        className="text-[10px] font-medium"
                      >
                        {step.label}: {deltaLabel} (to {(step.end * 100).toFixed(1)}%)
                      </text>
                    </g>
                  )}
                </g>
              );
            })}
          </svg>
        </div>

        {/* Accessibility & Plain-Language Guidance Callout */}
        <div className="border-border/80 flex items-start gap-2.5 rounded-lg border bg-surface p-3 text-xs text-text-muted">
          <Info
            className="mt-0.5 h-4 w-4 shrink-0 text-primary dark:text-[#7FB8E6]"
            aria-hidden="true"
          />
          <div className="leading-relaxed">
            <strong className="font-semibold text-text-main">How to read this chart: </strong>
            Bars extending rightward with a striped pattern (
            <span className="font-bold text-[#D55E00]">[+]</span>) indicate factors statistically
            correlated with higher turnover propensity. Solid bars (
            <span className="font-bold text-primary dark:text-[#7FB8E6]">[-]</span>) reflect factors
            associated with employee retention. All values represent relative predictive
            associations, not personal causality.
          </div>
        </div>
      </div>
    </ChartCard>
  );
}
