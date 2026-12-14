import * as React from "react";
import Link from "next/link";
import { AlertItem } from "@/types/alerts";
import { SeverityBadge, StatusBadge } from "./alert-card";
import { BulletBar } from "./bullet-bar";
import { Sparkline } from "./sparkline";
import { ConfirmationModal } from "./confirmation-modal";
import { Button } from "@/components/ui/button";
import { useAlertDetail } from "@/hooks/use-alerts";
import {
  X,
  ExternalLink,
  Sparkles,
  Calendar,
  Clock,
  History,
  ShieldAlert,
  ArrowRight,
  CheckCircle2,
  AlertTriangle,
} from "lucide-react";
import { cn } from "@/lib/utils";

export interface AlertDetailPanelProps {
  alertId: string | null;
  isOpen: boolean;
  onClose: () => void;
  isAdmin: boolean;
  onStatusChange?: () => void;
}

export function AlertDetailPanel({
  alertId,
  isOpen,
  onClose,
  isAdmin,
  onStatusChange,
}: AlertDetailPanelProps) {
  const { alert, isLoading, error, acknowledgeAlert, resolveAlert } = useAlertDetail(alertId);
  const [modalAction, setModalAction] = React.useState<"acknowledge" | "resolve" | null>(null);
  const [isSubmitting, setIsSubmitting] = React.useState(false);

  const panelRef = React.useRef<HTMLDivElement>(null);
  const previouslyFocusedElement = React.useRef<HTMLElement | null>(null);

  // Focus trap and ESC key handling
  React.useEffect(() => {
    if (isOpen) {
      previouslyFocusedElement.current = document.activeElement as HTMLElement;

      const handleKeyDown = (e: KeyboardEvent) => {
        if (e.key === "Escape") {
          onClose();
        }
      };
      window.addEventListener("keydown", handleKeyDown);

      // Focus panel close button or container
      setTimeout(() => {
        panelRef.current?.focus();
      }, 50);

      return () => {
        window.removeEventListener("keydown", handleKeyDown);
      };
    } else if (previouslyFocusedElement.current) {
      previouslyFocusedElement.current.focus();
    }
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const handleConfirmAction = async (note: string) => {
    if (!modalAction) return;
    setIsSubmitting(true);
    try {
      if (modalAction === "acknowledge") {
        await acknowledgeAlert(note);
      } else {
        await resolveAlert(note);
      }
      setModalAction(null);
      if (onStatusChange) onStatusChange();
    } catch {
      // Handled by hook toast, close modal so user sees rolled back status
      setModalAction(null);
    } finally {
      setIsSubmitting(false);
    }
  };

  const isAttritionAlert =
    alert?.type === "attrition_concentration" || alert?.type === "attrition_spike";

  // Check if cohort might be suppressed (< 5)
  const isCohortSuppressed = alert?.scope?.group_size !== undefined && alert.scope.group_size < 5;

  return (
    <>
      {/* Backdrop */}
      <div
        role="presentation"
        onClick={onClose}
        className="backdrop-blur-xs animate-in fade-in fixed inset-0 z-40 bg-black/40 transition-opacity duration-200"
      />

      {/* Side Panel Drawer */}
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-label={`Alert Detail: ${alert?.title || "Loading..."}`}
        tabIndex={-1}
        className={cn(
          "fixed inset-y-0 right-0 z-50 flex w-full max-w-xl flex-col border-l border-border bg-surface shadow-2xl",
          "animate-in slide-in-from-right duration-200 ease-out motion-reduce:animate-none",
          "focus-visible:outline-none"
        )}
      >
        {/* Top Header */}
        <div className="flex shrink-0 items-center justify-between border-b border-border bg-surface px-6 py-4">
          <div className="flex items-center gap-2">
            <ShieldAlert className="h-5 w-5 text-primary" aria-hidden="true" />
            <span className="text-xs font-bold uppercase tracking-wider text-text-muted">
              Alert Diagnostic
            </span>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close alert detail panel"
            className="focus-visible:ring-focus-ring flex h-10 w-10 items-center justify-center rounded-lg text-text-muted hover:bg-canvas hover:text-text-main focus-visible:outline-none focus-visible:ring-2"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        {/* Scrollable Body */}
        <div className="flex-1 space-y-6 overflow-y-auto p-6">
          {isLoading && (
            <div className="animate-pulse space-y-4">
              <div className="h-6 w-32 rounded-md bg-slate-200 dark:bg-slate-700" />
              <div className="h-8 w-3/4 rounded-md bg-slate-200 dark:bg-slate-700" />
              <div className="h-20 w-full rounded-lg bg-slate-200 dark:bg-slate-700" />
              <div className="h-32 w-full rounded-lg bg-slate-200 dark:bg-slate-700" />
            </div>
          )}

          {error && !isLoading && (
            <div className="bg-danger/10 border-danger/30 space-y-2 rounded-xl border p-4 text-sm text-danger">
              <strong className="block font-semibold">Failed to load alert details</strong>
              <p>{error}</p>
            </div>
          )}

          {alert && !isLoading && (
            <>
              {/* Severity & Status Badges */}
              <div className="flex flex-wrap items-center gap-2.5">
                <SeverityBadge severity={alert.severity} />
                <StatusBadge status={alert.status} />
                {alert.scope.department && (
                  <span className="rounded-md border border-border bg-canvas px-2.5 py-1 text-xs font-semibold text-text-muted">
                    {alert.scope.department}
                  </span>
                )}
                {alert.scope.dimension && alert.scope.group_key && (
                  <span className="rounded-md border border-border bg-canvas px-2.5 py-1 text-xs font-semibold text-text-muted">
                    {alert.scope.dimension}: {alert.scope.group_key}
                  </span>
                )}
              </div>

              {/* Title & One-line message */}
              <div className="space-y-2">
                <h1 className="text-xl font-bold leading-snug tracking-tight text-text-main">
                  {alert.title}
                </h1>
                <p className="text-sm leading-relaxed text-text-muted">{alert.message}</p>
              </div>

              {/* Observed Value vs Threshold Bullet Bar */}
              {alert.value !== undefined && (
                <div className="space-y-2 rounded-xl border border-border bg-canvas p-4">
                  <h2 className="text-xs font-bold uppercase tracking-wider text-text-muted">
                    Metric Value vs Institutional Threshold
                  </h2>
                  <BulletBar
                    value={alert.value}
                    threshold={alert.threshold}
                    type={alert.type}
                    className="max-w-none pt-1"
                  />
                </div>
              )}

              {/* Rule Explanation */}
              {alert.rule_explanation && (
                <div className="bg-primary-soft/40 border-primary/20 space-y-1.5 rounded-xl border p-4 dark:bg-[#1A3654]/40">
                  <h2 className="text-xs font-bold uppercase tracking-wider text-primary dark:text-[#7FB8E6]">
                    Why this rule fired
                  </h2>
                  <p className="text-sm leading-relaxed text-text-main">{alert.rule_explanation}</p>
                </div>
              )}

              {/* Mini Trend Sparkline */}
              {alert.sparkline && alert.sparkline.length > 0 && (
                <div className="space-y-2 rounded-xl border border-border bg-surface p-4">
                  <div className="flex items-center justify-between">
                    <h2 className="text-xs font-bold uppercase tracking-wider text-text-muted">
                      Historical Reporting Trend
                    </h2>
                    <span className="text-[11px] font-medium text-text-muted">5-Month Window</span>
                  </div>
                  <Sparkline
                    points={alert.sparkline}
                    threshold={alert.threshold}
                    className="w-full pt-2"
                  />
                </div>
              )}

              {/* DRILL-THROUGH BUTTONS */}
              <div className="space-y-2.5 pt-2">
                <h2 className="text-xs font-bold uppercase tracking-wider text-text-muted">
                  Investigation & Deep Links
                </h2>
                <div className="flex flex-col gap-3 sm:flex-row">
                  {/* Metric Breakdown Deep Link (Never links to a suppressed group) */}
                  {alert.drill_down_href && !isCohortSuppressed && (
                    <Link
                      href={alert.drill_down_href}
                      className="focus-visible:ring-focus-ring inline-flex min-h-[44px] flex-1 items-center justify-center gap-2 rounded-lg border border-primary bg-surface px-4 py-2.5 text-sm font-semibold text-primary transition-colors hover:bg-primary-soft focus-visible:outline-none focus-visible:ring-2"
                    >
                      <ExternalLink className="h-4 w-4" aria-hidden="true" />
                      <span>View Breakdown</span>
                    </Link>
                  )}

                  {/* Attrition Risk Link */}
                  {isAttritionAlert && (
                    <Link
                      href={`/insights/attrition-risk?department=${encodeURIComponent(
                        alert.scope.department || ""
                      )}`}
                      className="shadow-xs focus-visible:ring-focus-ring inline-flex min-h-[44px] flex-1 items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary-hover focus-visible:outline-none focus-visible:ring-2"
                    >
                      <Sparkles className="h-4 w-4 text-accent" aria-hidden="true" />
                      <span>See Risk Insights</span>
                    </Link>
                  )}
                </div>

                {isCohortSuppressed && (
                  <p className="text-xs italic text-text-muted">
                    Drill-down link suppressed to protect privacy (cohort size &lt; 5).
                  </p>
                )}
              </div>

              {/* HISTORY TIMELINE (from alert_events) */}
              <div className="space-y-3 border-t border-border pt-3">
                <div className="flex items-center gap-2">
                  <History className="h-4 w-4 text-text-muted" aria-hidden="true" />
                  <h2 className="text-xs font-bold uppercase tracking-wider text-text-muted">
                    Lifecycle Timeline
                  </h2>
                </div>

                {!alert.events || alert.events.length === 0 ? (
                  <p className="text-xs italic text-text-muted">No historical events recorded.</p>
                ) : (
                  <div className="relative space-y-4 pl-6 before:absolute before:bottom-2 before:left-2 before:top-2 before:w-0.5 before:bg-border">
                    {alert.events.map((evt) => {
                      const dateStr = new Date(evt.created_at).toLocaleString(undefined, {
                        month: "short",
                        day: "numeric",
                        hour: "2-digit",
                        minute: "2-digit",
                      });

                      const isResolved = evt.action === "resolved";
                      const isAck = evt.action === "acknowledged";

                      return (
                        <div key={evt.id} className="relative space-y-1 text-xs">
                          {/* Dot marker */}
                          <div
                            className={cn(
                              "absolute -left-6 top-0.5 h-3.5 w-3.5 shrink-0 rounded-full border-2 border-surface",
                              isResolved ? "bg-emerald-500" : isAck ? "bg-amber-500" : "bg-primary"
                            )}
                          />
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-bold capitalize text-text-main">
                              {evt.action}
                            </span>
                            <span className="text-[11px] text-text-muted">{dateStr}</span>
                          </div>
                          {evt.actor_email && (
                            <div className="text-[11px] text-text-muted">
                              Actor: <span className="font-mono">{evt.actor_email}</span>
                            </div>
                          )}
                          {evt.note && (
                            <p className="rounded-md bg-canvas p-2 text-[11px] leading-relaxed text-text-muted">
                              {evt.note}
                            </p>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </>
          )}
        </div>

        {/* Bottom Administrative Actions Footer (Admin Only) */}
        {isAdmin && alert && (
          <div className="flex shrink-0 items-center justify-between gap-3 border-t border-border bg-canvas px-6 py-4">
            <span className="text-xs text-text-muted">
              Role: <strong className="text-text-main">Administrator</strong>
            </span>

            <div className="flex items-center gap-2">
              {alert.status === "open" && (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setModalAction("acknowledge")}
                  leftIcon={<AlertTriangle className="h-3.5 w-3.5 text-amber-500" />}
                  className="min-h-[44px]"
                >
                  Acknowledge
                </Button>
              )}

              {alert.status !== "resolved" && (
                <Button
                  type="button"
                  variant="primary"
                  size="sm"
                  onClick={() => setModalAction("resolve")}
                  leftIcon={<CheckCircle2 className="h-3.5 w-3.5" />}
                  className="min-h-[44px]"
                >
                  Resolve Alert
                </Button>
              )}

              {alert.status === "resolved" && (
                <span className="inline-flex items-center gap-1.5 py-2 text-xs font-semibold text-emerald-600 dark:text-emerald-400">
                  <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                  Alert Resolved
                </span>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Confirmation Dialog */}
      {modalAction && alert && (
        <ConfirmationModal
          isOpen={true}
          actionType={modalAction}
          alertTitle={alert.title}
          onConfirm={handleConfirmAction}
          onClose={() => setModalAction(null)}
          isLoading={isSubmitting}
        />
      )}
    </>
  );
}
