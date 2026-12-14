"use client";

import * as React from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Lock, ShieldAlert } from "lucide-react";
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
import { DepartmentRiskSummary } from "@/types/ml";

export interface DepartmentRiskStackedBarProps {
  departments: DepartmentRiskSummary[];
  className?: string;
}

export function DepartmentRiskStackedBar({
  departments,
  className,
}: DepartmentRiskStackedBarProps) {
  const [activeDepartment, setActiveDepartment] = React.useState<string | null>(null);

  // Compute highest department headcount for scaling
  const maxHeadcount = React.useMemo(() => {
    let m = 100;
    for (const d of departments) {
      if (d.total_headcount) m = Math.max(m, d.total_headcount);
    }
    return Math.ceil(m / 50) * 50;
  }, [departments]);

  // Overall summary takeaway
  const highestRiskDept = React.useMemo(() => {
    const valid = departments.filter((d) => !d.suppressed && d.high_risk_percentage !== null);
    if (!valid.length) return null;
    return valid.reduce((prev, curr) =>
      (curr.high_risk_percentage || 0) > (prev.high_risk_percentage || 0) ? curr : prev
    );
  }, [departments]);

  const takeaway = highestRiskDept
    ? `${highestRiskDept.department} exhibits the highest proportion of elevated turnover risk (${(highestRiskDept.high_risk_percentage || 0).toFixed(1)}% High Risk).`
    : "Turnover risk is distributed across academic departments with privacy suppression applied.";

  // Table alternative content
  const tableContent = (
    <TableContainer>
      <Table aria-label="Turnover risk distribution by department table">
        <TableHeader>
          <TableRow>
            <TableHead>Department</TableHead>
            <TableHead className="text-right">Total Evaluated</TableHead>
            <TableHead className="text-right">Low Risk</TableHead>
            <TableHead className="text-right">Medium Risk</TableHead>
            <TableHead className="text-right">High Risk</TableHead>
            <TableHead className="text-right">High Risk %</TableHead>
            <TableHead>Privacy Status</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {departments.map((dept, i) => {
            const isSuppressed = dept.suppressed || dept.complementary_suppressed;
            return (
              <TableRow key={i}>
                <TableCell className="font-semibold text-text-main">{dept.department}</TableCell>
                <TableCell className="text-right tabular-nums">
                  {isSuppressed ? (
                    <span className="italic text-text-muted">Hidden (&lt; 5)</span>
                  ) : (
                    dept.total_headcount
                  )}
                </TableCell>
                <TableCell className="text-right tabular-nums">
                  {isSuppressed ? "—" : dept.low_risk_count}
                </TableCell>
                <TableCell className="text-right tabular-nums">
                  {isSuppressed ? "—" : dept.medium_risk_count}
                </TableCell>
                <TableCell className="text-right font-bold tabular-nums text-[#D55E00]">
                  {isSuppressed ? "—" : dept.high_risk_count}
                </TableCell>
                <TableCell className="text-right font-bold tabular-nums">
                  {isSuppressed ? "—" : `${(dept.high_risk_percentage || 0).toFixed(1)}%`}
                </TableCell>
                <TableCell>
                  {isSuppressed ? (
                    <Badge variant="warning" dot>
                      Privacy Suppressed
                    </Badge>
                  ) : (
                    <Badge variant="success" dot>
                      Published
                    </Badge>
                  )}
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
      title="Turnover Risk Profile by Department"
      takeaway={takeaway}
      tableContent={tableContent}
      className={className}
    >
      <div className="flex flex-col gap-4">
        {/* Legend with Icons + Text (Never color alone) */}
        <div
          role="region"
          aria-label="Risk Summary Legend"
          className="border-border/60 flex flex-wrap items-center gap-4 rounded-lg border bg-surface px-3 py-2 text-xs text-text-muted"
        >
          <span className="font-semibold text-text-main">Categories:</span>

          {/* Low Risk */}
          <div className="flex items-center gap-1.5">
            <span
              className="border-primary/40 inline-block h-3.5 w-5 rounded border bg-[#07518A] dark:bg-[#7FB8E6]"
              aria-hidden="true"
            />
            <span className="flex items-center gap-1 font-medium text-text-main">
              <CheckCircle2
                className="h-3.5 w-3.5 text-primary dark:text-[#7FB8E6]"
                aria-hidden="true"
              />
              <span>Low Risk (&lt; 20%)</span>
            </span>
          </div>

          {/* Medium Risk */}
          <div className="flex items-center gap-1.5">
            <span
              className="inline-block h-3.5 w-5 rounded border border-amber-600/40 bg-[#D97706]"
              aria-hidden="true"
            />
            <span className="flex items-center gap-1 font-medium text-text-main">
              <AlertCircle className="h-3.5 w-3.5 text-[#D97706]" aria-hidden="true" />
              <span>Medium Risk (20–45%)</span>
            </span>
          </div>

          {/* High Risk */}
          <div className="flex items-center gap-1.5">
            <span
              className="inline-block h-3.5 w-5 rounded border border-[#B34700] bg-[#D55E00]"
              aria-hidden="true"
            />
            <span className="flex items-center gap-1 font-semibold text-text-main">
              <AlertTriangle className="h-3.5 w-3.5 text-[#D55E00]" aria-hidden="true" />
              <span>High Risk (&ge; 45%)</span>
            </span>
          </div>

          {/* Suppressed */}
          <div className="ml-auto flex items-center gap-1.5">
            <span
              className="inline-block h-3.5 w-5 rounded border border-border"
              style={{
                backgroundImage:
                  "repeating-linear-gradient(45deg, rgba(100,116,139,0.3), rgba(100,116,139,0.3) 3px, transparent 3px, transparent 6px)",
              }}
              aria-hidden="true"
            />
            <span className="flex items-center gap-1 text-text-muted">
              <Lock className="h-3.5 w-3.5 text-warning" aria-hidden="true" />
              <span>Hidden (fewer than 5 people)</span>
            </span>
          </div>
        </div>

        {/* Stacked Bars List */}
        <div role="list" aria-label="Department risk stacked bars list" className="space-y-4 pt-1">
          {departments.map((dept, idx) => {
            const isSuppressed = dept.suppressed || dept.complementary_suppressed;
            const total = dept.total_headcount || 0;
            const low = dept.low_risk_count || 0;
            const med = dept.medium_risk_count || 0;
            const high = dept.high_risk_count || 0;

            const lowPct = total > 0 ? (low / total) * 100 : 0;
            const medPct = total > 0 ? (med / total) * 100 : 0;
            const highPct = total > 0 ? (high / total) * 100 : 0;

            // Bar width relative to max headcount in university
            const relativeWidthPct =
              maxHeadcount > 0 ? Math.min(100, (total / maxHeadcount) * 100) : 100;

            const isHovered = activeDepartment === dept.department;

            return (
              <div
                key={idx}
                role="listitem"
                tabIndex={0}
                onMouseEnter={() => setActiveDepartment(dept.department)}
                onMouseLeave={() => setActiveDepartment(null)}
                onFocus={() => setActiveDepartment(dept.department)}
                onBlur={() => setActiveDepartment(null)}
                className={cn(
                  "focus-visible:ring-focus-ring flex flex-col gap-1.5 rounded-lg p-2 outline-none transition-colors focus-visible:ring-2",
                  isHovered && "bg-surface-elevated/80 shadow-xs"
                )}
                aria-label={
                  isSuppressed
                    ? `${dept.department}: Hidden for individual privacy (< 5 people).`
                    : `${dept.department}: ${total} people. Low risk: ${low}, Medium risk: ${med}, High risk: ${high} (${(dept.high_risk_percentage || 0).toFixed(1)}%).`
                }
              >
                {/* Department Header */}
                <div className="flex items-center justify-between text-xs font-medium md:text-sm">
                  <span className="truncate pr-2 font-semibold text-text-main">
                    {dept.department}
                  </span>
                  <div className="flex shrink-0 items-center gap-2 text-xs tabular-nums text-text-muted">
                    {isSuppressed ? (
                      <span className="inline-flex items-center gap-1 font-medium text-warning">
                        <Lock className="h-3 w-3" aria-hidden="true" />
                        Hidden (fewer than 5 people)
                      </span>
                    ) : (
                      <>
                        <span>{total} staff</span>
                        <span className="text-border">|</span>
                        <span className="font-bold text-[#D55E00]">
                          {(dept.high_risk_percentage || 0).toFixed(1)}% high risk
                        </span>
                      </>
                    )}
                  </div>
                </div>

                {/* Horizontal Bar Track */}
                <div className="border-border/50 relative flex h-8 w-full items-center overflow-hidden rounded-md border bg-canvas">
                  {isSuppressed ? (
                    /* Hatched Privacy Suppressed Bar */
                    <div
                      className="flex h-full w-full select-none items-center justify-center text-xs font-semibold text-text-muted"
                      style={{
                        backgroundImage:
                          "repeating-linear-gradient(45deg, rgba(161, 70, 7, 0.15), rgba(161, 70, 7, 0.15) 6px, transparent 6px, transparent 12px)",
                      }}
                    >
                      <span className="bg-surface/90 border-warning/30 shadow-xs flex items-center gap-1 rounded border px-2.5 py-0.5 text-xs text-warning">
                        <Lock className="h-3.5 w-3.5" aria-hidden="true" />
                        Hidden (fewer than 5 people)
                      </span>
                    </div>
                  ) : (
                    /* Stacked Segments container scaled to relative headcount */
                    <div
                      className="flex h-full items-center transition-all duration-300"
                      style={{ width: `${Math.max(30, relativeWidthPct)}%` }}
                    >
                      {/* Low Risk Segment */}
                      {low > 0 && (
                        <div
                          style={{ width: `${lowPct}%` }}
                          className="flex h-full select-none items-center justify-center overflow-hidden border-r border-white/20 bg-[#07518A] px-1 text-[11px] font-bold text-white transition-all dark:bg-[#7FB8E6] dark:text-[#0A1B2C]"
                          title={`Low Risk: ${low} people (${lowPct.toFixed(1)}%)`}
                        >
                          {lowPct > 12 && <span>{low}</span>}
                        </div>
                      )}

                      {/* Medium Risk Segment */}
                      {med > 0 && (
                        <div
                          style={{ width: `${medPct}%` }}
                          className="flex h-full select-none items-center justify-center overflow-hidden border-r border-white/20 bg-[#D97706] px-1 text-[11px] font-bold text-white transition-all"
                          title={`Medium Risk: ${med} people (${medPct.toFixed(1)}%)`}
                        >
                          {medPct > 10 && <span>{med}</span>}
                        </div>
                      )}

                      {/* High Risk Segment */}
                      {high > 0 && (
                        <div
                          style={{ width: `${highPct}%` }}
                          className="flex h-full select-none items-center justify-center overflow-hidden bg-[#D55E00] px-1 text-[11px] font-bold text-white transition-all"
                          title={`High Risk: ${high} people (${highPct.toFixed(1)}%)`}
                        >
                          {highPct > 8 && <span>{high}</span>}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </ChartCard>
  );
}
