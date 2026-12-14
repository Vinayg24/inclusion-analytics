"use client";

import * as React from "react";
import Link from "next/link";
import { ArrowUpRight, ChevronRight, Lock, ShieldAlert, Sparkles, X } from "lucide-react";
import { BreakdownTableRow, MetricDefinitionConfig } from "@/types/drilldown";
import { Sparkline } from "@/components/ui/sparkline";
import { Button } from "@/components/ui/button";

export interface DrilldownDetailPanelProps {
  row: BreakdownTableRow | null;
  config: MetricDefinitionConfig;
  isOpen: boolean;
  onClose: () => void;
  triggerRef?: React.RefObject<HTMLElement | null>;
}

export function DrilldownDetailPanel({
  row,
  config,
  isOpen,
  onClose,
  triggerRef,
}: DrilldownDetailPanelProps) {
  const panelRef = React.useRef<HTMLDivElement>(null);
  const closeButtonRef = React.useRef<HTMLButtonElement>(null);

  // Focus trapping and Escape key management
  React.useEffect(() => {
    if (!isOpen) return;

    // Focus close button on open
    setTimeout(() => {
      closeButtonRef.current?.focus();
    }, 50);

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
        triggerRef?.current?.focus();
        return;
      }

      if (e.key === "Tab") {
        if (!panelRef.current) return;
        const focusable = panelRef.current.querySelectorAll<HTMLElement>(
          'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
        );
        if (focusable.length === 0) return;

        const firstElement = focusable[0];
        const lastElement = focusable[focusable.length - 1];

        if (e.shiftKey && document.activeElement === firstElement) {
          e.preventDefault();
          lastElement.focus();
        } else if (!e.shiftKey && document.activeElement === lastElement) {
          e.preventDefault();
          firstElement.focus();
        }
      }
    };

    const triggerEl = triggerRef?.current;
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      triggerEl?.focus();
    };
  }, [isOpen, onClose, triggerRef]);

  if (!isOpen || !row) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="detail-panel-title"
      className="backdrop-blur-xs animate-in fade-in fixed inset-0 z-50 flex justify-end overflow-hidden bg-black/50 duration-200"
    >
      {/* Background click dismiss */}
      <div className="absolute inset-0" onClick={onClose} aria-hidden="true" />

      {/* Slide-out Drawer Panel */}
      <div
        ref={panelRef}
        className="animate-in slide-in-from-right duration-250 relative z-10 flex h-full w-full max-w-md flex-col justify-between space-y-6 overflow-y-auto border-l border-border bg-surface p-6 shadow-2xl"
      >
        <div className="space-y-6">
          {/* Top Bar with Department Badge and Close */}
          <div className="border-border/40 flex items-center justify-between border-b pb-4">
            <div>
              <span className="text-[10px] font-bold uppercase tracking-wider text-primary">
                {row.department}
              </span>
              <h2 id="detail-panel-title" className="mt-0.5 text-xl font-bold text-text-main">
                {row.group}
              </h2>
            </div>
            <button
              ref={closeButtonRef}
              type="button"
              aria-label="Close details panel"
              onClick={onClose}
              className="flex min-h-[44px] min-w-[44px] items-center justify-center rounded-lg p-2 text-text-muted transition-colors hover:bg-canvas hover:text-text-main focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            >
              <X className="h-5 w-5" aria-hidden="true" />
            </button>
          </div>

          {/* Privacy Warning for Suppressed Cohorts */}
          {row.isSuppressed ? (
            <div className="border-warning/40 bg-warning-soft/30 space-y-2 rounded-xl border p-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-warning">
                <Lock className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>Confidential Micro-Cohort (Headcount &lt; 5)</span>
              </div>
              <p className="text-xs leading-relaxed text-text-muted">
                This subgroup consists of fewer than 5 individuals. To prevent demographic
                re-identification and protect personnel confidentiality, exact numerical values and
                longitudinal trends are masked.
              </p>
            </div>
          ) : (
            /* Key Numerical Metrics */
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                {/* Metric Value */}
                <div className="space-y-1 rounded-xl border border-border bg-canvas p-3.5">
                  <span className="text-[10px] font-bold uppercase text-text-muted">
                    {config.shortTitle} Value
                  </span>
                  <div className="font-mono text-2xl font-bold tabular-nums text-text-main">
                    {row.formattedValue}
                  </div>
                  <span className="block text-[10px] text-text-muted">
                    Benchmark: {row.formattedReference}
                  </span>
                </div>

                {/* Headcount */}
                <div className="space-y-1 rounded-xl border border-border bg-canvas p-3.5">
                  <span className="text-[10px] font-bold uppercase text-text-muted">
                    Total Headcount (N)
                  </span>
                  <div className="font-mono text-2xl font-bold tabular-nums text-text-main">
                    {row.headcount}
                  </div>
                  <span className="block text-[10px] text-text-muted">Active personnel</span>
                </div>
              </div>

              {/* Longitudinal Sparkline Trend */}
              {row.sparkline && row.sparkline.length > 0 && (
                <div className="space-y-2 rounded-xl border border-border bg-canvas p-4">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-text-main">6-Month Trend Trajectory</span>
                    <span
                      className={`font-mono font-bold ${
                        (row.difference ?? 0) < 0 ? "text-danger" : "text-success"
                      }`}
                    >
                      {row.formattedDifference}
                    </span>
                  </div>
                  <div className="h-14 w-full pt-2">
                    <Sparkline
                      data={row.sparkline}
                      tone={(row.difference ?? 0) < 0 ? "danger" : "success"}
                      height={44}
                    />
                  </div>
                </div>
              )}

              {/* Institution Average Comparison */}
              <div className="border-border/80 bg-surface-elevated/60 space-y-2 rounded-xl border p-4 text-xs">
                <h3 className="flex items-center gap-1.5 font-bold text-text-main">
                  <Sparkles className="h-4 w-4 text-primary" aria-hidden="true" />
                  <span>Institutional Context</span>
                </h3>
                <p className="leading-relaxed text-text-muted">
                  Across Demo University, the institutional average for {config.title} is{" "}
                  <strong className="font-mono text-text-main">
                    {row.institutionAvg.toFixed(2)}
                  </strong>
                  . This department cohort ranks in the{" "}
                  <strong className="text-text-main">
                    {row.status === "on_track"
                      ? "top tier (on track)"
                      : row.status === "watch"
                        ? "middle band (watch)"
                        : "action needed quadrant"}
                  </strong>
                  .
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Footer Actions */}
        <div className="border-border/40 flex flex-col gap-2 border-t pt-4">
          <Link
            href="/alerts"
            className="text-on-primary inline-flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-lg bg-primary px-4 py-2.5 text-xs font-semibold transition-colors hover:bg-primary-hover"
          >
            <span>Review Automated Alerts</span>
            <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
          <Button variant="outline" size="sm" onClick={onClose} className="min-h-[44px] w-full">
            Dismiss
          </Button>
        </div>
      </div>
    </div>
  );
}
