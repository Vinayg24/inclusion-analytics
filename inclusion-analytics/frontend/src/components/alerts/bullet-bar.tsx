import * as React from "react";
import { cn } from "@/lib/utils";

export interface BulletBarProps {
  value: number;
  threshold: number;
  unit?: string;
  type?: string;
  className?: string;
}

/**
 * Bullet Bar: Visual comparison between observed value and rule threshold.
 * Respects chart accessibility:
 * - Color-blind safe palette (Vermilion #D55E00 for breach, #07518A for baseline)
 * - Distinct vertical marker for threshold line
 * - Text label indicating exact values
 * - role="group" with descriptive aria-label
 */
export function BulletBar({ value, threshold, unit, type, className }: BulletBarProps) {
  // Format numbers and determine range
  const isRatio = threshold <= 1.0 && value <= 1.0;
  const isLowerBetter = type !== "representation_low" && type !== "fairness_drift";

  // Compute maximum scale
  const maxValue = Math.max(value, threshold) * 1.35 || 1.0;
  const valuePct = Math.min(Math.max((value / maxValue) * 100, 0), 100);
  const thresholdPct = Math.min(Math.max((threshold / maxValue) * 100, 0), 100);

  // Check if breached
  const isBreached = isLowerBetter ? value >= threshold : value < threshold;

  const formattedValue = isRatio
    ? (value * 100).toFixed(1) + "%"
    : value.toFixed(1) + (unit ? ` ${unit}` : "%");
  const formattedThreshold = isRatio
    ? (threshold * 100).toFixed(1) + "%"
    : threshold.toFixed(1) + (unit ? ` ${unit}` : "%");

  const ariaLabel = `Current value: ${formattedValue}, Target threshold: ${formattedThreshold}. Status: ${
    isBreached ? "Threshold breached" : "Within threshold"
  }`;

  return (
    <div
      role="group"
      aria-label={ariaLabel}
      className={cn("flex w-full max-w-xs flex-col gap-1", className)}
    >
      {/* Top Labels */}
      <div className="flex items-center justify-between text-[11px] font-medium leading-none">
        <span className="text-text-muted">
          Current:{" "}
          <strong className={cn(isBreached ? "text-danger dark:text-[#E07D38]" : "text-text-main")}>
            {formattedValue}
          </strong>
        </span>
        <span className="text-text-muted">
          Limit: <span className="font-semibold">{formattedThreshold}</span>
        </span>
      </div>

      {/* Bullet Bar Graphic */}
      <div className="relative h-4 w-full overflow-hidden rounded-md border border-border bg-canvas">
        {/* Value Track */}
        <div
          className={cn(
            "h-full rounded-sm transition-all duration-300",
            isBreached ? "bg-[#D55E00] dark:bg-[#D55E00]" : "bg-[#07518A] dark:bg-[#206095]"
          )}
          style={{ width: `${valuePct}%` }}
        />

        {/* Diagonal stripe overlay if breached for dual encoding */}
        {isBreached && (
          <div
            className="pointer-events-none absolute inset-y-0 left-0 opacity-25"
            style={{
              width: `${valuePct}%`,
              backgroundImage:
                "repeating-linear-gradient(45deg, #000, #000 3px, transparent 3px, transparent 6px)",
            }}
          />
        )}

        {/* Threshold Reference Marker Line */}
        <div
          className="shadow-xs absolute inset-y-0 z-10 -ml-0.5 w-1 bg-text-main dark:bg-white"
          style={{ left: `${thresholdPct}%` }}
          title={`Threshold line: ${formattedThreshold}`}
        />
      </div>
    </div>
  );
}
