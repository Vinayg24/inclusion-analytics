import * as React from "react";
import Link from "next/link";
import { AlertItem } from "@/types/alerts";
import { SeverityBadge } from "@/components/alerts/alert-card";
import { useAlertsList, useAlertsSummary } from "@/hooks/use-alerts";
import { ShieldAlert, ChevronRight, CheckCircle2, AlertTriangle, ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";

export function NeedsAttentionWidget() {
  const { summary } = useAlertsSummary();
  const { data, isLoading } = useAlertsList({
    status: "open",
    page: 1,
    page_size: 3,
  });

  const alerts = data?.items?.slice(0, 3) || [];
  const openCount = summary?.total_open ?? alerts.length;

  return (
    <section
      aria-label="Needs Attention Alerts Overview"
      className="shadow-xs flex flex-col space-y-4 rounded-xl border border-border bg-surface p-5"
    >
      {/* Widget Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-[#D55E00]/15 text-[#D55E00] dark:text-[#E07D38]">
            <ShieldAlert className="h-4 w-4" aria-hidden="true" />
          </div>
          <div>
            <h2 className="text-sm font-bold leading-tight text-text-main">Needs Attention</h2>
            <span className="text-[11px] leading-none text-text-muted">
              {openCount} active anomalous conditions
            </span>
          </div>
        </div>

        <Link
          href="/alerts"
          className="focus-visible:ring-focus-ring inline-flex items-center gap-1 rounded px-1 text-xs font-semibold text-primary hover:underline focus-visible:outline-none focus-visible:ring-2"
        >
          <span>View all</span>
          <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
        </Link>
      </div>

      {/* Loading Skeleton */}
      {isLoading && (
        <div className="animate-pulse space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-16 space-y-2 rounded-lg border border-border bg-canvas p-3">
              <div className="h-3 w-1/3 rounded bg-slate-200 dark:bg-slate-700" />
              <div className="h-4 w-3/4 rounded bg-slate-200 dark:bg-slate-700" />
            </div>
          ))}
        </div>
      )}

      {/* Empty State */}
      {!isLoading && alerts.length === 0 && (
        <div className="border-border/70 flex flex-col items-center justify-center space-y-2 rounded-lg border bg-canvas p-4 py-6 text-center">
          <CheckCircle2 className="h-8 w-8 text-emerald-500" aria-hidden="true" />
          <h3 className="text-xs font-bold text-text-main">Everything is Within Limits</h3>
          <p className="max-w-xs text-[11px] text-text-muted">
            No active disparities or turnover concentrations breached institutional thresholds.
          </p>
        </div>
      )}

      {/* Top 3 Alerts List */}
      {!isLoading && alerts.length > 0 && (
        <div className="space-y-2.5">
          {alerts.map((alert) => (
            <Link
              key={alert.id}
              href={`/alerts?alertId=${encodeURIComponent(alert.id)}`}
              className={cn(
                "group relative block rounded-lg border border-border bg-canvas p-3 transition-all duration-150",
                "hover:shadow-xs hover:border-primary/50 focus-visible:ring-focus-ring hover:-translate-y-0.5 focus-visible:outline-none focus-visible:ring-2"
              )}
            >
              <div className="flex items-center justify-between gap-2">
                <SeverityBadge severity={alert.severity} />
                {alert.scope.department && (
                  <span className="rounded border border-border bg-surface px-2 py-0.5 text-[10px] font-semibold text-text-muted">
                    {alert.scope.department}
                  </span>
                )}
              </div>

              <h4 className="mt-1.5 line-clamp-1 text-xs font-bold text-text-main transition-colors group-hover:text-primary">
                {alert.title}
              </h4>
              <p className="mt-0.5 line-clamp-1 text-[11px] text-text-muted">{alert.message}</p>
            </Link>
          ))}
        </div>
      )}
    </section>
  );
}
