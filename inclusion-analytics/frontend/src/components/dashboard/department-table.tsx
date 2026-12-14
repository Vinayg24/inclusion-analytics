"use client";

import * as React from "react";
import Link from "next/link";
import { ArrowRight, Lock, ShieldCheck } from "lucide-react";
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
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { TermTooltip } from "@/components/ui/tooltip";
import { FIXTURE_DEPARTMENTS_TABLE } from "@/mocks/fixtures";
import { PLAIN_LANGUAGE_COPY } from "@/lib/copy";
import { useCrossHighlight } from "./cross-highlight-context";

export interface DepartmentTableProps {
  departments?: typeof FIXTURE_DEPARTMENTS_TABLE;
}

export function DepartmentTable({ departments = FIXTURE_DEPARTMENTS_TABLE }: DepartmentTableProps) {
  const { highlightedDepartment, setHighlightedDepartment } = useCrossHighlight();

  return (
    <Card id="department-table" className="shadow-xs border-border bg-surface">
      <CardHeader className="border-border/40 flex flex-row items-center justify-between border-b p-5 pb-3">
        <div>
          <CardTitle className="text-base font-bold">
            Departmental Breakdown & Equity Audits
          </CardTitle>
          <p className="mt-0.5 text-xs text-text-muted">
            Comparative demographic distribution and salary parity ratios across faculties.
          </p>
        </div>
        <Link href="/alerts">
          <Button variant="ghost" size="sm" rightIcon={<ArrowRight className="h-3.5 w-3.5" />}>
            View all audits
          </Button>
        </Link>
      </CardHeader>

      <CardContent className="p-0">
        <TableContainer>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Faculty / Department</TableHead>
                <TableHead className="text-right">Headcount</TableHead>
                <TableHead className="text-right">Women (%)</TableHead>
                <TableHead className="text-right">
                  <TermTooltip
                    term={PLAIN_LANGUAGE_COPY.underRepresentedGroups.label}
                    definition={PLAIN_LANGUAGE_COPY.underRepresentedGroups.tooltip}
                  />
                </TableHead>
                <TableHead className="text-right">
                  <TermTooltip
                    term={PLAIN_LANGUAGE_COPY.payRatio.label}
                    definition={PLAIN_LANGUAGE_COPY.payRatio.tooltip}
                  />
                </TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {departments.map((dept) => {
                const isHighlighted = highlightedDepartment === dept.department;
                const isOtherHighlighted = highlightedDepartment && !isHighlighted;

                return (
                  <TableRow
                    key={dept.id}
                    tabIndex={0}
                    onMouseEnter={() => setHighlightedDepartment(dept.department)}
                    onMouseLeave={() => setHighlightedDepartment(null)}
                    onFocus={() => setHighlightedDepartment(dept.department)}
                    onBlur={() => setHighlightedDepartment(null)}
                    className={`cursor-pointer transition-all focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary ${
                      isHighlighted
                        ? "bg-primary-soft/60 font-semibold"
                        : isOtherHighlighted
                          ? "opacity-40"
                          : ""
                    } ${dept.headcount < 5 ? "bg-canvas/40" : ""}`}
                  >
                    {/* Department Name */}
                    <TableCell className="flex items-center gap-2 font-semibold text-text-main">
                      {dept.headcount < 5 ? (
                        <ShieldCheck className="h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
                      ) : null}
                      <span>{dept.department}</span>
                    </TableCell>

                    {/* Headcount */}
                    <TableCell className="text-right font-semibold tabular-nums">
                      {dept.headcount.toLocaleString()}
                    </TableCell>

                    {/* Women % (Suppressed if < 5) */}
                    <TableCell className="text-right tabular-nums">
                      {dept.womenSuppressed ? (
                        <span className="flex items-center justify-end gap-1 italic text-text-muted">
                          <Lock className="h-3 w-3 shrink-0" aria-hidden="true" />
                          <span>Hidden (&lt; 5)</span>
                        </span>
                      ) : (
                        `${dept.womenPercentage?.toFixed(1)}%`
                      )}
                    </TableCell>

                    {/* Under-represented Groups % (Suppressed if < 5) */}
                    <TableCell className="text-right tabular-nums">
                      {dept.urgSuppressed ? (
                        <span className="flex items-center justify-end gap-1 italic text-text-muted">
                          <Lock className="h-3 w-3 shrink-0" aria-hidden="true" />
                          <span>Hidden (&lt; 5)</span>
                        </span>
                      ) : (
                        `${dept.urgPercentage?.toFixed(1)}%`
                      )}
                    </TableCell>

                    {/* Pay Ratio (Suppressed if < 5) */}
                    <TableCell className="text-right font-bold tabular-nums">
                      {dept.payRatioSuppressed ? (
                        <span className="italic text-text-muted">Protected</span>
                      ) : (
                        <span
                          className={
                            dept.payRatio && dept.payRatio < 0.9 ? "text-warning" : "text-text-main"
                          }
                        >
                          {dept.payRatio?.toFixed(2)}
                        </span>
                      )}
                    </TableCell>

                    {/* Status Badge */}
                    <TableCell>
                      <Badge
                        variant={
                          dept.status === "action_needed"
                            ? "danger"
                            : dept.status === "watch"
                              ? "warning"
                              : dept.status === "suppressed"
                                ? "default"
                                : "success"
                        }
                        dot
                      >
                        {dept.statusLabel}
                      </Badge>
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </TableContainer>
      </CardContent>
    </Card>
  );
}
