"use client";

import * as React from "react";
import Link from "next/link";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Clock,
  Download,
  Eye,
  FileArchive,
  History,
  Lock,
  RotateCcw,
  Save,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  UserX,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Checkbox } from "@/components/ui/checkbox";
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Alert } from "@/components/ui/alert";
import { Modal } from "@/components/ui/modal";
import { Skeleton } from "@/components/ui/skeleton";
import { addToast } from "@/components/feedback/toast";
import { PRIVACY_PLACEHOLDERS } from "@/lib/privacy-constants";

interface PrivacySettings {
  suppression_threshold: number;
  explainability_disabled: boolean;
  retention_months: number;
  keep_aggregates_after_purge: boolean;
  is_demo_data: boolean;
  deletion_pending: boolean;
  cooling_off_until: string | null;
}

interface ConsentHistoryItem {
  id: string;
  user_email: string | null;
  version: string;
  text_hash: string;
  accepted_at: string;
  ip_address: string | null;
}

export default function PrivacySettingsPage() {
  const [isLoading, setIsLoading] = React.useState(true);
  const [isSaving, setIsSaving] = React.useState(false);
  const [fetchError, setFetchError] = React.useState<string | null>(null);

  // Tenant & Privacy State
  const [tenantName, setTenantName] = React.useState("Demo University");
  const [explainabilityDisabled, setExplainabilityDisabled] = React.useState(false);
  const [retentionMonths, setRetentionMonths] = React.useState(12);
  const [keepAggregates, setKeepAggregates] = React.useState(false);
  const [isDemoData, setIsDemoData] = React.useState(true);
  const [deletionPending, setDeletionPending] = React.useState(false);
  const [coolingOffUntil, setCoolingOffUntil] = React.useState<string | null>(null);

  // Consent history
  const [consentHistory, setConsentHistory] = React.useState<ConsentHistoryItem[]>([]);

  // Erase Employee Modal State
  const [isEraseModalOpen, setIsEraseModalOpen] = React.useState(false);
  const [employeeRefInput, setEmployeeRefInput] = React.useState("");
  const [isErasingEmployee, setIsErasingEmployee] = React.useState(false);

  // Institution Deletion Modal State
  const [isDeleteInstModalOpen, setIsDeleteInstModalOpen] = React.useState(false);
  const [typedConfirmName, setTypedConfirmName] = React.useState("");
  const [isSchedulingDeletion, setIsSchedulingDeletion] = React.useState(false);
  const [isCancellingDeletion, setIsCancellingDeletion] = React.useState(false);

  // Export State
  const [isExporting, setIsExporting] = React.useState(false);

  // Fetch Settings & Consent History
  const loadSettings = React.useCallback(async () => {
    setIsLoading(true);
    setFetchError(null);
    try {
      // 1. Tenant info
      const tenantRes = await fetch("/api/tenants/me");
      if (tenantRes.ok) {
        const tenantData = await tenantRes.json();
        setTenantName(tenantData.name || "Demo University");
      }

      // 2. Privacy settings
      const settingsRes = await fetch("/api/privacy/settings");
      if (settingsRes.ok) {
        const data: PrivacySettings = await settingsRes.json();
        setExplainabilityDisabled(data.explainability_disabled ?? false);
        setRetentionMonths(data.retention_months ?? 12);
        setKeepAggregates(data.keep_aggregates_after_purge ?? false);
        setIsDemoData(data.is_demo_data ?? true);
        setDeletionPending(data.deletion_pending ?? false);
        setCoolingOffUntil(data.cooling_off_until ?? null);
      }

      // 3. Consent history
      const historyRes = await fetch("/api/privacy/consents/history");
      if (historyRes.ok) {
        const hData = await historyRes.json();
        setConsentHistory(hData.items || []);
      }
    } catch {
      setFetchError("Failed to load institutional privacy configuration.");
    } finally {
      setIsLoading(false);
    }
  }, []);

  React.useEffect(() => {
    loadSettings();
  }, [loadSettings]);

  // Handle Save Settings
  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSaving(true);
    try {
      const res = await fetch("/api/privacy/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          explainability_disabled: explainabilityDisabled,
          retention_months: Number(retentionMonths),
          keep_aggregates_after_purge: keepAggregates,
        }),
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err?.error?.message || err?.detail || "Failed to update settings.");
      }

      addToast({
        type: "success",
        title: "Settings Saved",
        message: "Institutional privacy and retention policies updated successfully.",
      });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Save failed.";
      addToast({ type: "danger", title: "Update Failed", message: msg });
    } finally {
      setIsSaving(false);
    }
  };

  // Handle Data Bundle Export
  const handleExportBundle = async () => {
    setIsExporting(true);
    try {
      const res = await fetch("/api/privacy/export", { method: "POST" });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err?.detail || err?.error?.message || "Export failed.");
      }

      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `institution_data_bundle_${Date.now()}.zip`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      addToast({
        type: "success",
        title: "Data Bundle Exported",
        message: "ZIP archive created with sanitized metadata and aggregates (no individual records).",
      });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Export failed.";
      addToast({ type: "danger", title: "Export Error", message: msg });
    } finally {
      setIsExporting(false);
    }
  };

  // Handle Erase Employee
  const handleEraseEmployee = async (e: React.FormEvent) => {
    e.preventDefault();
    const ref = employeeRefInput.trim();
    if (!ref) return;

    setIsErasingEmployee(true);
    try {
      const res = await fetch(`/api/privacy/employees/${encodeURIComponent(ref)}`, {
        method: "DELETE",
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err?.detail || err?.message || "Failed to erase employee record.");
      }

      addToast({
        type: "success",
        title: "Employee Record Erased",
        message: `Employee ${ref}, predictions, and SHAP factors have been permanently deleted.`,
      });

      setIsEraseModalOpen(false);
      setEmployeeRefInput("");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Erasure failed.";
      addToast({ type: "danger", title: "Erasure Error", message: msg });
    } finally {
      setIsErasingEmployee(false);
    }
  };

  // Handle Request Institution Deletion
  const handleScheduleInstitutionDeletion = async (e: React.FormEvent) => {
    e.preventDefault();
    if (typedConfirmName !== tenantName) return;

    setIsSchedulingDeletion(true);
    try {
      const res = await fetch("/api/privacy/institution", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ confirm_institution_name: typedConfirmName }),
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err?.detail || err?.message || "Failed to schedule institution deletion.");
      }

      const data = await res.json();
      setDeletionPending(true);
      setCoolingOffUntil(data.cooling_off_until);

      addToast({
        type: "warning",
        title: "Deletion Scheduled (Cooling-off Active)",
        message: "Institution entered 7-day cooling-off window. Data is hidden from view.",
      });

      setIsDeleteInstModalOpen(false);
      setTypedConfirmName("");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Request failed.";
      addToast({ type: "danger", title: "Deletion Error", message: msg });
    } finally {
      setIsSchedulingDeletion(false);
    }
  };

  // Handle Cancel Institution Deletion
  const handleCancelDeletion = async () => {
    setIsCancellingDeletion(true);
    try {
      const res = await fetch("/api/privacy/institution/cancel", { method: "POST" });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err?.detail || err?.message || "Failed to cancel deletion.");
      }

      setDeletionPending(false);
      setCoolingOffUntil(null);

      addToast({
        type: "success",
        title: "Deletion Cancelled",
        message: "Pending institutional deletion was cancelled. Full platform access restored.",
      });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Cancellation failed.";
      addToast({ type: "danger", title: "Cancel Error", message: msg });
    } finally {
      setIsCancellingDeletion(false);
    }
  };

  return (
    <ProtectedRoute requiredRole="admin">
      <AppShell>
        <div className="mx-auto max-w-5xl space-y-8 p-4 sm:p-6 lg:p-8">
          {/* Header */}
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-border pb-6">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <Link
                  href="/settings"
                  className="text-xs font-semibold text-primary hover:underline inline-flex items-center gap-1"
                >
                  <ArrowLeft className="h-3 w-3" /> Back to Settings
                </Link>
              </div>
              <h1 className="text-2xl font-bold tracking-tight text-foreground sm:text-3xl flex items-center gap-2.5">
                <ShieldCheck className="h-7 w-7 text-primary" aria-hidden="true" />
                Privacy & Data Controls
              </h1>
              <p className="text-sm text-foreground-muted">
                Admin controls for suppression floors, ML explainability visibility, retention lifecycles, and institutional erasure.
              </p>
            </div>

            {/* Data Provenance Badge */}
            <div className="flex items-center gap-2">
              <Badge variant={isDemoData ? "warning" : "primary"} showDefaultIcon={false}>
                <span className="font-semibold">
                  Data Provenance: {isDemoData ? "Demo Data (1,500 Synthetic Rows)" : "Your Institutional Data"}
                </span>
              </Badge>
            </div>
          </div>

          {/* Pending Deletion Cooling-Off Banner */}
          {deletionPending && (
            <Alert
              variant="danger"
              title="Institution Pending Deletion (Cooling-off Period Active)"
            >
              <div className="space-y-2 text-xs">
                <p>
                  This institution is scheduled for permanent purging on{" "}
                  <strong>{coolingOffUntil ? new Date(coolingOffUntil).toLocaleDateString() : "in 7 days"}</strong>.
                  All workforce data is currently hidden from standard views.
                </p>
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={handleCancelDeletion}
                  loading={isCancellingDeletion}
                  icon={<RotateCcw className="h-3.5 w-3.5" />}
                >
                  Cancel Deletion & Restore Access
                </Button>
              </div>
            </Alert>
          )}

          {fetchError && (
            <Alert variant="danger" title="Configuration Error">
              {fetchError}
            </Alert>
          )}

          {isLoading ? (
            <div className="space-y-6">
              <Skeleton className="h-44 w-full rounded-xl" />
              <Skeleton className="h-44 w-full rounded-xl" />
              <Skeleton className="h-44 w-full rounded-xl" />
            </div>
          ) : (
            <form onSubmit={handleSaveSettings} className="space-y-8">
              {/* Section 1: Privacy Guardrails & Suppression */}
              <Card className="border-border bg-surface shadow-sm">
                <CardHeader>
                  <CardTitle className="text-lg font-bold text-foreground flex items-center gap-2">
                    <Lock className="h-5 w-5 text-primary" aria-hidden="true" />
                    1. Privacy Floor & Suppression Invariant
                  </CardTitle>
                  <CardDescription className="text-xs text-foreground-muted">
                    Protects individual identities by withholding statistics for cohorts smaller than the minimum threshold.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="rounded-lg border border-border bg-canvas-subtle p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div>
                      <p className="font-semibold text-sm text-foreground">
                        Minimum Cohort Suppression Threshold
                      </p>
                      <p className="text-xs text-foreground-muted max-w-lg mt-0.5">
                        Cohorts with fewer than 5 individuals are suppressed across all dashboards, drill-downs, and exports.
                        This threshold is system-immutable and can NEVER be configured below 5.
                      </p>
                    </div>
                    <Badge variant="success" className="font-mono text-sm px-3 py-1">
                      k = 5 (Immutable)
                    </Badge>
                  </div>

                  {/* Toggle Explainability */}
                  <div className="pt-2">
                    <Checkbox
                      id="toggle-explainability"
                      checked={explainabilityDisabled}
                      onChange={(e) => setExplainabilityDisabled(e.target.checked)}
                      label={
                        <span className="font-medium text-foreground">
                          Disable Individual Machine Learning Explanations (Tenant-wide)
                        </span>
                      }
                      description="When checked, individual-level SHAP explanation waterfalls and factor contributions are disabled organization-wide. Only aggregate departmental risk patterns remain viewable."
                    />
                  </div>
                </CardContent>
              </Card>

              {/* Section 2: Retention Lifecycle */}
              <Card className="border-border bg-surface shadow-sm">
                <CardHeader>
                  <CardTitle className="text-lg font-bold text-foreground flex items-center gap-2">
                    <Clock className="h-5 w-5 text-primary" aria-hidden="true" />
                    2. Data Retention & Automatic Purge
                  </CardTitle>
                  <CardDescription className="text-xs text-foreground-muted">
                    Configure institutional data lifecycle limits. Raw employee records older than retention will be purged.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div>
                    <label htmlFor="retention-input" className="block text-xs font-semibold uppercase tracking-wider text-foreground-muted mb-1.5">
                      Retention Window (Months: 1 to 60)
                    </label>
                    <div className="flex items-center gap-4 max-w-xs">
                      <Input
                        id="retention-input"
                        type="number"
                        min={1}
                        max={60}
                        value={retentionMonths}
                        onChange={(e) => setRetentionMonths(Math.max(1, Math.min(60, Number(e.target.value))))}
                        className="font-mono"
                      />
                      <span className="text-xs text-foreground-muted font-medium">Months</span>
                    </div>
                    <p className="text-xs text-foreground-muted mt-1.5">
                      Default is 12 months. Datasets and raw rows past this duration will be queued for automated purge.
                    </p>
                  </div>

                  <div className="border-t border-border pt-4">
                    <Checkbox
                      id="toggle-keep-aggregates"
                      checked={keepAggregates}
                      onChange={(e) => setKeepAggregates(e.target.checked)}
                      label={
                        <span className="font-medium text-foreground">
                          Keep Aggregate Metrics After Raw Row Purge
                        </span>
                      }
                      description="When enabled, high-level historical trend metrics (such as yearly gender parity percentages) are preserved after underlying employee demographic rows are purged."
                    />
                  </div>
                </CardContent>
                <CardFooter className="border-t border-border p-4 flex justify-end">
                  <Button
                    type="submit"
                    variant="primary"
                    loading={isSaving}
                    icon={<Save className="h-4 w-4" />}
                  >
                    Save Privacy Policies
                  </Button>
                </CardFooter>
              </Card>

              {/* Section 3: Data Controls & Self-Service Management */}
              <Card className="border-border bg-surface shadow-sm">
                <CardHeader>
                  <CardTitle className="text-lg font-bold text-foreground flex items-center gap-2">
                    <Shield className="h-5 w-5 text-primary" aria-hidden="true" />
                    3. Institutional Data Controls
                  </CardTitle>
                  <CardDescription className="text-xs text-foreground-muted">
                    Self-service institutional export, individual erasure, and account deletion controls (all actions are audit-logged).
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  {/* Control 1: Export Data Bundle */}
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 rounded-lg border border-border p-4">
                    <div>
                      <p className="font-semibold text-sm text-foreground flex items-center gap-2">
                        <FileArchive className="h-4 w-4 text-primary" />
                        Export Institution Data Bundle (ZIP)
                      </p>
                      <p className="text-xs text-foreground-muted mt-0.5 max-w-md">
                        Creates an archive containing dataset metadata, aggregate metrics, and active alerts.
                        Suppression rules and formula neutralization are applied. Strictly excludes individual predictions.
                      </p>
                    </div>
                    <Button
                      type="button"
                      variant="secondary"
                      size="sm"
                      onClick={handleExportBundle}
                      loading={isExporting}
                      icon={<Download className="h-4 w-4" />}
                    >
                      Export Bundle
                    </Button>
                  </div>

                  {/* Control 2: Erase Single Employee */}
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 rounded-lg border border-border p-4">
                    <div>
                      <p className="font-semibold text-sm text-foreground flex items-center gap-2">
                        <UserX className="h-4 w-4 text-foreground-muted" />
                        Erase Individual Employee Record
                      </p>
                      <p className="text-xs text-foreground-muted mt-0.5 max-w-md">
                        Permanently deletes an individual employee record, their predictions, and SHAP values.
                        The resulting audit entry contains no personal demographic data.
                      </p>
                    </div>
                    <Button
                      type="button"
                      variant="secondary"
                      size="sm"
                      onClick={() => setIsEraseModalOpen(true)}
                      icon={<Trash2 className="h-4 w-4" />}
                    >
                      Erase Record
                    </Button>
                  </div>

                  {/* Control 3: Delete Institution Account (Danger Token) */}
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 rounded-lg border border-danger/30 bg-danger-soft/20 p-4">
                    <div>
                      <p className="font-semibold text-sm text-danger flex items-center gap-2">
                        <AlertTriangle className="h-4 w-4 text-danger" />
                        Delete Entire Institution
                      </p>
                      <p className="text-xs text-foreground-muted mt-0.5 max-w-md">
                        Requires typed confirmation. Enters a mandatory 7-day cooling-off period during which all data is hidden from view and deletion can be aborted.
                      </p>
                    </div>
                    <Button
                      type="button"
                      variant="danger"
                      size="sm"
                      disabled={deletionPending}
                      onClick={() => setIsDeleteInstModalOpen(true)}
                      icon={<Trash2 className="h-4 w-4" />}
                    >
                      {deletionPending ? "Deletion in Progress" : "Delete Institution"}
                    </Button>
                  </div>
                </CardContent>
              </Card>

              {/* Section 4: Consent Notice Audit History */}
              <Card className="border-border bg-surface shadow-sm">
                <CardHeader>
                  <CardTitle className="text-lg font-bold text-foreground flex items-center gap-2">
                    <History className="h-5 w-5 text-primary" aria-hidden="true" />
                    4. Institutional Consent Notice History
                  </CardTitle>
                  <CardDescription className="text-xs text-foreground-muted">
                    Immutable history of accepted pre-upload data authority and pseudonymisation notices.
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  {consentHistory.length === 0 ? (
                    <p className="text-xs text-foreground-muted">No historical consent records logged yet.</p>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-border text-foreground-muted">
                            <th className="pb-2 font-semibold">Version</th>
                            <th className="pb-2 font-semibold">User</th>
                            <th className="pb-2 font-semibold">Accepted At</th>
                            <th className="pb-2 font-semibold">Notice Hash</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-border">
                          {consentHistory.map((item) => (
                            <tr key={item.id} className="py-2">
                              <td className="py-2 font-mono font-medium text-foreground">{item.version}</td>
                              <td className="py-2 text-foreground-muted">{item.user_email || "admin@institution.edu"}</td>
                              <td className="py-2 text-foreground-muted">{new Date(item.accepted_at).toLocaleString()}</td>
                              <td className="py-2 font-mono text-[11px] text-foreground-muted truncate max-w-[150px]">
                                {item.text_hash.slice(0, 16)}...
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </CardContent>
              </Card>
            </form>
          )}

          {/* Erase Employee Confirmation Modal */}
          <Modal
            isOpen={isEraseModalOpen}
            onClose={() => {
              setIsEraseModalOpen(false);
              setEmployeeRefInput("");
            }}
            title="Erase Employee Record"
            description="Permanently delete an employee demographic record, prediction, and explanations."
          >
            <form onSubmit={handleEraseEmployee} className="space-y-4">
              <p className="text-xs text-foreground-muted">
                Enter the exact employee reference code (e.g. <code className="font-mono bg-canvas px-1">EMP-1042</code>).
                This operation permanently purges the individual from storage and recalculates affected aggregates.
              </p>

              <div>
                <label htmlFor="erase-emp-ref" className="block text-xs font-semibold text-foreground mb-1">
                  Employee Identifier
                </label>
                <Input
                  id="erase-emp-ref"
                  placeholder="e.g. EMP-1042"
                  value={employeeRefInput}
                  onChange={(e) => setEmployeeRefInput(e.target.value)}
                  required
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => {
                    setIsEraseModalOpen(false);
                    setEmployeeRefInput("");
                  }}
                  disabled={isErasingEmployee}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  variant="danger"
                  loading={isErasingEmployee}
                  disabled={!employeeRefInput.trim()}
                  icon={<Trash2 className="h-4 w-4" />}
                >
                  Confirm & Erase
                </Button>
              </div>
            </form>
          </Modal>

          {/* Delete Institution Confirmation Modal */}
          <Modal
            isOpen={isDeleteInstModalOpen}
            onClose={() => {
              setIsDeleteInstModalOpen(false);
              setTypedConfirmName("");
            }}
            title="Delete Institution Account"
            description="Initiate 7-day cooling-off period prior to permanent multi-table purge."
          >
            <form onSubmit={handleScheduleInstitutionDeletion} className="space-y-4">
              <div className="rounded-lg border border-danger/40 bg-danger-soft/20 p-3 text-xs text-foreground space-y-1">
                <p className="font-semibold text-danger flex items-center gap-1.5">
                  <AlertTriangle className="h-4 w-4 shrink-0" />
                  Mandatory 7-Day Cooling-off Period
                </p>
                <p className="text-foreground-muted">
                  Upon confirmation, all datasets, metrics, and alerts will be hidden from users.
                  An Administrator may cancel this action anytime within the next 7 days. Once the 7 days elapse,
                  every table across the tenant partition is permanently destroyed.
                </p>
              </div>

              <div>
                <label htmlFor="confirm-inst-name" className="block text-xs font-semibold text-foreground mb-1">
                  Type <span className="font-mono font-bold select-all">&quot;{tenantName}&quot;</span> to confirm:
                </label>
                <Input
                  id="confirm-inst-name"
                  placeholder={tenantName}
                  value={typedConfirmName}
                  onChange={(e) => setTypedConfirmName(e.target.value)}
                  required
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => {
                    setIsDeleteInstModalOpen(false);
                    setTypedConfirmName("");
                  }}
                  disabled={isSchedulingDeletion}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  variant="danger"
                  loading={isSchedulingDeletion}
                  disabled={typedConfirmName !== tenantName}
                  icon={<Trash2 className="h-4 w-4" />}
                >
                  Initiate 7-Day Deletion
                </Button>
              </div>
            </form>
          </Modal>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}

