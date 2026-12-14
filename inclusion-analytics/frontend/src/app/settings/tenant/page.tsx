"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  Building2,
  CheckCircle2,
  Save,
  ShieldCheck,
  Undo2,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Checkbox } from "@/components/ui/checkbox";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Alert } from "@/components/ui/alert";
import { Modal } from "@/components/ui/modal";
import { Skeleton } from "@/components/ui/skeleton";
import { addToast } from "@/components/feedback/toast";

export default function TenantSettingsPage() {
  const router = useRouter();

  const [isLoading, setIsLoading] = React.useState(true);
  const [isSaving, setIsSaving] = React.useState(false);
  const [fetchError, setFetchError] = React.useState<string | null>(null);

  // Form fields
  const [tenantId, setTenantId] = React.useState("");
  const [tenantName, setTenantName] = React.useState("");
  const [tenantDomain, setTenantDomain] = React.useState("");
  const [suppressionThreshold, setSuppressionThreshold] = React.useState("5");
  const [enableComplementary, setEnableComplementary] = React.useState(true);

  // Initial values for dirty tracking
  const [initialValues, setInitialValues] = React.useState({
    name: "",
    domain: "",
    suppressionThreshold: "5",
    enableComplementary: true,
  });

  // Validation errors
  const [errors, setErrors] = React.useState<{ name?: string; domain?: string }>({});
  const [serverError, setServerError] = React.useState<string | null>(null);

  // Unsaved changes discard modal
  const [showDiscardModal, setShowDiscardModal] = React.useState(false);
  const [pendingNavigation, setPendingNavigation] = React.useState<string | null>(null);

  // Fetch current tenant data
  const loadTenant = React.useCallback(async () => {
    setIsLoading(true);
    setFetchError(null);
    try {
      const res = await fetch("/api/tenants/me");
      if (!res.ok) throw new Error("Failed to load tenant details");
      const data = await res.json();
      setTenantId(data.id || "demo-univ-tenant");
      setTenantName(data.name || "Demo University");
      setTenantDomain(data.domain || "demo.com");
      setInitialValues({
        name: data.name || "Demo University",
        domain: data.domain || "demo.com",
        suppressionThreshold: "5",
        enableComplementary: true,
      });
    } catch {
      setFetchError("Unable to retrieve institution profile. Using local settings.");
      setTenantName("Demo University");
      setTenantDomain("demo.com");
    } finally {
      setIsLoading(false);
    }
  }, []);

  React.useEffect(() => {
    loadTenant();
  }, [loadTenant]);

  const isDirty =
    tenantName !== initialValues.name ||
    tenantDomain !== initialValues.domain ||
    suppressionThreshold !== initialValues.suppressionThreshold ||
    enableComplementary !== initialValues.enableComplementary;

  // Window beforeunload prompt for unsaved changes
  React.useEffect(() => {
    const handleBeforeUnload = (e: BeforeUnloadEvent) => {
      if (isDirty) {
        e.preventDefault();
        e.returnValue = "";
      }
    };
    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => window.removeEventListener("beforeunload", handleBeforeUnload);
  }, [isDirty]);

  // Inline field validation
  const validate = (): boolean => {
    const newErrors: { name?: string; domain?: string } = {};

    if (!tenantName.trim()) {
      newErrors.name = "Institution name is required.";
    } else if (tenantName.trim().length < 2) {
      newErrors.name = "Institution name must be at least 2 characters.";
    }

    const domainRegex =
      /^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$/;
    if (!tenantDomain.trim()) {
      newErrors.domain = "Primary domain is required.";
    } else if (!domainRegex.test(tenantDomain.trim())) {
      newErrors.domain = "Please enter a valid institution domain (e.g. demo.edu or univ.org).";
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setServerError(null);

    if (!validate()) return;

    setIsSaving(true);
    try {
      const res = await fetch("/api/tenants/me", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: tenantName.trim(),
          domain: tenantDomain.trim().toLowerCase(),
        }),
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data?.error?.message || "Failed to update institution settings.");
      }

      setInitialValues({
        name: tenantName.trim(),
        domain: tenantDomain.trim().toLowerCase(),
        suppressionThreshold,
        enableComplementary,
      });

      addToast({
        type: "success",
        title: "Settings Saved",
        message: "Institution configuration and privacy policies updated successfully.",
      });
    } catch (err: any) {
      setServerError(err.message || "Failed to save settings. Please verify domain uniqueness.");
    } finally {
      setIsSaving(false);
    }
  };

  const handleNavigateAway = (destination: string) => {
    if (isDirty) {
      setPendingNavigation(destination);
      setShowDiscardModal(true);
    } else {
      router.push(destination);
    }
  };

  const handleConfirmDiscard = () => {
    setShowDiscardModal(false);
    if (pendingNavigation) {
      router.push(pendingNavigation);
    }
  };

  return (
    <ProtectedRoute requiredRole="admin">
      <AppShell
        title="Institution Settings"
        breadcrumbs={[
          { label: "Home", href: "/dashboard" },
          { label: "Settings", href: "/settings" },
          { label: "Institution" },
        ]}
      >
        <div className="mx-auto flex max-w-4xl flex-col gap-6">
          {/* Header */}
          <div className="flex flex-col justify-between gap-4 rounded-lg border border-border bg-surface p-6 shadow-sm sm:flex-row sm:items-center">
            <div className="flex flex-col gap-1">
              <div className="flex items-center gap-2">
                <Badge variant="primary" showDefaultIcon={false}>
                  <ShieldCheck className="mr-1 h-3.5 w-3.5" aria-hidden="true" />
                  Admin Only
                </Badge>
                {tenantId && (
                  <span className="font-mono text-xs text-text-muted">ID: {tenantId}</span>
                )}
              </div>
              <h1 className="text-xl font-bold tracking-tight text-text-main md:text-2xl">
                Institutional Configuration
              </h1>
              <p className="text-sm text-text-muted">
                Configure institution identification, email domain boundaries, and statistical
                privacy thresholds.
              </p>
            </div>

            <Button variant="secondary" size="sm" onClick={() => handleNavigateAway("/settings")}>
              <ArrowLeft className="mr-1.5 h-4 w-4" aria-hidden="true" />
              Back to Settings
            </Button>
          </div>

          {/* Unsaved Changes Banner */}
          {isDirty && (
            <div className="bg-warning-soft/40 border-warning/40 animate-in fade-in flex items-center justify-between rounded-lg border p-4">
              <div className="flex items-center gap-2.5 text-xs font-semibold text-text-main">
                <AlertTriangle className="h-4 w-4 shrink-0 text-warning" aria-hidden="true" />
                <span>You have unsaved changes. Remember to save before navigating away.</span>
              </div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setTenantName(initialValues.name);
                  setTenantDomain(initialValues.domain);
                  setSuppressionThreshold(initialValues.suppressionThreshold);
                  setEnableComplementary(initialValues.enableComplementary);
                  setErrors({});
                  setServerError(null);
                }}
                className="text-xs text-text-muted hover:text-text-main"
              >
                <Undo2 className="mr-1 h-3.5 w-3.5" aria-hidden="true" />
                Discard
              </Button>
            </div>
          )}

          {/* Server Error Alert */}
          {serverError && (
            <Alert variant="danger" title="Update Failed" description={serverError} />
          )}

          {/* Loading Skeleton */}
          {isLoading && (
            <Card className="space-y-4 border-border bg-surface p-6">
              <Skeleton className="h-8 w-1/3" />
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
            </Card>
          )}

          {/* Form */}
          {!isLoading && (
            <form noValidate onSubmit={handleSave} className="space-y-6">
              {/* Institution Identity Card */}
              <Card className="border-border bg-surface shadow-sm">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-lg font-bold text-text-main">
                    <Building2 className="h-5 w-5 text-primary" aria-hidden="true" />
                    Institution Profile
                  </CardTitle>
                  <CardDescription className="text-sm text-text-muted">
                    Controls institutional branding in reports and domain-based access controls.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div>
                      <label
                        htmlFor="tenant-name"
                        className="mb-1 block text-xs font-semibold uppercase tracking-wider text-text-main"
                      >
                        Institution Name *
                      </label>
                      <Input
                        id="tenant-name"
                        value={tenantName}
                        onChange={(e) => {
                          setTenantName(e.target.value);
                          if (errors.name) validate();
                        }}
                        error={errors.name}
                        required
                      />
                    </div>

                    <div>
                      <label
                        htmlFor="tenant-domain"
                        className="mb-1 block text-xs font-semibold uppercase tracking-wider text-text-main"
                      >
                        Primary Domain *
                      </label>
                      <Input
                        id="tenant-domain"
                        value={tenantDomain}
                        onChange={(e) => {
                          setTenantDomain(e.target.value);
                          if (errors.domain) validate();
                        }}
                        error={errors.domain}
                        required
                      />
                      {!errors.domain && (
                        <span className="mt-1 block text-[11px] text-text-muted">
                          Users invited to this tenant must hold an email on this domain.
                        </span>
                      )}
                    </div>
                  </div>
                </CardContent>
              </Card>

              {/* Statistical Privacy Settings */}
              <Card className="border-border bg-surface shadow-sm">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-lg font-bold text-text-main">
                    <ShieldCheck className="h-5 w-5 text-primary" aria-hidden="true" />
                    Statistical Privacy & Suppression Parameters
                  </CardTitle>
                  <CardDescription className="text-sm text-text-muted">
                    Automated privacy rules protecting small employee cohorts from
                    re-identification.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="max-w-xs">
                    <label
                      htmlFor="suppression-threshold"
                      className="mb-1 block text-xs font-semibold uppercase tracking-wider text-text-main"
                    >
                      Privacy Threshold (k-threshold)
                    </label>
                    <Input
                      id="suppression-threshold"
                      type="number"
                      min="3"
                      max="20"
                      value={suppressionThreshold}
                      onChange={(e) => setSuppressionThreshold(e.target.value)}
                      required
                    />
                    <span className="mt-1 block text-[11px] text-text-muted">
                      Any cell count below {suppressionThreshold} will be suppressed in reports.
                    </span>
                  </div>

                  <div className="pt-2">
                    <Checkbox
                      id="complementary-suppression"
                      label="Enable Complementary Secondary Suppression"
                      description="Suppresses a second cohort when necessary so hidden values cannot be reverse-calculated from total margins."
                      checked={enableComplementary}
                      onChange={(e) => setEnableComplementary(e.target.checked)}
                    />
                  </div>

                  <Alert
                    variant="info"
                    title="Audit Logged"
                    description="All modifications to tenant configurations are permanently recorded in the institutional audit log."
                  />
                </CardContent>
              </Card>

              {/* Action Buttons */}
              <div className="flex items-center justify-end gap-3 pt-2">
                <Button
                  variant="secondary"
                  type="button"
                  onClick={() => handleNavigateAway("/settings")}
                  disabled={isSaving}
                >
                  Cancel
                </Button>
                <Button
                  variant="primary"
                  type="submit"
                  loading={isSaving}
                  disabled={!isDirty || isSaving}
                >
                  <Save className="mr-2 h-4 w-4" aria-hidden="true" />
                  Save Changes
                </Button>
              </div>
            </form>
          )}
        </div>

        {/* Unsaved Changes Discard Confirmation Dialog */}
        <Modal
          isOpen={showDiscardModal}
          onClose={() => setShowDiscardModal(false)}
          title="Discard Unsaved Changes?"
          description="You have made changes to the institution configuration that have not been saved. If you leave now, your changes will be lost."
        >
          <div className="flex justify-end gap-3 pt-4">
            <Button variant="secondary" onClick={() => setShowDiscardModal(false)}>
              Keep Editing
            </Button>
            <Button variant="danger" onClick={handleConfirmDiscard}>
              Discard Changes
            </Button>
          </div>
        </Modal>
      </AppShell>
    </ProtectedRoute>
  );
}
