"use client";

import * as React from "react";
import { Grid, Lock } from "lucide-react";
import { MetricDefinitionConfig } from "@/types/drilldown";

export interface DrilldownHeatmapCell {
  id: string;
  department: string;
  group: string;
  value: number | null;
  formattedValue: string;
  isSuppressed: boolean;
  headcount: number;
  status: "on_track" | "watch" | "action_needed" | "suppressed";
}

export interface DrilldownHeatmapProps {
  config: MetricDefinitionConfig;
  departments: string[];
  groups: string[];
  cells: DrilldownHeatmapCell[];
  onSelectCell?: (cell: DrilldownHeatmapCell) => void;
}

export function DrilldownHeatmap({
  config,
  departments,
  groups,
  cells,
  onSelectCell,
}: DrilldownHeatmapProps) {
  const [activeCoord, setActiveCoord] = React.useState<{ r: number; c: number }>({ r: 0, c: 0 });
  const [hoveredDept, setHoveredDept] = React.useState<string | null>(null);
  const [hoveredGroup, setHoveredGroup] = React.useState<string | null>(null);
  const [announcement, setAnnouncement] = React.useState("");

  const cellRefs = React.useRef<(HTMLButtonElement | null)[][]>([]);

  // Matrix map: `${dept}::${group}` => cell
  const cellMap = React.useMemo(() => {
    const map = new Map<string, DrilldownHeatmapCell>();
    cells.forEach((c) => {
      map.set(`${c.department}::${c.group}`, c);
    });
    return map;
  }, [cells]);

  const handleKeyDown = (e: React.KeyboardEvent, r: number, c: number) => {
    let newR = r;
    let newC = c;

    switch (e.key) {
      case "ArrowUp":
        e.preventDefault();
        newR = Math.max(0, r - 1);
        break;
      case "ArrowDown":
        e.preventDefault();
        newR = Math.min(departments.length - 1, r + 1);
        break;
      case "ArrowLeft":
        e.preventDefault();
        newC = Math.max(0, c - 1);
        break;
      case "ArrowRight":
        e.preventDefault();
        newC = Math.min(groups.length - 1, c + 1);
        break;
      default:
        return;
    }

    setActiveCoord({ r: newR, c: newC });
    cellRefs.current[newR]?.[newC]?.focus();
  };

  return (
    <div className="shadow-xs space-y-4 rounded-xl border border-border bg-surface p-5 md:p-6">
      {/* Header with Title and Legend */}
      <div className="border-border/40 flex flex-wrap items-center justify-between gap-3 border-b pb-3">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-text-main">
            <Grid className="h-4 w-4 text-primary" aria-hidden="true" />
            <span>Department &times; Demographic Group Disparity Matrix</span>
          </h2>
          <p className="text-xs text-text-muted">
            Matrix cross-tabulating departmental units against demographic segments. Use arrow keys
            to navigate cells.
          </p>
        </div>

        {/* Legend */}
        <div className="flex items-center gap-3 text-xs">
          <div className="flex items-center gap-1.5">
            <span className="rounded-xs h-3 w-3 bg-success" />
            <span className="text-text-muted">On Track</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="rounded-xs h-3 w-3 bg-warning" />
            <span className="text-text-muted">Watch</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="rounded-xs h-3 w-3 bg-danger" />
            <span className="text-text-muted">Disparity</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="rounded-xs flex h-3 w-3 items-center justify-center border border-dashed border-border bg-canvas">
              <Lock className="h-2 w-2 text-warning" />
            </span>
            <span className="text-text-muted">Hidden (k &lt; 5)</span>
          </div>
        </div>
      </div>

      {/* Screen reader live announcement */}
      <div aria-live="polite" className="sr-only">
        {announcement}
      </div>

      {/* Heatmap Matrix Grid */}
      <div className="overflow-x-auto rounded-lg border border-border">
        <table
          aria-label={`${config.title} Department Disparity Matrix`}
          className="w-full border-collapse text-center text-xs"
        >
          <thead>
            <tr className="border-b border-border bg-canvas">
              <th
                scope="col"
                className="sticky left-0 z-10 w-44 bg-canvas p-3 text-left font-bold text-text-main"
              >
                Department
              </th>
              {groups.map((group) => {
                const isColActive = hoveredGroup === group;
                return (
                  <th
                    key={group}
                    scope="col"
                    className={`min-w-[110px] p-3 font-semibold text-text-main transition-colors ${
                      isColActive ? "bg-primary-soft text-primary" : ""
                    }`}
                  >
                    {group}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody className="divide-border/60 divide-y">
            {departments.map((dept, rIdx) => {
              const isRowActive = hoveredDept === dept;
              return (
                <tr key={dept} className={isRowActive ? "bg-primary-soft/40" : ""}>
                  <th
                    scope="row"
                    className={`sticky left-0 z-10 whitespace-nowrap bg-surface p-3 text-left font-semibold text-text-main transition-colors ${
                      isRowActive ? "bg-primary-soft/60 text-primary" : ""
                    }`}
                  >
                    {dept}
                  </th>
                  {groups.map((group, cIdx) => {
                    const cell = cellMap.get(`${dept}::${group}`) || {
                      id: `${dept}-${group}`,
                      department: dept,
                      group: group,
                      value: null,
                      formattedValue: "—",
                      isSuppressed: false,
                      headcount: 0,
                      status: "on_track",
                    };

                    const isCellHovered = hoveredDept === dept && hoveredGroup === group;

                    let bgClass = "bg-canvas text-text-muted";
                    if (cell.isSuppressed) {
                      bgClass =
                        "bg-[repeating-linear-gradient(45deg,#FFF0D5,#FFF0D5_4px,#E3D3B5_4px,#E3D3B5_8px)] dark:bg-[repeating-linear-gradient(45deg,#0A1B2C,#0A1B2C_4px,#1A3654_4px,#1A3654_8px)] text-text-muted border-border/80";
                    } else if (cell.status === "on_track") {
                      bgClass = "bg-success-soft text-success hover:bg-success-soft/80";
                    } else if (cell.status === "watch") {
                      bgClass = "bg-warning-soft text-warning hover:bg-warning-soft/80";
                    } else if (cell.status === "action_needed") {
                      bgClass = "bg-danger-soft text-danger hover:bg-danger-soft/80 font-bold";
                    }

                    const ariaLabel = cell.isSuppressed
                      ? `${dept}, ${group}, Hidden for privacy`
                      : `${dept}, ${group}, ${cell.formattedValue}`;

                    return (
                      <td key={group} className="p-1">
                        <button
                          type="button"
                          ref={(el) => {
                            if (!cellRefs.current[rIdx]) cellRefs.current[rIdx] = [];
                            cellRefs.current[rIdx][cIdx] = el;
                          }}
                          role="gridcell"
                          aria-label={ariaLabel}
                          tabIndex={activeCoord.r === rIdx && activeCoord.c === cIdx ? 0 : -1}
                          onFocus={() => {
                            setActiveCoord({ r: rIdx, c: cIdx });
                            setHoveredDept(dept);
                            setHoveredGroup(group);
                            setAnnouncement(ariaLabel);
                          }}
                          onBlur={() => {
                            setHoveredDept(null);
                            setHoveredGroup(null);
                          }}
                          onMouseEnter={() => {
                            setHoveredDept(dept);
                            setHoveredGroup(group);
                          }}
                          onMouseLeave={() => {
                            setHoveredDept(null);
                            setHoveredGroup(null);
                          }}
                          onClick={() => onSelectCell?.(cell)}
                          onKeyDown={(e) => handleKeyDown(e, rIdx, cIdx)}
                          className={`flex h-11 min-h-[44px] w-full items-center justify-center rounded-md border font-mono text-xs transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${bgClass} ${
                            isCellHovered ? "shadow-xs ring-2 ring-primary" : "border-border/60"
                          }`}
                        >
                          {cell.isSuppressed ? (
                            <span className="inline-flex items-center gap-1 font-sans text-[11px] font-medium text-text-muted">
                              <Lock className="h-3 w-3 text-warning" aria-hidden="true" />
                              <span>Hidden</span>
                            </span>
                          ) : (
                            <span>{cell.formattedValue}</span>
                          )}
                        </button>
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
