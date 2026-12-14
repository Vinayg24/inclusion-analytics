import * as React from "react";
import { MetricSparklinePoint } from "@/types/alerts";
import { cn } from "@/lib/utils";

export interface SparklineProps {
  points?: MetricSparklinePoint[];
  threshold?: number;
  unit?: string;
  className?: string;
  height?: number;
  width?: number;
}

/**
 * Accessible Mini Trend Sparkline with threshold guide line and point markers.
 * Color-blind safe, SVG role="img", labelled with description.
 */
export function Sparkline({
  points = [],
  threshold,
  unit = "%",
  className,
  height = 70,
  width = 240,
}: SparklineProps) {
  if (!points || points.length === 0) {
    return (
      <div className="flex h-16 items-center justify-center rounded-lg border border-dashed border-border p-2 text-xs italic text-text-muted">
        Trend data unavailable
      </div>
    );
  }

  // Calculate scales
  const values = points.map((p) => p.value);
  if (threshold !== undefined) values.push(threshold);
  const minVal = Math.min(...values) * 0.9;
  const maxVal = Math.max(...values) * 1.15 || 1.0;
  const valRange = maxVal - minVal || 1.0;

  const paddingX = 16;
  const paddingY = 14;
  const chartW = width - paddingX * 2;
  const chartH = height - paddingY * 2;

  const getX = (idx: number) => paddingX + (idx / Math.max(points.length - 1, 1)) * chartW;
  const getY = (val: number) => height - paddingY - ((val - minVal) / valRange) * chartH;

  const pathD = points.reduce((acc, p, idx) => {
    const x = getX(idx);
    const y = getY(p.value);
    return idx === 0 ? `M ${x} ${y}` : `${acc} L ${x} ${y}`;
  }, "");

  const thresholdY = threshold !== undefined ? getY(threshold) : null;
  const latestPoint = points[points.length - 1];

  const desc = `Historical metric trend across ${points.length} reporting snapshots. Current: ${latestPoint.value}${unit}. Target limit: ${
    threshold !== undefined ? `${threshold}${unit}` : "N/A"
  }.`;

  return (
    <div className={cn("flex flex-col gap-1", className)}>
      <svg
        role="img"
        aria-label={desc}
        viewBox={`0 0 ${width} ${height}`}
        className="h-auto w-full select-none overflow-visible"
      >
        <title>{desc}</title>

        {/* Threshold dashed guide line */}
        {thresholdY !== null && (
          <g>
            <line
              x1={paddingX}
              y1={thresholdY}
              x2={width - paddingX}
              y2={thresholdY}
              stroke="var(--color-text-muted, #718096)"
              strokeDasharray="4 3"
              strokeWidth="1.5"
            />
            <text
              x={width - paddingX}
              y={thresholdY - 3}
              textAnchor="end"
              className="fill-text-muted text-[9px] font-semibold"
            >
              Limit {threshold}
              {unit}
            </text>
          </g>
        )}

        {/* Metric Trend Line */}
        <path
          d={pathD}
          fill="none"
          stroke="#07518A"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="dark:stroke-[#7FB8E6]"
        />

        {/* Data Points */}
        {points.map((p, idx) => {
          const x = getX(idx);
          const y = getY(p.value);
          const isLatest = idx === points.length - 1;
          const isBreached = threshold !== undefined && p.value >= threshold;

          return (
            <g key={idx}>
              <circle
                cx={x}
                cy={y}
                r={isLatest ? 4.5 : 3}
                fill={isBreached ? "#D55E00" : "#07518A"}
                stroke="#ffffff"
                strokeWidth="1.5"
                className="dark:stroke-slate-900"
              />
              {/* Point Date label */}
              <text x={x} y={height - 2} textAnchor="middle" className="fill-text-muted text-[9px]">
                {p.date}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
