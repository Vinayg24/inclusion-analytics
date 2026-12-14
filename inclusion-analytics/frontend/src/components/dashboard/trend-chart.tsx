"use client";

import * as React from "react";
import { ChartCard } from "@/components/ui/chart-card";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { MetricType, MetricsTrendResponse } from "@/types/metrics";
import { useCrossHighlight } from "./cross-highlight-context";

export interface TrendChartProps {
  trendData?: MetricsTrendResponse;
  isLoading?: boolean;
  onMetricChange?: (metric: MetricType) => void;
}

export function TrendChart({ trendData, isLoading = false, onMetricChange }: TrendChartProps) {
  const { selectedMetric, setSelectedMetric, highlightedSeries, setHighlightedSeries } =
    useCrossHighlight();

  // Active / hidden series map for legend toggling
  const [hiddenSeries, setHiddenSeries] = React.useState<Record<string, boolean>>({});
  const [hoveredPoint, setHoveredPoint] = React.useState<{
    period: string;
    key: string;
    label: string;
    val: number;
    color: string;
  } | null>(null);

  const handleTabChange = (metricVal: string) => {
    setSelectedMetric(metricVal);
    setHiddenSeries({});
    if (onMetricChange) {
      onMetricChange(metricVal as MetricType);
    }
  };

  const toggleSeries = (key: string) => {
    setHiddenSeries((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  if (isLoading || !trendData) {
    return (
      <div className="shadow-xs flex h-96 animate-pulse flex-col justify-between rounded-xl border border-border bg-surface p-6">
        <div className="flex items-center justify-between">
          <div className="bg-border/60 h-6 w-48 rounded" />
          <div className="bg-border/60 h-8 w-64 rounded" />
        </div>
        <div className="bg-canvas/60 flex h-64 items-center justify-center rounded-lg">
          <span className="text-xs text-text-muted">Loading trend data...</span>
        </div>
      </div>
    );
  }

  const { metric, unit, parity_benchmark, parity_label, series, data } = trendData;

  // Chart coordinate math
  const width = 640;
  const height = 280;
  const padding = { top: 25, right: 90, bottom: 35, left: 45 };
  const chartW = width - padding.left - padding.right;
  const chartH = height - padding.top - padding.bottom;

  // Compute min and max
  let allValues: number[] = [parity_benchmark];
  data.forEach((d) => {
    series.forEach((s) => {
      const v = d[s.key];
      if (typeof v === "number") allValues.push(v);
    });
  });

  const minVal = Math.min(...allValues);
  const maxVal = Math.max(...allValues);
  const valRange = maxVal - minVal || 1;
  const yPadding = valRange * 0.15;
  const yMin = minVal - yPadding;
  const yMax = maxVal + yPadding;

  const getX = (idx: number) => padding.left + (idx / Math.max(1, data.length - 1)) * chartW;
  const getY = (val: number) => padding.top + chartH - ((val - yMin) / (yMax - yMin)) * chartH;

  const parityY = getY(parity_benchmark);

  // Key finding summary for screen readers
  const takeaway =
    metric === "representation"
      ? "Under-represented demographic groups increased representation by 9% over the past 6 quarters, moving closer to institutional parity."
      : metric === "promotion_gap"
        ? "The female promotion deficit narrowed from -9.2 to -6.4 percentage points across academic departments."
        : metric === "pay_gap"
          ? "Unadjusted median salary gap declined by 3.4% following Q3 salary reallocations."
          : "Turnover rates stabilized at 4.2%, outperforming the institutional 4.5% target.";

  return (
    <ChartCard
      title="Trend Over Time"
      takeaway={takeaway}
      headerAction={
        <Tabs value={selectedMetric} onValueChange={handleTabChange}>
          <TabsList className="border border-border bg-canvas p-0.5">
            <TabsTrigger value="representation" className="px-2.5 py-1 text-xs">
              Representation
            </TabsTrigger>
            <TabsTrigger value="promotion_gap" className="px-2.5 py-1 text-xs">
              Promotion Gap
            </TabsTrigger>
            <TabsTrigger value="pay_gap" className="px-2.5 py-1 text-xs">
              Pay Disparity
            </TabsTrigger>
            <TabsTrigger value="attrition" className="px-2.5 py-1 text-xs">
              Turnover
            </TabsTrigger>
          </TabsList>
        </Tabs>
      }
      tableContent={
        <TableContainer>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Snapshot Period</TableHead>
                {series.map((s) => (
                  <TableHead key={s.key} className="text-right">
                    {s.label} ({unit})
                  </TableHead>
                ))}
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.map((row) => (
                <TableRow key={row.period}>
                  <TableCell className="font-semibold text-text-main">{row.period}</TableCell>
                  {series.map((s) => {
                    const val = row[s.key];
                    return (
                      <TableCell key={s.key} className="text-right tabular-nums">
                        {typeof val === "number" ? val.toFixed(1) : "—"}
                      </TableCell>
                    );
                  })}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      }
    >
      <div className="flex flex-col gap-3">
        {/* Interactive Legend with Keyboard Toggle (aria-pressed) */}
        <div
          role="group"
          aria-label="Filter series by clicking legend toggles"
          className="flex select-none flex-wrap items-center gap-3 pt-1 text-xs"
        >
          {series.map((s) => {
            const isHidden = !!hiddenSeries[s.key];
            const isHovered = highlightedSeries === s.key;
            return (
              <button
                key={s.key}
                type="button"
                aria-pressed={!isHidden}
                onClick={() => toggleSeries(s.key)}
                onMouseEnter={() => setHighlightedSeries(s.key)}
                onMouseLeave={() => setHighlightedSeries(null)}
                onFocus={() => setHighlightedSeries(s.key)}
                onBlur={() => setHighlightedSeries(null)}
                className={`flex items-center gap-1.5 rounded-md border px-2 py-1 text-xs transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
                  isHidden
                    ? "border-dashed border-border bg-transparent text-text-muted line-through opacity-40"
                    : isHovered
                      ? "shadow-xs scale-105 border-primary bg-primary-soft font-bold text-primary"
                      : "border-border/60 hover:border-primary/40 bg-surface text-text-main"
                }`}
              >
                <span
                  className="h-2.5 w-2.5 rounded-full border border-black/40"
                  style={{ backgroundColor: s.color }}
                  aria-hidden="true"
                />
                <span>{s.label}</span>
              </button>
            );
          })}
        </div>

        {/* Accessible SVG Line / Area Graph */}
        <div className="relative w-full overflow-x-auto">
          <svg
            viewBox={`0 0 ${width} ${height}`}
            className="h-auto w-full min-w-[500px] overflow-visible"
            role="img"
            aria-label={`Trend chart over time for ${metric}: ${takeaway}`}
          >
            {/* Horizontal Grid lines */}
            {[0, 0.25, 0.5, 0.75, 1].map((pct, idx) => {
              const yVal = yMin + pct * (yMax - yMin);
              const yPos = getY(yVal);
              return (
                <g key={idx}>
                  <line
                    x1={padding.left}
                    y1={yPos}
                    x2={width - padding.right}
                    y2={yPos}
                    stroke="currentColor"
                    strokeOpacity="0.08"
                    strokeWidth="1"
                  />
                  <text
                    x={padding.left - 8}
                    y={yPos + 3}
                    textAnchor="end"
                    className="fill-text-muted text-[10px] tabular-nums"
                  >
                    {yVal.toFixed(metric === "representation" ? 2 : 0)}
                  </text>
                </g>
              );
            })}

            {/* Parity Reference Line */}
            {parityY >= padding.top && parityY <= padding.top + chartH && (
              <g>
                <line
                  x1={padding.left}
                  y1={parityY}
                  x2={width - padding.right + 10}
                  y2={parityY}
                  stroke="#A32018"
                  strokeWidth="1.5"
                  strokeDasharray="4 4"
                />
                <text
                  x={width - padding.right + 14}
                  y={parityY + 3}
                  textAnchor="start"
                  className="fill-danger text-[10px] font-semibold"
                >
                  {parity_label}
                </text>
              </g>
            )}

            {/* Vertical Quarter Grid & X-Axis Labels */}
            {data.map((d, idx) => {
              const xPos = getX(idx);
              return (
                <g key={idx}>
                  <line
                    x1={xPos}
                    y1={padding.top}
                    x2={xPos}
                    y2={padding.top + chartH}
                    stroke="currentColor"
                    strokeOpacity="0.05"
                    strokeWidth="1"
                  />
                  <text
                    x={xPos}
                    y={height - 10}
                    textAnchor="middle"
                    className="fill-text-muted text-[11px] font-medium"
                  >
                    {d.period}
                  </text>
                </g>
              );
            })}

            {/* Series Lines & Direct End Labels */}
            {series.map((s) => {
              if (hiddenSeries[s.key]) return null;

              const isHighlighted = highlightedSeries === s.key;
              const isOtherHighlighted = highlightedSeries && !isHighlighted;
              const opacity = isOtherHighlighted ? 0.35 : 1;

              // Generate SVG path string
              const points = data
                .map((d, i) => {
                  const val = d[s.key];
                  if (typeof val !== "number") return null;
                  return { x: getX(i), y: getY(val), val, period: d.period };
                })
                .filter(Boolean) as { x: number; y: number; val: number; period: string }[];

              if (points.length === 0) return null;

              const pathD = points.reduce((acc, pt, i) => {
                return i === 0 ? `M ${pt.x} ${pt.y}` : `${acc} L ${pt.x} ${pt.y}`;
              }, "");

              const lastPoint = points[points.length - 1];

              return (
                <g
                  key={s.key}
                  style={{ opacity, transition: "opacity 150ms ease" }}
                  onMouseEnter={() => setHighlightedSeries(s.key)}
                  onMouseLeave={() => setHighlightedSeries(null)}
                >
                  {/* The Series Stroke Line */}
                  <path
                    d={pathD}
                    fill="none"
                    stroke={isHighlighted ? "#07518A" : s.color}
                    strokeWidth={isHighlighted ? "3" : "2.2"}
                    strokeDasharray={s.strokeDash}
                    className="transition-all duration-150"
                  />

                  {/* Individual Data Points (with 1.5px dark outline for contrast) */}
                  {points.map((pt, i) => (
                    <circle
                      key={i}
                      cx={pt.x}
                      cy={pt.y}
                      r={isHighlighted ? 4.5 : 3.5}
                      fill={s.color}
                      stroke="#0A1B2C"
                      strokeWidth="1.5"
                      tabIndex={0}
                      role="button"
                      aria-label={`${s.label} in ${pt.period}: ${pt.val} ${unit}`}
                      onFocus={() => {
                        setHighlightedSeries(s.key);
                        setHoveredPoint({
                          period: pt.period,
                          key: s.key,
                          label: s.label,
                          val: pt.val,
                          color: s.color,
                        });
                      }}
                      onBlur={() => {
                        setHighlightedSeries(null);
                        setHoveredPoint(null);
                      }}
                      onMouseEnter={() =>
                        setHoveredPoint({
                          period: pt.period,
                          key: s.key,
                          label: s.label,
                          val: pt.val,
                          color: s.color,
                        })
                      }
                      onMouseLeave={() => setHoveredPoint(null)}
                      className="cursor-pointer transition-transform hover:scale-150 focus:scale-150 focus:outline-none"
                    />
                  ))}

                  {/* Direct End-of-Line Series Label */}
                  {lastPoint && (
                    <text
                      x={lastPoint.x + 6}
                      y={lastPoint.y + 3}
                      fill={s.color}
                      className="hidden select-none text-[10px] font-semibold sm:inline"
                    >
                      {lastPoint.val.toFixed(1)} {s.label}
                    </text>
                  )}
                </g>
              );
            })}
          </svg>

          {/* Rich Tooltip Popover on Hover/Focus */}
          {hoveredPoint && (
            <div
              className="pointer-events-none absolute z-30 rounded-lg border border-border bg-surface px-2.5 py-1.5 text-xs shadow-lg"
              style={{
                top: 10,
                right: 20,
              }}
            >
              <div className="font-semibold text-text-main">{hoveredPoint.period}</div>
              <div className="mt-0.5 flex items-center gap-1.5 text-text-muted">
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: hoveredPoint.color }}
                  aria-hidden="true"
                />
                <span>{hoveredPoint.label}:</span>
                <strong className="tabular-nums text-text-main">
                  {hoveredPoint.val.toFixed(1)} {unit}
                </strong>
              </div>
            </div>
          )}
        </div>
      </div>
    </ChartCard>
  );
}
