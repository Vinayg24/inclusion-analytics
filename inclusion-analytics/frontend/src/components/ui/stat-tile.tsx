import * as React from "react";
import { Info, HelpCircle } from "lucide-react";
import { cn } from "@/lib/utils";
import { Card, CardContent } from "./card";
import { Badge } from "./badge";
import { TermTooltip } from "./tooltip";
import { Sparkline } from "./sparkline";

export interface StatTileProps {
  /** Plain language metric title */
  title: string;
  /** Primary large KPI numeral or display value */
  value: React.ReactNode;
  /** Technical definition shown inside educational tooltip */
  tooltipDefinition?: string;
  /** Subtitle context or explanation */
  subtitle?: string;
  /** Trend badge label (e.g. "+3.2% vs Q3", "Balanced") */
  trendLabel?: string;
  /** Trend variant */
  trendVariant?: "success" | "warning" | "danger" | "primary" | "default";
  /** Optional sparkline trend data points */
  sparklineData?: number[];
  /** Optional icon to render alongside */
  icon?: React.ReactNode;
  /** 95% Bootstrap Confidence Interval string, e.g. "[1.2%, 5.8%]" */
  confidenceInterval?: string;
  /** Whether the interval includes zero / parity (not clearly different) */
  notClearlyDifferent?: boolean;
  /** Educational explanation of statistical confidence */
  confidenceExplanation?: string;
  className?: string;
}

export function StatTile({
  title,
  value,
  tooltipDefinition,
  subtitle,
  trendLabel,
  trendVariant = "default",
  sparklineData,
  icon,
  confidenceInterval,
  notClearlyDifferent,
  confidenceExplanation,
  className,
}: StatTileProps) {
  const [showConfidenceInfo, setShowConfidenceInfo] = React.useState(false);

  return (
    <Card interactive className={cn("flex flex-col justify-between overflow-hidden relative", className)}>
      <CardContent className="flex h-full flex-col justify-between gap-3 p-5">
        {/* Top Header: Title & Optional Icon */}
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-text-muted">
            {tooltipDefinition ? (
              <TermTooltip term={title} definition={tooltipDefinition} />
            ) : (
              <span>{title}</span>
            )}
            {confidenceExplanation && (
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  setShowConfidenceInfo((prev) => !prev);
                }}
                className="ml-1 inline-flex items-center text-text-muted hover:text-primary focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary rounded p-0.5"
                title="How confident are we? (95% Bootstrap CI)"
                aria-label={`Statistical uncertainty for ${title}`}
              >
                <HelpCircle className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            )}
          </div>
          {icon && (
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary-soft text-primary">
              {icon}
            </div>
          )}
        </div>

        {/* Confidence Popover if toggled */}
        {showConfidenceInfo && confidenceExplanation && (
          <div
            className="rounded-lg border border-border bg-surface p-3 text-xs shadow-md space-y-1.5 z-20"
            role="dialog"
            aria-label="Confidence interval details"
          >
            <div className="flex items-center justify-between font-bold text-text-main">
              <span>How confident are we?</span>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  setShowConfidenceInfo(false);
                }}
                className="text-text-muted hover:text-text-main text-xs px-1"
              >
                ✕
              </button>
            </div>
            <p className="text-text-muted leading-relaxed">{confidenceExplanation}</p>
            {confidenceInterval && (
              <p className="font-mono text-[11px] font-semibold text-primary">
                95% Bootstrap CI: {confidenceInterval}
              </p>
            )}
          </div>
        )}

        {/* Center: Large KPI Display Numeral & CI */}
        <div>
          <div className="flex items-baseline gap-2 flex-wrap">
            <span className="font-display text-3xl tabular-nums tracking-tight text-text-main sm:text-4xl">
              {value}
            </span>
            {trendLabel && (
              <Badge variant={trendVariant} dot className="py-0.5 text-[11px]">
                {trendLabel}
              </Badge>
            )}
          </div>
          {confidenceInterval && (
            <div className="mt-1 flex items-center gap-1.5 flex-wrap">
              <span className="text-[11px] font-mono text-text-muted">
                95% CI: <span className="text-text-main font-medium">{confidenceInterval}</span>
              </span>
              {notClearlyDifferent && (
                <span
                  className="inline-flex items-center gap-0.5 rounded bg-warning-soft px-1.5 py-0.5 text-[10px] font-semibold text-warning"
                  title="The 95% bootstrap confidence interval spans parity (0 or 1.0). This difference could be attributable to sample variation."
                >
                  <Info className="h-3 w-3" aria-hidden="true" />
                  <span>Not clearly different</span>
                </span>
              )}
            </div>
          )}
        </div>

        {/* Bottom: Subtitle & Optional Sparkline */}
        <div className="border-border/40 mt-auto flex items-center justify-between gap-2 border-t pt-2 text-xs text-text-muted">
          {subtitle && <span className="line-clamp-1">{subtitle}</span>}
          {sparklineData && sparklineData.length >= 2 && (
            <Sparkline
              data={sparklineData}
              tone={trendVariant === "default" ? "primary" : trendVariant}
              width={76}
              height={22}
            />
          )}
        </div>
      </CardContent>
    </Card>
  );
}
