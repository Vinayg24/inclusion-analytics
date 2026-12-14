import * as React from "react";
import { cn } from "@/lib/utils";

export interface SparklineProps {
  /** Array of numeric data points (min 2 points) */
  data: number[];
  /** Width in pixels, defaults to 96 */
  width?: number;
  /** Height in pixels, defaults to 28 */
  height?: number;
  /** Color theme for the line */
  tone?: "primary" | "success" | "warning" | "danger";
  /** Optional formatted label for the final data point (e.g., "+3.2%", "0.91") */
  endLabel?: string;
  /** Accessible text description of the trend */
  ariaLabel?: string;
  className?: string;
}

export function Sparkline({
  data,
  width = 96,
  height = 28,
  tone = "primary",
  endLabel,
  ariaLabel,
  className,
}: SparklineProps) {
  if (!data || data.length < 2) {
    return null;
  }

  const min = Math.min(...data);
  const max = Math.max(...data);
  const range = max - min || 1;
  const paddingY = 4;
  const usableHeight = height - paddingY * 2;

  // Map data to SVG coordinate points
  const points = data.map((val, idx) => {
    const x = (idx / (data.length - 1)) * (width - 12) + 2;
    const y = height - paddingY - ((val - min) / range) * usableHeight;
    return { x, y, val };
  });

  const pathD = points.reduce((acc, pt, idx) => {
    return idx === 0
      ? `M ${pt.x.toFixed(1)},${pt.y.toFixed(1)}`
      : `${acc} L ${pt.x.toFixed(1)},${pt.y.toFixed(1)}`;
  }, "");

  const lastPoint = points[points.length - 1];

  const toneColors = {
    primary: {
      stroke: "stroke-primary",
      fill: "fill-primary",
      bgGradient: "from-primary/20 to-transparent",
    },
    success: {
      stroke: "stroke-success",
      fill: "fill-success",
      bgGradient: "from-success/20 to-transparent",
    },
    warning: {
      stroke: "stroke-warning",
      fill: "fill-warning",
      bgGradient: "from-warning/20 to-transparent",
    },
    danger: {
      stroke: "stroke-danger",
      fill: "fill-danger",
      bgGradient: "from-danger/20 to-transparent",
    },
  }[tone];

  const defaultDescription = `Trend line ending at ${endLabel || lastPoint.val}`;

  return (
    <div
      role="img"
      aria-label={ariaLabel || defaultDescription}
      className={cn("inline-flex select-none items-center gap-1.5", className)}
    >
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        className="shrink-0 overflow-visible"
        aria-hidden="true"
      >
        {/* Sparkline curve */}
        <path
          d={pathD}
          fill="none"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          className={cn("transition-colors duration-150", toneColors.stroke)}
        />
        {/* End dot */}
        <circle
          cx={lastPoint.x}
          cy={lastPoint.y}
          r="3"
          className={cn("transition-transform duration-150", toneColors.fill)}
        />
      </svg>
      {endLabel && (
        <span className="text-xs font-semibold tabular-nums text-text-muted">{endLabel}</span>
      )}
    </div>
  );
}
