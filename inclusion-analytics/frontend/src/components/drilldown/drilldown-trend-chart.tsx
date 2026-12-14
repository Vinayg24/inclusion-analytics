"use client";

import * as React from "react";
import { LineChart, Table as TableIcon } from "lucide-react";
import { MetricDefinitionConfig } from "@/types/drilldown";

export interface TrendSeries {
  id: string;
  name: string;
  color: string;
  points: number[];
  isSuppressed?: boolean;
}

export interface DrilldownTrendChartProps {
  config: MetricDefinitionConfig;
  periods: string[];
  seriesList: TrendSeries[];
  isLoading?: boolean;
}

export function DrilldownTrendChart({
  config,
  periods,
  seriesList,
  isLoading = false,
}: DrilldownTrendChartProps) {
  // Enabled series state for interactive legend
  const [activeSeriesIds, setActiveSeriesIds] = React.useState<string[]>(
    seriesList.map((s) => s.id)
  );
  const [isTableView, setIsTableView] = React.useState(false);
  const [selectedRangeIndex, setSelectedRangeIndex] = React.useState<number>(0); // 0 = all, 1 = last 4, 2 = last 2

  if (isLoading) {
    return (
      <div className="shadow-xs h-[460px] animate-pulse space-y-4 rounded-xl border border-border bg-surface p-6">
        <div className="bg-border/60 h-6 w-48 rounded" />
        <div className="bg-canvas/60 h-80 rounded-lg" />
      </div>
    );
  }

  const toggleSeries = (id: string) => {
    if (activeSeriesIds.includes(id)) {
      if (activeSeriesIds.length > 1) {
        setActiveSeriesIds(activeSeriesIds.filter((s) => s !== id));
      }
    } else {
      setActiveSeriesIds([...activeSeriesIds, id]);
    }
  };

  // Slice periods according to range brush
  const startIdx = selectedRangeIndex === 1 ? Math.max(0, periods.length - 4) : 0;
  const visiblePeriods = periods.slice(startIdx);

  // SVG Chart Dimensions
  const width = 800;
  const height = 360;
  const padding = { top: 30, right: 120, bottom: 40, left: 60 };
  const chartW = width - padding.left - padding.right;
  const chartH = height - padding.top - padding.bottom;

  // Flatten active values for min/max
  const activeSeries = seriesList.filter((s) => activeSeriesIds.includes(s.id));
  const allVals: number[] = [];
  activeSeries.forEach((s) => {
    s.points.slice(startIdx).forEach((v) => allVals.push(v));
  });

  const minVal = Math.min(...allVals, config.parityBenchmark * 0.8, 0);
  const maxVal = Math.max(...allVals, config.parityBenchmark * 1.2, 1.2);
  const valRange = maxVal - minVal || 1;

  const getX = (idx: number) => {
    if (visiblePeriods.length <= 1) return padding.left;
    return padding.left + (idx / (visiblePeriods.length - 1)) * chartW;
  };

  const getY = (val: number) => {
    return padding.top + chartH - ((val - minVal) / valRange) * chartH;
  };

  const parityY = getY(config.parityBenchmark);

  return (
    <div className="shadow-xs space-y-4 rounded-xl border border-border bg-surface p-5 md:p-6">
      {/* Chart Control Bar */}
      <div className="border-border/40 flex flex-wrap items-center justify-between gap-3 border-b pb-3">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-text-main">
            <LineChart className="h-4 w-4 text-primary" aria-hidden="true" />
            <span>{config.title} Longitudinal Drift &amp; Trends</span>
          </h2>
          <p className="text-xs text-text-muted">
            Historical trends across monthly snapshots. Click legend items to isolate cohorts.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {/* Range Brush Selector */}
          <div className="flex items-center rounded-lg border border-border bg-canvas p-1 text-xs">
            <button
              type="button"
              onClick={() => setSelectedRangeIndex(0)}
              className={`rounded px-2.5 py-1 text-xs font-semibold ${
                selectedRangeIndex === 0
                  ? "text-on-primary shadow-xs bg-primary"
                  : "text-text-muted hover:text-text-main"
              }`}
            >
              All Snapshots
            </button>
            <button
              type="button"
              onClick={() => setSelectedRangeIndex(1)}
              className={`rounded px-2.5 py-1 text-xs font-semibold ${
                selectedRangeIndex === 1
                  ? "text-on-primary shadow-xs bg-primary"
                  : "text-text-muted hover:text-text-main"
              }`}
            >
              Last 4 Cycles
            </button>
          </div>

          {/* Toggle Accessible Table View */}
          <button
            type="button"
            aria-pressed={isTableView}
            onClick={() => setIsTableView((prev) => !prev)}
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-border bg-canvas px-3 py-1.5 text-xs font-semibold text-text-muted transition-colors hover:text-text-main"
          >
            <TableIcon className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{isTableView ? "Show Chart" : "View as Table"}</span>
          </button>
        </div>
      </div>

      {/* Interactive Legend with aria-pressed Buttons */}
      <div
        role="group"
        aria-label="Toggle demographic series"
        className="flex flex-wrap items-center gap-2"
      >
        <span className="mr-1 text-xs font-semibold text-text-muted">Series:</span>
        {seriesList.map((series) => {
          const isActive = activeSeriesIds.includes(series.id);
          return (
            <button
              key={series.id}
              type="button"
              aria-pressed={isActive}
              onClick={() => toggleSeries(series.id)}
              className={`inline-flex min-h-[36px] items-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-medium transition-all ${
                isActive
                  ? "border-primary/40 shadow-xs ring-primary/20 bg-surface text-text-main ring-1"
                  : "border-border/60 bg-canvas/60 text-text-muted opacity-50 hover:opacity-80"
              }`}
            >
              <span
                className="h-2.5 w-2.5 shrink-0 rounded-full"
                style={{ backgroundColor: series.color }}
                aria-hidden="true"
              />
              <span>{series.name}</span>
            </button>
          );
        })}
      </div>

      {/* View as Table */}
      {isTableView ? (
        <div className="overflow-x-auto rounded-lg border border-border">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border bg-canvas font-semibold text-text-main">
              <tr>
                <th scope="col" className="p-3">
                  Cohort
                </th>
                {visiblePeriods.map((p) => (
                  <th key={p} scope="col" className="p-3 text-right">
                    {p}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-border/60 divide-y font-mono">
              {activeSeries.map((s) => (
                <tr key={s.id} className="hover:bg-primary-soft/40">
                  <td className="flex items-center gap-2 p-3 font-sans font-medium text-text-main">
                    <span className="h-2 w-2 rounded-full" style={{ backgroundColor: s.color }} />
                    <span>{s.name}</span>
                  </td>
                  {s.points.slice(startIdx).map((v, i) => (
                    <td key={i} className="p-3 text-right tabular-nums">
                      {v.toFixed(2)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        /* SVG Multi-Line Chart */
        <div className="w-full overflow-x-auto">
          <svg
            viewBox={`0 0 ${width} ${height}`}
            className="h-auto w-full min-w-[640px]"
            role="img"
            aria-label={`${config.title} multi-line chart over ${visiblePeriods.length} snapshot periods`}
          >
            {/* Horizontal Grid lines */}
            {[0, 0.25, 0.5, 0.75, 1].map((pct) => {
              const yVal = minVal + pct * valRange;
              const y = getY(yVal);
              return (
                <g key={pct}>
                  <line
                    x1={padding.left}
                    y1={y}
                    x2={width - padding.right}
                    y2={y}
                    stroke="currentColor"
                    className="text-border/60"
                    strokeDasharray="3 3"
                  />
                  <text
                    x={padding.left - 8}
                    y={y + 4}
                    textAnchor="end"
                    className="fill-current font-mono text-[10px] text-text-muted"
                  >
                    {yVal.toFixed(1)}
                  </text>
                </g>
              );
            })}

            {/* Parity Line */}
            {parityY >= padding.top && parityY <= padding.top + chartH && (
              <g>
                <line
                  x1={padding.left}
                  y1={parityY}
                  x2={width - padding.right}
                  y2={parityY}
                  stroke="#07518A"
                  strokeWidth="2"
                  strokeDasharray="4 4"
                />
                <text
                  x={width - padding.right + 6}
                  y={parityY + 4}
                  className="fill-[#07518A] font-mono text-[10px] font-bold"
                >
                  Parity ({config.parityBenchmark})
                </text>
              </g>
            )}

            {/* X-Axis Labels */}
            {visiblePeriods.map((period, idx) => {
              const x = getX(idx);
              return (
                <text
                  key={period}
                  x={x}
                  y={height - 12}
                  textAnchor="middle"
                  className="fill-current font-sans text-[10px] font-medium text-text-muted"
                >
                  {period}
                </text>
              );
            })}

            {/* Data Lines & End Labels */}
            {activeSeries.map((s) => {
              const slicePts = s.points.slice(startIdx);
              const pathData = slicePts
                .map((pt, i) => `${i === 0 ? "M" : "L"} ${getX(i)} ${getY(pt)}`)
                .join(" ");

              const lastX = getX(slicePts.length - 1);
              const lastY = getY(slicePts[slicePts.length - 1]);
              const lastVal = slicePts[slicePts.length - 1];

              return (
                <g key={s.id} className="transition-all duration-200">
                  <path
                    d={pathData}
                    fill="none"
                    stroke={s.color}
                    strokeWidth="2.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                  {/* Points */}
                  {slicePts.map((pt, i) => (
                    <circle
                      key={i}
                      cx={getX(i)}
                      cy={getY(pt)}
                      r="4"
                      fill={s.color}
                      className="hover:r-6 cursor-pointer transition-all"
                    >
                      <title>{`${s.name} (${visiblePeriods[i]}): ${pt}`}</title>
                    </circle>
                  ))}
                  {/* Direct End Label */}
                  <text
                    x={lastX + 8}
                    y={lastY + 3}
                    className="fill-current font-mono text-[10px] font-bold"
                    style={{ fill: s.color }}
                  >
                    {s.name.split(" ")[0]} ({lastVal.toFixed(1)})
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      )}
    </div>
  );
}
