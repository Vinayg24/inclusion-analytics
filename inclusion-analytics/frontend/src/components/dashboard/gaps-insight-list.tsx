"use client";

import * as React from "react";
import Link from "next/link";
import { AlertCircle, ArrowRight, CheckCircle2, ChevronRight, ShieldAlert } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { MetricsInsightsResponse } from "@/types/metrics";
import { useCrossHighlight } from "./cross-highlight-context";

export interface GapsInsightListProps {
  insightsData?: MetricsInsightsResponse;
  isLoading?: boolean;
}

export function GapsInsightList({ insightsData, isLoading = false }: GapsInsightListProps) {
  const { setHighlightedDepartment } = useCrossHighlight();

  if (isLoading || !insightsData) {
    return (
      <Card id="gaps-review" className="shadow-xs h-full animate-pulse border-border bg-surface">
        <CardHeader className="pb-3">
          <div className="bg-border/60 h-5 w-32 rounded" />
        </CardHeader>
        <CardContent className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="bg-canvas/60 h-20 space-y-2 rounded-lg p-3">
              <div className="bg-border/50 h-4 w-40 rounded" />
              <div className="bg-border/40 h-3 w-56 rounded" />
            </div>
          ))}
        </CardContent>
      </Card>
    );
  }

  const items = insightsData.items || [];

  return (
    <Card
      id="gaps-review"
      className="shadow-xs flex h-full flex-col justify-between border-border bg-surface"
    >
      <CardHeader className="border-border/40 flex flex-row items-center justify-between border-b p-5 pb-3">
        <div>
          <CardTitle className="flex items-center gap-2 text-base font-bold">
            <span>Gaps to Review</span>
            <Badge variant="danger" dot className="text-xs">
              {items.length} Active
            </Badge>
          </CardTitle>
          <p className="mt-0.5 text-xs text-text-muted">
            Statistical disparities flagged for administrative action
          </p>
        </div>
      </CardHeader>

      <CardContent className="flex flex-1 flex-col justify-between gap-3 p-4">
        {items.length === 0 ? (
          <div className="my-auto space-y-2 py-8 text-center">
            <CheckCircle2 className="mx-auto h-8 w-8 text-success" aria-hidden="true" />
            <h4 className="text-sm font-semibold text-text-main">No Active Disparities</h4>
            <p className="mx-auto max-w-xs text-xs text-text-muted">
              All monitored demographic groups are within balanced thresholds across all
              departments.
            </p>
          </div>
        ) : (
          <div className="space-y-2.5">
            {items.map((insight) => (
              <a
                key={insight.id}
                href={insight.drillDownHref || "#department-table"}
                onMouseEnter={() => setHighlightedDepartment(insight.department || null)}
                onMouseLeave={() => setHighlightedDepartment(null)}
                onFocus={() => setHighlightedDepartment(insight.department || null)}
                onBlur={() => setHighlightedDepartment(null)}
                className="border-border/70 bg-canvas/40 hover:border-primary/50 group block rounded-xl border p-3 transition-all hover:bg-canvas focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                aria-label={`${insight.title}. Click to inspect departmental details.`}
              >
                <div className="flex items-start gap-2.5">
                  <div className="mt-0.5 shrink-0">
                    {insight.severity === "action_needed" ? (
                      <ShieldAlert className="h-4 w-4 text-danger" aria-hidden="true" />
                    ) : (
                      <AlertCircle className="h-4 w-4 text-warning" aria-hidden="true" />
                    )}
                  </div>
                  <div className="flex-1 space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[11px] font-semibold uppercase tracking-wider text-text-muted">
                        {insight.department} · {insight.metricLabel}
                      </span>
                      <ChevronRight className="h-3 w-3 text-text-muted transition-transform group-hover:translate-x-0.5 group-hover:text-primary" />
                    </div>
                    <p className="text-xs font-semibold leading-snug text-text-main transition-colors group-hover:text-primary">
                      {insight.title}
                    </p>
                    <p className="line-clamp-2 text-[11px] leading-relaxed text-text-muted">
                      {insight.description}
                    </p>
                  </div>
                </div>
              </a>
            ))}
          </div>
        )}

        <div className="border-border/40 flex items-center justify-between border-t pt-2 text-xs">
          <span className="text-text-muted">Updated from baseline audit</span>
          <a
            href="#department-table"
            className="flex items-center gap-1 font-semibold text-primary hover:underline"
          >
            Audit details <ArrowRight className="h-3 w-3" />
          </a>
        </div>
      </CardContent>
    </Card>
  );
}
