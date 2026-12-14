import * as React from "react";
import { AlertItem, AlertSeverity } from "@/types/alerts";
import { BulletBar } from "./bullet-bar";
import { Badge } from "@/components/ui/badge";
import { AlertTriangle, Eye, Info, Calendar, Clock, ChevronRight, ShieldAlert } from "lucide-react";
import { cn } from "@/lib/utils";

export interface AlertCardProps {
  alert: AlertItem;
  onSelect: (alert: AlertItem) => void;
  className?: string;
}

export function SeverityBadge({ severity }: { severity: AlertSeverity }) {
  if (severity === "action") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-[#D55E00]/30 bg-[#D55E00]/15 px-2.5 py-1 text-xs font-bold text-[#D55E00] dark:bg-[#D55E00]/25 dark:text-[#E07D38]">
        <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>Action needed</span>
      </span>
    );
  }

  if (severity === "watch") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-[#07518A]/30 bg-[#07518A]/15 px-2.5 py-1 text-xs font-semibold text-[#07518A] dark:bg-[#07518A]/30 dark:text-[#7FB8E6]">
        <Eye className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>Watch</span>
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
      <Info className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>Info</span>
    </span>
  );
}

export function StatusBadge({ status }: { status: AlertItem["status"] }) {
  if (status === "acknowledged") {
    return <Badge variant="warning">Acknowledged</Badge>;
  }
  if (status === "resolved") {
    return <Badge variant="success">Resolved</Badge>;
  }
  return (
    <Badge variant="danger" dot>
      Open
    </Badge>
  );
}

export function AlertCard({ alert, onSelect, className }: AlertCardProps) {
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      onSelect(alert);
    }
  };

  const firstSeen = new Date(alert.first_seen_at).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
  });
  const lastSeen = new Date(alert.last_seen_at).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
  });

  return (
    <div
      role="button"
      tabIndex={0}
      onClick={() => onSelect(alert)}
      onKeyDown={handleKeyDown}
      aria-label={`Alert: ${alert.title}. Severity: ${alert.severity}. Status: ${alert.status}. Press Enter to view detail.`}
      className={cn(
        "shadow-xs group relative flex cursor-pointer flex-col justify-between gap-4 rounded-xl border border-border bg-surface p-5 transition-all duration-150 ease-out md:flex-row md:items-center",
        "hover:border-primary/40 hover:-translate-y-0.5 hover:shadow-md active:scale-[0.99] motion-reduce:transform-none motion-reduce:transition-none",
        "focus-visible:ring-focus-ring focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
        className
      )}
    >
      {/* Left Column: Severity, Title, Plain-Language Message, Scopes */}
      <div className="min-w-0 flex-1 space-y-2.5">
        <div className="flex flex-wrap items-center gap-2.5">
          <SeverityBadge severity={alert.severity} />
          <StatusBadge status={alert.status} />

          {/* Department and Demographic chips */}
          {alert.scope.department && (
            <span className="rounded-md border border-border bg-canvas px-2 py-0.5 text-[11px] font-semibold text-text-muted">
              {alert.scope.department}
            </span>
          )}
          {alert.scope.group_key && (
            <span className="rounded-md border border-border bg-canvas px-2 py-0.5 text-[11px] font-semibold text-text-muted">
              {alert.scope.group_key}
            </span>
          )}
          {alert.scope.job_level && (
            <span className="rounded-md border border-border bg-canvas px-2 py-0.5 text-[11px] font-semibold text-text-muted">
              {alert.scope.job_level}
            </span>
          )}
        </div>

        <div>
          <h2 className="truncate text-base font-bold tracking-tight text-text-main transition-colors group-hover:text-primary">
            {alert.title}
          </h2>
          <p className="mt-0.5 line-clamp-2 text-sm leading-relaxed text-text-muted">
            {alert.message}
          </p>
        </div>

        {/* Timestamps */}
        <div className="flex flex-wrap items-center gap-4 pt-1 text-xs text-text-muted">
          <span
            className="inline-flex items-center gap-1.5"
            title={`First detected on ${alert.first_seen_at}`}
          >
            <Calendar className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>First seen: {firstSeen}</span>
          </span>
          <span
            className="inline-flex items-center gap-1.5"
            title={`Last verified on ${alert.last_seen_at}`}
          >
            <Clock className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>Last seen: {lastSeen}</span>
          </span>
        </div>
      </div>

      {/* Right Column: Bullet bar & Drill arrow */}
      <div className="border-border/60 flex shrink-0 flex-col items-start gap-4 border-t pt-2 sm:flex-row sm:items-center md:flex-col md:border-t-0 md:pt-0 lg:flex-row">
        {alert.value !== undefined && (
          <BulletBar
            value={alert.value}
            threshold={alert.threshold}
            type={alert.type}
            className="w-full sm:w-56"
          />
        )}
        <div className="hidden h-8 w-8 shrink-0 items-center justify-center rounded-full text-text-muted transition-colors group-hover:bg-primary-soft group-hover:text-primary sm:flex">
          <ChevronRight className="h-5 w-5" aria-hidden="true" />
        </div>
      </div>
    </div>
  );
}
