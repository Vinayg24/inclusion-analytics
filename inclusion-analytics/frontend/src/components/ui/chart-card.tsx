"use client";

import * as React from "react";
import {
  AlertCircle,
  Eye,
  EyeOff,
  Maximize2,
  Minimize2,
  ShieldCheck,
  Table as TableIcon,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "./card";
import { Button } from "./button";
import { IconButton } from "./icon-button";
import { Skeleton } from "./skeleton";
import { Alert } from "./alert";
import { EmptyState } from "./empty-state";

export interface ChartCardProps {
  /** Chart title */
  title: string;
  /** Bold plain-language takeaway sentence */
  takeaway: string;
  /** Primary chart content (visual representation) */
  children: React.ReactNode;
  /** Accessible semantic table content rendered when "View as table" is toggled */
  tableContent?: React.ReactNode;
  /** Optional custom action/filter control in header */
  headerAction?: React.ReactNode;
  /** Current state */
  state?: "ready" | "loading" | "error" | "empty" | "suppressed";
  /** Error message when state === "error" */
  errorMessage?: string;
  /** Cohort size when suppressed */
  suppressedCohortSize?: number;
  /** Action on retry for error state */
  onRetry?: () => void;
  className?: string;
}

export function ChartCard({
  title,
  takeaway,
  children,
  tableContent,
  headerAction,
  state = "ready",
  errorMessage = "Unable to compute chart data.",
  suppressedCohortSize = 4,
  onRetry,
  className,
}: ChartCardProps) {
  const [viewMode, setViewMode] = React.useState<"chart" | "table">("chart");
  const [isExpanded, setIsExpanded] = React.useState(false);

  return (
    <Card
      interactive={!isExpanded}
      className={cn(
        "flex flex-col overflow-hidden transition-all duration-200",
        isExpanded && "fixed inset-4 z-50 overflow-auto rounded-2xl bg-surface shadow-2xl",
        className
      )}
    >
      {/* ── Card Header: Title, Takeaway, and Controls ── */}
      <CardHeader className="border-border/40 flex flex-col justify-between gap-3 border-b p-5 pb-3 sm:flex-row sm:items-start md:p-6">
        <div className="flex flex-col gap-1">
          <CardTitle className="text-base font-semibold leading-tight text-text-main">
            {title}
          </CardTitle>
          <CardDescription className="text-xs font-normal leading-relaxed text-text-muted md:text-sm">
            <strong className="font-semibold text-text-main">{takeaway}</strong>
          </CardDescription>
        </div>

        {/* Header Action Controls */}
        <div className="flex shrink-0 flex-wrap items-center gap-1.5 self-end sm:self-center">
          {headerAction}
          {tableContent && state === "ready" && (
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setViewMode((m) => (m === "chart" ? "table" : "chart"))}
              leftIcon={<TableIcon className="h-3.5 w-3.5" aria-hidden="true" />}
              className="min-h-[36px] px-2.5 py-1 text-xs font-semibold"
              aria-label={viewMode === "chart" ? "View chart data as table" : "View as chart"}
            >
              {viewMode === "chart" ? "View as table" : "View as chart"}
            </Button>
          )}

          <IconButton
            variant="ghost"
            size="sm"
            onClick={() => setIsExpanded((exp) => !exp)}
            aria-label={isExpanded ? "Collapse chart card" : "Expand chart card"}
            className="text-text-muted hover:text-text-main"
          >
            {isExpanded ? (
              <Minimize2 className="h-4 w-4" aria-hidden="true" />
            ) : (
              <Maximize2 className="h-4 w-4" aria-hidden="true" />
            )}
          </IconButton>
        </div>
      </CardHeader>

      {/* ── Card Content Body ── */}
      <CardContent className="flex flex-1 flex-col p-5 md:p-6">
        {state === "loading" && (
          <div className="flex flex-col gap-3 py-6">
            <Skeleton className="h-6 w-1/3" />
            <Skeleton className="h-48 w-full" />
            <div className="flex gap-2">
              <Skeleton className="h-4 w-1/4" />
              <Skeleton className="h-4 w-1/4" />
            </div>
          </div>
        )}

        {state === "error" && (
          <div className="py-6">
            <Alert variant="danger" title="Calculation Error">
              {errorMessage}
              {onRetry && (
                <div className="mt-3">
                  <Button variant="secondary" size="sm" onClick={onRetry}>
                    Retry Calculation
                  </Button>
                </div>
              )}
            </Alert>
          </div>
        )}

        {state === "empty" && (
          <div className="py-8">
            <EmptyState
              title="No data points available"
              description="Upload your latest employee dataset to generate this inclusion breakdown."
            />
          </div>
        )}

        {state === "suppressed" && (
          <div className="border-border/80 bg-canvas/60 mx-auto flex max-w-md flex-col items-center justify-center rounded-lg border p-6 py-10 text-center">
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-primary-soft text-primary">
              <ShieldCheck className="h-6 w-6" aria-hidden="true" />
            </div>
            <h4 className="mb-1 text-sm font-bold text-text-main">
              Protected by Privacy Threshold
            </h4>
            <p className="text-xs leading-relaxed text-text-muted">
              This cohort consists of {suppressedCohortSize} individuals (&lt; 5). Metric values are
              mathematically suppressed to prevent reverse-identification of individual employees.
            </p>
          </div>
        )}

        {state === "ready" && (
          <div className="flex-1">
            {viewMode === "chart" ? (
              children
            ) : (
              <div className="overflow-x-auto">{tableContent ?? children}</div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
