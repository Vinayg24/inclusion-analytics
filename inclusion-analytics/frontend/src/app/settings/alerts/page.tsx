"use client";

import * as React from "react";
import Link from "next/link";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { useAuth } from "@/components/auth/auth-provider";
import { useAlertThresholds } from "@/hooks/use-alerts";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorBoundary } from "@/components/feedback/error-boundary";
import { AlertSeverity, AlertThresholdItem, AlertType } from "@/types/alerts";
import {
  Sliders,
  ShieldAlert,
  ArrowLeft,
  RotateCcw,
  Save,
  CheckCircle2,
  Info,
  AlertTriangle,
  Lock,
} from "lucide-react";
import { cn } from "@/lib/utils";

// Sensible defaults matching backend alert_service.py
const DEFAULT_THRESHOLDS: Record<
  AlertType,
  { threshold: number; severity: AlertSeverity; enabled: boolean }
> = {
  promotion_gap: { threshold: 10.0, severity: "action", enabled: true },
  pay_gap: { threshold: 5.0, severity: "action", enabled: true },
  representation_low: { threshold: 0.2, severity: "watch", enabled: true },
  attrition_concentration: { threshold: 0.3, severity: "watch", enabled: true },
  attrition_spike: { threshold: 5.0, severity: "action", enabled: true },
  fairness_drift: { threshold: 0.8, severity: "watch", enabled: true },
  data_quality: { threshold: 0.05, severity: "watch", enabled: true },
};

const RULE_DESCRIPTIONS: Record<AlertType, string> = {
  promotion_gap:
    "Flags when the promotion rate difference between a focal cohort and reference group in a department breaches the percentage points threshold.",
  pay_gap:
    "Flags when median compensation disparity between demographic cohorts within a department or job level breaches the threshold percentage.",
  representation_low:
    "Flags when under-represented group share in a department falls below the institutional representation target ratio.",
  attrition_concentration:
    "Flags when the proportion of employees evaluated as High turnover risk in a department exceeds the concentration ratio.",
  attrition_spike:
    "Flags when a department's quarterly attrition rate increases by more than the threshold compared to the previous snapshot.",
  fairness_drift:
    "Flags when algorithmic fairness parity ratios (e.g. four-fifths rule) in platform ML models fall below the guardrail ratio.",
  data_quality:
    "Flags when critical dataset columns are omitted or null rates exceed the acceptable missingness limit.",
};

const RULE_TITLES: Record<AlertType, string> = {
  promotion_gap: "Promotion Velocity Disparity",
  pay_gap: "Compensation Equity Disparity",
  representation_low: "Demographic Representation Floor",
  attrition_concentration: "Turnover Risk Concentration",
  attrition_spike: "Quarterly Attrition Spike",
  fairness_drift: "Algorithmic Fairness Guardrail",
  data_quality: "Data Ingestion Quality & Completeness",
};

function AlertSettingsContent() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";

  const {
    thresholds: initialThresholds,
    isLoading,
    error,
    updateThresholds,
    previewDryRun,
  } = useAlertThresholds();

  // Local editable state
  const [formState, setFormState] = React.useState<
    Record<string, { threshold: number; severity: AlertSeverity; enabled: boolean }>
  >({});
  const [previewCounts, setPreviewCounts] = React.useState<Record<string, number>>({});
  const [validationErrors, setValidationErrors] = React.useState<Record<string, string>>({});
  const [hasUnsavedChanges, setHasUnsavedChanges] = React.useState(false);
  const [isSaving, setIsSaving] = React.useState(false);

  // Initialize form state once loaded
  React.useEffect(() => {
    if (initialThresholds && initialThresholds.length > 0) {
      const state: Record<
        string,
        { threshold: number; severity: AlertSeverity; enabled: boolean }
      > = {};
      initialThresholds.forEach((t) => {
        state[t.alert_type] = {
          threshold: t.threshold,
          severity: t.severity,
          enabled: t.enabled,
        };
      });
      setFormState(state);
      setHasUnsavedChanges(false);

      // Trigger initial previews
      initialThresholds.forEach((t) => {
        previewDryRun(t.alert_type, t.threshold, t.enabled)
          .then((res) => {
            setPreviewCounts((prev) => ({
              ...prev,
              [t.alert_type]: res.counts_by_type[t.alert_type] || 0,
            }));
          })
          .catch(() => {});
      });
    }
  }, [initialThresholds, previewDryRun]);

  // Handle single field change with validation & live preview
  const handleFieldChange = (
    alertType: AlertType,
    field: "threshold" | "severity" | "enabled",
    value: any
  ) => {
    const nextState = {
      ...formState,
      [alertType]: {
        ...formState[alertType],
        [field]: value,
      },
    };
    setFormState(nextState);
    setHasUnsavedChanges(true);

    // Range validation matching backend
    const num = field === "threshold" ? parseFloat(value) : nextState[alertType].threshold;
    let err = "";
    if (
      ["representation_low", "attrition_concentration", "fairness_drift", "data_quality"].includes(
        alertType
      )
    ) {
      if (isNaN(num) || num < 0.0 || num > 1.0) {
        err = "Must be a ratio between 0.00 and 1.00";
      }
    } else {
      if (isNaN(num) || num < 0.0 || num > 100.0) {
        err = "Must be a percentage between 0.0 and 100.0";
      }
    }

    setValidationErrors((prev) => ({
      ...prev,
      [alertType]: err,
    }));

    // Trigger live dry-run preview if valid
    if (!err) {
      previewDryRun(alertType, nextState[alertType].threshold, nextState[alertType].enabled)
        .then((res) => {
          setPreviewCounts((prev) => ({
            ...prev,
            [alertType]: res.counts_by_type[alertType] || 0,
          }));
        })
        .catch(() => {});
    }
  };

  const handleResetToDefault = (alertType: AlertType) => {
    const def = DEFAULT_THRESHOLDS[alertType];
    if (!def) return;
    setFormState((prev) => ({
      ...prev,
      [alertType]: {
        threshold: def.threshold,
        severity: def.severity,
        enabled: def.enabled,
      },
    }));
    setHasUnsavedChanges(true);
    setValidationErrors((prev) => ({ ...prev, [alertType]: "" }));
    previewDryRun(alertType, def.threshold, def.enabled)
      .then((res) => {
        setPreviewCounts((prev) => ({
          ...prev,
          [alertType]: res.counts_by_type[alertType] || 0,
        }));
      })
      .catch(() => {});
  };

  const handleSaveAll = async () => {
    // Check validation
    const hasErrors = Object.values(validationErrors).some((e) => Boolean(e));
    if (hasErrors) return;

    setIsSaving(true);
    try {
      const updates = Object.entries(formState).map(([alert_type, val]) => ({
        alert_type,
        threshold: val.threshold,
        severity: val.severity,
        enabled: val.enabled,
      }));
      await updateThresholds(updates);
      setHasUnsavedChanges(false);
    } catch {
      // Handled by hook toast
    } finally {
      setIsSaving(false);
    }
  };

  // ── VIEWER RESTRICTION: 403 FORBIDDEN ──
  if (!isAdmin) {
    return (
      <div className="mx-auto max-w-md py-16">
        <Card className="border border-border bg-surface p-8 text-center shadow-sm">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-amber-100 text-amber-600 dark:bg-amber-900/30">
            <Lock className="h-7 w-7" aria-hidden="true" />
          </div>
          <CardTitle className="text-xl font-bold text-text-main">
            Administrator Access Required
          </CardTitle>
          <CardDescription className="mt-2 text-sm leading-relaxed text-text-muted">
            Threshold sensitivity configuration is restricted to institutional administrators.
            Please contact your campus lead to request changes.
          </CardDescription>
          <div className="mt-6 flex justify-center">
            <Link href="/alerts">
              <Button variant="primary" leftIcon={<ArrowLeft className="h-4 w-4" />}>
                Back to Alerts
              </Button>
            </Link>
          </div>
        </Card>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 pb-20">
      {/* Top Utility Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <Link
          href="/alerts"
          className="focus-visible:ring-focus-ring inline-flex min-h-[44px] items-center gap-1.5 rounded-md px-1 py-2 font-semibold text-text-muted transition-colors hover:text-text-main focus-visible:outline-none focus-visible:ring-2"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>Back to Alerts</span>
        </Link>

        {hasUnsavedChanges && (
          <div className="animate-in fade-in flex items-center gap-3">
            <span className="text-xs font-semibold text-amber-600 dark:text-amber-400">
              Unsaved changes pending
            </span>
            <Button
              type="button"
              variant="primary"
              size="sm"
              onClick={handleSaveAll}
              isLoading={isSaving}
              leftIcon={<Save className="h-4 w-4" />}
              className="min-h-[44px]"
            >
              Save Configuration
            </Button>
          </div>
        )}
      </div>

      {/* Header Banner */}
      <div className="shadow-xs space-y-2 rounded-2xl border border-border bg-surface p-6">
        <div className="flex items-center gap-2">
          <Sliders className="h-5 w-5 text-primary" aria-hidden="true" />
          <span className="text-xs font-bold uppercase tracking-wider text-text-muted">
            Governance & Sensitivity Controls
          </span>
        </div>
        <h1 className="text-2xl font-bold tracking-tight text-text-main">
          Alert Threshold Configuration
        </h1>
        <p className="text-sm leading-relaxed text-text-muted">
          Configure rule activation limits, numerical severity thresholds, and dry-run sensitivity
          preview. All changes are immutable and recorded in the audit log.
        </p>

        {/* Audit notice */}
        <div className="border-border/60 flex items-center gap-2 border-t pt-2 text-xs text-text-muted">
          <Info className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
          <span>Changes are recorded in the audit log with your administrative signature.</span>
        </div>
      </div>

      {/* Loading Skeletons */}
      {isLoading && (
        <div className="animate-pulse space-y-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-48 space-y-4 rounded-xl border border-border bg-surface p-6">
              <Skeleton className="h-6 w-48" />
              <Skeleton className="h-4 w-full" />
              <div className="grid grid-cols-3 gap-4 pt-4">
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Threshold Cards */}
      {!isLoading && initialThresholds && (
        <div className="space-y-5">
          {initialThresholds.map((item) => {
            const formItem = formState[item.alert_type] || {
              threshold: item.threshold,
              severity: item.severity,
              enabled: item.enabled,
            };
            const errorMsg = validationErrors[item.alert_type];
            const liveCount = previewCounts[item.alert_type];
            const isRatio = [
              "representation_low",
              "attrition_concentration",
              "fairness_drift",
              "data_quality",
            ].includes(item.alert_type);

            return (
              <Card
                key={item.alert_type}
                className={cn(
                  "space-y-5 border bg-surface p-6 transition-all duration-150",
                  formItem.enabled
                    ? "shadow-xs border-border"
                    : "border-border/60 bg-canvas opacity-75"
                )}
              >
                {/* Header: Title, Toggle & Reset */}
                <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
                  <div className="space-y-1">
                    <div className="flex items-center gap-3">
                      <h2 className="text-lg font-bold tracking-tight text-text-main">
                        {RULE_TITLES[item.alert_type] || item.alert_type}
                      </h2>
                      <span className="rounded-md border border-border bg-canvas px-2 py-0.5 font-mono text-[11px] text-text-muted">
                        {item.alert_type}
                      </span>
                    </div>
                    <p className="text-xs leading-relaxed text-text-muted">
                      {RULE_DESCRIPTIONS[item.alert_type]}
                    </p>
                  </div>

                  <div className="flex shrink-0 items-center gap-3">
                    <button
                      type="button"
                      onClick={() => handleResetToDefault(item.alert_type)}
                      aria-label={`Reset ${item.alert_type} to default threshold`}
                      title="Reset to default"
                      className="focus-visible:ring-focus-ring inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border border-border px-3 py-1.5 text-xs font-semibold text-text-muted transition-colors hover:bg-canvas hover:text-text-main focus-visible:outline-none focus-visible:ring-2"
                    >
                      <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Default</span>
                    </button>

                    {/* Enabled toggle button */}
                    <button
                      type="button"
                      role="switch"
                      aria-checked={formItem.enabled}
                      aria-label={`Enable or disable ${item.alert_type} rule`}
                      onClick={() =>
                        handleFieldChange(item.alert_type, "enabled", !formItem.enabled)
                      }
                      className={cn(
                        "focus-visible:ring-focus-ring relative inline-flex h-7 w-12 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus-visible:outline-none focus-visible:ring-2",
                        formItem.enabled ? "bg-primary" : "bg-slate-300 dark:bg-slate-700"
                      )}
                    >
                      <span
                        className={cn(
                          "pointer-events-none inline-block h-6 w-6 transform rounded-full bg-white shadow-md ring-0 transition duration-200 ease-in-out",
                          formItem.enabled ? "translate-x-5" : "translate-x-0"
                        )}
                      />
                    </button>
                  </div>
                </div>

                {/* Form Controls: Threshold Input, Unit, Severity Selector */}
                <div className="grid grid-cols-1 gap-4 pt-1 sm:grid-cols-2 md:grid-cols-3">
                  {/* Threshold Input */}
                  <div className="space-y-1.5">
                    <label
                      htmlFor={`threshold-input-${item.alert_type}`}
                      className="block text-xs font-semibold text-text-main"
                    >
                      {RULE_TITLES[item.alert_type] || item.alert_type} (
                      {isRatio ? "Ratio 0.0–1.0" : "Percentage %"})
                    </label>
                    <input
                      id={`threshold-input-${item.alert_type}`}
                      type="number"
                      step={isRatio ? "0.01" : "0.5"}
                      min={isRatio ? "0" : "0"}
                      max={isRatio ? "1" : "100"}
                      value={formItem.threshold}
                      disabled={!formItem.enabled}
                      onChange={(e) =>
                        handleFieldChange(item.alert_type, "threshold", e.target.value)
                      }
                      className={cn(
                        "min-h-[44px] w-full rounded-lg border bg-canvas px-3 py-2 text-sm text-text-main focus-visible:outline-none focus-visible:ring-2",
                        errorMsg
                          ? "border-danger focus-visible:ring-danger"
                          : "focus-visible:ring-focus-ring border-border"
                      )}
                    />
                    {errorMsg && (
                      <span className="block text-[11px] font-semibold text-danger">
                        {errorMsg}
                      </span>
                    )}
                  </div>

                  {/* Severity Selector */}
                  <div className="space-y-1.5">
                    <label
                      htmlFor={`severity-select-${item.alert_type}`}
                      className="block text-xs font-semibold text-text-main"
                    >
                      Assigned Severity
                    </label>
                    <select
                      id={`severity-select-${item.alert_type}`}
                      value={formItem.severity}
                      disabled={!formItem.enabled}
                      onChange={(e) =>
                        handleFieldChange(item.alert_type, "severity", e.target.value)
                      }
                      className="focus-visible:ring-focus-ring min-h-[44px] w-full rounded-lg border border-border bg-canvas px-3 py-2 text-sm text-text-main focus-visible:outline-none focus-visible:ring-2"
                    >
                      <option value="action">Action Needed (Critical)</option>
                      <option value="watch">Watch (High Priority)</option>
                      <option value="info">Info (Advisory)</option>
                    </select>
                  </div>

                  {/* LIVE PREVIEW DRY-RUN STRIP */}
                  <div className="flex flex-col justify-end space-y-1.5">
                    <div className="flex min-h-[44px] items-center justify-between rounded-lg border border-border bg-canvas p-3 text-xs leading-relaxed">
                      <span className="text-text-muted">Live Preview:</span>
                      <strong
                        aria-live="polite"
                        className={cn(
                          "font-bold",
                          !formItem.enabled
                            ? "text-text-muted"
                            : (liveCount || 0) > 0
                              ? "text-primary dark:text-[#7FB8E6]"
                              : "text-emerald-600 dark:text-emerald-400"
                        )}
                      >
                        {!formItem.enabled
                          ? "Rule disabled"
                          : `Would currently trigger ${liveCount ?? "—"} alert${
                              liveCount === 1 ? "" : "s"
                            }`}
                      </strong>
                    </div>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {/* Floating Save Bar when Changes Exist */}
      {hasUnsavedChanges && (
        <div className="animate-in slide-in-from-bottom fixed bottom-6 left-1/2 z-30 flex -translate-x-1/2 items-center gap-4 rounded-full border border-white/20 bg-text-main px-6 py-3.5 text-canvas shadow-2xl duration-200">
          <span className="text-xs font-semibold">You have unsaved threshold modifications</span>
          <Button
            type="button"
            variant="highlight"
            size="sm"
            onClick={handleSaveAll}
            isLoading={isSaving}
            className="min-h-[40px] font-bold"
          >
            Save All Changes
          </Button>
        </div>
      )}
    </div>
  );
}

export default function AlertSettingsPage() {
  return (
    <ProtectedRoute>
      <AppShell
        title="Alert Threshold Settings"
        breadcrumbs={[
          { label: "Home", href: "/dashboard" },
          { label: "Alerts", href: "/alerts" },
          { label: "Settings" },
        ]}
      >
        <ErrorBoundary>
          <AlertSettingsContent />
        </ErrorBoundary>
      </AppShell>
    </ProtectedRoute>
  );
}
