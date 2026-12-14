"use client";

import * as React from "react";
import { HelpCircle, Info, Scale, Users } from "lucide-react";
import { cn } from "@/lib/utils";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { DepartmentMedianComparison } from "@/types/ml";

export interface FactorComparisonChartProps {
  department: string;
  comparisons: DepartmentMedianComparison[];
  className?: string;
}

export function FactorComparisonChart({
  department,
  comparisons,
  className,
}: FactorComparisonChartProps) {
  if (!comparisons || comparisons.length === 0) return null;

  return (
    <Card className={cn("overflow-hidden border border-border bg-surface", className)}>
      <CardHeader className="border-border/40 border-b p-5 pb-3">
        <div className="flex items-center gap-2">
          <Scale className="h-5 w-5 text-primary dark:text-[#7FB8E6]" aria-hidden="true" />
          <CardTitle className="text-base font-semibold text-text-main">
            Compare to Typical in {department}
          </CardTitle>
        </div>
        <CardDescription className="mt-1 text-xs leading-relaxed text-text-muted">
          Aggregated departmental benchmarks to provide context without identifying other
          colleagues.
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-4 p-5">
        <div
          role="list"
          aria-label="Department comparison benchmarks"
          className="divide-border/40 divide-y"
        >
          {comparisons.map((item, idx) => (
            <div
              key={idx}
              role="listitem"
              tabIndex={0}
              aria-label={`${item.label}: Employee value is ${item.employee_value}, Department median is ${item.department_median}. ${item.difference_note}`}
              className="focus-visible:ring-focus-ring hover:bg-surface-elevated/50 -mx-2 flex flex-col justify-between gap-2 rounded-lg px-2 py-3 outline-none transition-colors first:pt-0 last:pb-0 focus-visible:ring-2 sm:flex-row sm:items-center"
            >
              <div className="flex flex-col">
                <span className="text-sm font-semibold text-text-main">{item.label}</span>
                <span className="text-xs text-text-muted">{item.difference_note}</span>
              </div>

              <div className="flex shrink-0 items-center gap-4 text-xs">
                {/* Employee Value */}
                <div className="flex flex-col items-end">
                  <span className="text-[11px] font-medium text-text-muted">This Staff Member</span>
                  <span className="text-sm font-bold tabular-nums text-primary dark:text-[#7FB8E6]">
                    {item.employee_value}
                  </span>
                </div>

                <div className="bg-border/60 h-8 w-px" aria-hidden="true" />

                {/* Department Median */}
                <div className="flex flex-col items-end">
                  <span className="text-[11px] font-medium text-text-muted">Department Median</span>
                  <span className="text-sm font-bold tabular-nums text-text-main">
                    {item.department_median}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Privacy Note */}
        <div className="border-border/60 flex items-center gap-2 rounded-lg border bg-surface-elevated p-2.5 text-xs text-text-muted">
          <Users className="h-3.5 w-3.5 shrink-0 text-text-muted" aria-hidden="true" />
          <span>
            Departmental median aggregates combine 5+ individuals to ensure no single
            employee&apos;s data is identifiable.
          </span>
        </div>
      </CardContent>
    </Card>
  );
}
