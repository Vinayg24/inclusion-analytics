"use client";

import * as React from "react";
import { Lock } from "lucide-react";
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
import { MetricsHeatmapResponse } from "@/types/metrics";
import { useCrossHighlight } from "./cross-highlight-context";

export interface DepartmentHeatmapProps {
  heatmapData?: MetricsHeatmapResponse;
  isLoading?: boolean;
}

export function DepartmentHeatmap({ heatmapData, isLoading = false }: DepartmentHeatmapProps) {
  const { highlightedDepartment, setHighlightedDepartment } = useCrossHighlight();

  const [activeCellCoord, setActiveCellCoord] = React.useState<{ r: number; c: number }>({
    r: 0,
    c: 0,
  });
  const [hoveredColumn, setHoveredColumn] = React.useState<string | null>(null);
  const [liveAnnouncement, setLiveAnnouncement] = React.useState<string>("");

  const cellRefs = React.useRef<(HTMLButtonElement | null)[][]>([]);

  if (isLoading || !heatmapData) {
    return (
      <div className="shadow-xs h-96 animate-pulse rounded-xl border border-border bg-surface p-6">
        <div className="bg-border/60 mb-4 h-6 w-56 rounded" />
        <div className="bg-canvas/60 flex h-72 items-center justify-center rounded-lg">
          <span className="text-xs text-text-muted">Loading disparity heatmap...</span>
        </div>
      </div>
    );
  }

  const { groups, rows } = heatmapData;

  // Initialize refs matrix
  if (cellRefs.current.length !== rows.length) {
    cellRefs.current = rows.map(() => new Array(groups.length).fill(null));
  }

  // Keyboard Navigation across matrix
  const handleKeyDown = (e: React.KeyboardEvent, r: number, c: number) => {
    let newR = r;
    let newC = c;

    switch (e.key) {
      case "ArrowUp":
        newR = Math.max(0, r - 1);
        e.preventDefault();
        break;
      case "ArrowDown":
        newR = Math.min(rows.length - 1, r + 1);
        e.preventDefault();
        break;
      case "ArrowLeft":
        newC = Math.max(0, c - 1);
        e.preventDefault();
        break;
      case "ArrowRight":
        newC = Math.min(groups.length - 1, c + 1);
        e.preventDefault();
        break;
      case "Home":
        newC = 0;
        e.preventDefault();
        break;
      case "End":
        newC = groups.length - 1;
        e.preventDefault();
        break;
      default:
        return;
    }

    setActiveCellCoord({ r: newR, c: newC });
    const target = cellRefs.current[newR]?.[newC];
    target?.focus();

    const cell = rows[newR]?.cells[newC];
    if (cell) {
      const msg = cell.isSuppressed
        ? `${cell.department}, ${cell.group}, Hidden for privacy, group size smaller than 5`
        : `${cell.department}, ${cell.group}, ${cell.formattedValue}, ${cell.status.replace("_", " ")}`;
      setLiveAnnouncement(msg);
      setHighlightedDepartment(cell.department);
      setHoveredColumn(cell.group);
    }
  };

  const getCellStyling = (cell: (typeof rows)[0]["cells"][0]) => {
    if (cell.isSuppressed) {
      return "bg-[repeating-linear-gradient(45deg,transparent,transparent_4px,rgba(163,32,24,0.08)_4px,rgba(163,32,24,0.08)_8px)] border-dashed border-border/80 text-text-muted";
    }
    if (cell.status === "action_needed") {
      return "bg-[#A32018]/15 text-[#A32018] dark:bg-[#A32018]/30 dark:text-[#FFA49C] font-semibold border-danger/30";
    }
    if (cell.status === "watch") {
      return "bg-[#B45309]/15 text-[#A14607] dark:bg-[#B45309]/30 dark:text-[#FFD39B] font-medium border-warning/30";
    }
    return "bg-[#1E7A3C]/10 text-[#1E7A3C] dark:bg-[#1E7A3C]/25 dark:text-[#A7F3D0] font-medium border-success/30";
  };

  const takeaway =
    "Engineering and Business display systemic negative promotion gaps across women and minority cohorts; Executive cohorts and small health cohorts are masked for privacy.";

  return (
    <ChartCard
      title="Department × Group Disparity Heatmap"
      takeaway={takeaway}
      tableContent={
        <TableContainer>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Department</TableHead>
                {groups.map((g) => (
                  <TableHead key={g} className="text-right">
                    {g}
                  </TableHead>
                ))}
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((row) => (
                <TableRow key={row.department}>
                  <TableCell className="font-semibold text-text-main">{row.department}</TableCell>
                  {row.cells.map((cell) => (
                    <TableCell key={cell.id} className="text-right tabular-nums">
                      {cell.isSuppressed ? (
                        <span className="italic text-text-muted">Hidden (&lt; 5)</span>
                      ) : (
                        cell.formattedValue
                      )}
                    </TableCell>
                  ))}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      }
    >
      <div className="flex flex-col gap-3">
        {/* Hidden screen reader live announcement region */}
        <div aria-live="polite" aria-atomic="true" className="sr-only">
          {liveAnnouncement}
        </div>

        {/* Sequential Legend */}
        <div className="border-border/40 flex select-none flex-wrap items-center justify-between gap-3 border-b pb-1 text-[11px] text-text-muted">
          <div className="flex items-center gap-3">
            <span className="font-semibold text-text-main">Disparity Scale:</span>
            <span className="flex items-center gap-1.5">
              <span className="border-success/40 h-3 w-3 rounded border bg-[#1E7A3C]/20" />
              <span>Balanced (≥ 0)</span>
            </span>
            <span className="flex items-center gap-1.5">
              <span className="border-warning/40 h-3 w-3 rounded border bg-[#B45309]/20" />
              <span>Watch (-5 to 0 pts)</span>
            </span>
            <span className="flex items-center gap-1.5">
              <span className="border-danger/40 h-3 w-3 rounded border bg-[#A32018]/20" />
              <span>Action needed (&lt; -5 pts)</span>
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-3 w-3 rounded border border-dashed border-border bg-[repeating-linear-gradient(45deg,transparent,transparent_2px,rgba(0,0,0,0.2)_2px,rgba(0,0,0,0.2)_4px)]" />
              <span>Suppressed (k &lt; 5)</span>
            </span>
          </div>

          <span className="hidden italic text-text-muted sm:inline">
            Use arrow keys to navigate grid
          </span>
        </div>

        {/* The Heatmap Grid */}
        <div className="overflow-x-auto pb-2">
          <div
            role="grid"
            aria-label="Department by demographic group disparity heatmap grid. Use arrow keys to navigate."
            className="grid min-w-[620px] select-none gap-1.5"
            style={{
              gridTemplateColumns: `160px repeat(${groups.length}, minmax(70px, 1fr))`,
            }}
          >
            {/* Top Header Row */}
            <div className="p-2 text-xs font-semibold uppercase tracking-wider text-text-muted">
              Faculty / Unit
            </div>
            {groups.map((group) => {
              const isColActive = hoveredColumn === group;
              return (
                <div
                  key={group}
                  role="columnheader"
                  className={`rounded-md p-2 text-center text-xs font-semibold transition-colors ${
                    isColActive
                      ? "shadow-xs bg-primary-soft font-bold text-primary"
                      : "bg-canvas/40 text-text-main"
                  }`}
                >
                  {group}
                </div>
              );
            })}

            {/* Matrix Data Rows */}
            {rows.map((row, rIdx) => {
              const isRowActive = highlightedDepartment === row.department;

              return (
                <React.Fragment key={row.department}>
                  {/* Department Row Header */}
                  <div
                    role="rowheader"
                    onMouseEnter={() => {
                      setHighlightedDepartment(row.department);
                    }}
                    onMouseLeave={() => setHighlightedDepartment(null)}
                    className={`flex items-center justify-between rounded-md p-2 text-xs font-semibold transition-colors ${
                      isRowActive
                        ? "shadow-xs bg-primary-soft font-bold text-primary"
                        : "bg-canvas/30 text-text-main"
                    }`}
                  >
                    <span className="truncate">{row.department}</span>
                  </div>

                  {/* Heatmap Cells */}
                  {row.cells.map((cell, cIdx) => {
                    const isFocused = activeCellCoord.r === rIdx && activeCellCoord.c === cIdx;
                    const cellStyle = getCellStyling(cell);

                    return (
                      <button
                        key={cell.id}
                        ref={(el) => {
                          if (cellRefs.current[rIdx]) {
                            cellRefs.current[rIdx][cIdx] = el;
                          }
                        }}
                        type="button"
                        role="gridcell"
                        tabIndex={isFocused ? 0 : -1}
                        aria-label={
                          cell.isSuppressed
                            ? `${cell.department}, ${cell.group}, Hidden for privacy`
                            : `${cell.department}, ${cell.group}, ${cell.formattedValue}, ${cell.status}`
                        }
                        onKeyDown={(e) => handleKeyDown(e, rIdx, cIdx)}
                        onFocus={() => {
                          setActiveCellCoord({ r: rIdx, c: cIdx });
                          setHighlightedDepartment(cell.department);
                          setHoveredColumn(cell.group);
                          const msg = cell.isSuppressed
                            ? `${cell.department}, ${cell.group}, Hidden for privacy`
                            : `${cell.department}, ${cell.group}, ${cell.formattedValue}`;
                          setLiveAnnouncement(msg);
                        }}
                        onBlur={() => {
                          setHighlightedDepartment(null);
                          setHoveredColumn(null);
                        }}
                        onMouseEnter={() => {
                          setHighlightedDepartment(cell.department);
                          setHoveredColumn(cell.group);
                        }}
                        onMouseLeave={() => {
                          setHighlightedDepartment(null);
                          setHoveredColumn(null);
                        }}
                        className={`flex h-11 cursor-pointer items-center justify-center rounded-lg border p-1 text-xs transition-all focus-visible:z-20 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${cellStyle} ${
                          isFocused ? "z-10 scale-105 ring-2 ring-primary" : "hover:scale-102"
                        }`}
                      >
                        {cell.isSuppressed ? (
                          <div className="flex items-center gap-1 text-[11px] font-medium">
                            <Lock className="h-3 w-3 shrink-0" aria-hidden="true" />
                            <span className="hidden sm:inline">&lt; 5</span>
                          </div>
                        ) : (
                          <span className="font-mono text-xs tabular-nums">
                            {cell.value && cell.value > 0 ? `+${cell.value}` : cell.value}
                          </span>
                        )}
                      </button>
                    );
                  })}
                </React.Fragment>
              );
            })}
          </div>
        </div>
      </div>
    </ChartCard>
  );
}
