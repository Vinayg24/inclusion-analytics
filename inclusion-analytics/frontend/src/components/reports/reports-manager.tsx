"use client";

import * as React from "react";
import {
  AlertCircle,
  CalendarClock,
  CheckCircle2,
  Clock,
  Download,
  FileSpreadsheet,
  FileText,
  Loader2,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import {
  InclusionReportItem,
  REPORT_SECTION_OPTIONS,
  ReportFormat,
  ReportListResponse,
  ReportScheduleConfig,
} from "@/types/report";

function formatDateDisplay(isoString: string | null): string {
  if (!isoString) return "—";
  try {
    return new Date(isoString).toLocaleString("en-US", {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return isoString;
  }
}

export function ReportsManager() {
  // Generation form state
  const [periodLabel, setPeriodLabel] = React.useState("FY 2026 Q4 Review");
  const [selectedSections, setSelectedSections] = React.useState<string[]>(
    REPORT_SECTION_OPTIONS.map((s) => s.id)
  );
  const [selectedFormats, setSelectedFormats] = React.useState<ReportFormat[]>(["pdf", "docx"]);
  const [confirmAggregateOnly, setConfirmAggregateOnly] = React.useState(true);
  const [isSubmitting, setIsSubmitting] = React.useState(false);

  // History & active polling state
  const [history, setHistory] = React.useState<ReportListResponse | null>(null);
  const [activeJob, setActiveJob] = React.useState<InclusionReportItem | null>(null);
  const [isLoadingHistory, setIsLoadingHistory] = React.useState(true);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);
  const [statusBanner, setStatusBanner] = React.useState<string | null>(null);

  // Schedule state
  const [schedule, setSchedule] = React.useState<ReportScheduleConfig>({
    enabled: false,
    day_of_month: 1,
    hour_utc: 6,
    sections: REPORT_SECTION_OPTIONS.map((s) => s.id),
    formats: ["pdf", "docx"],
  });
  const [isSavingSchedule, setIsSavingSchedule] = React.useState(false);

  const loadReportsAndSchedule = React.useCallback(async () => {
    setIsLoadingHistory(true);
    setErrorMessage(null);
    try {
      const [listRes, schedRes] = await Promise.all([
        fetch("/api/reports"),
        fetch("/api/reports/schedule"),
      ]);
      if (!listRes.ok) {
        const err = await listRes.json().catch(() => ({}));
        throw new Error(err.detail || `Failed to load report history (${listRes.status})`);
      }
      const listData: ReportListResponse = await listRes.json();
      setHistory(listData);

      if (schedRes.ok) {
        const schedData: ReportScheduleConfig = await schedRes.json();
        setSchedule(schedData);
      }
    } catch (err: any) {
      setErrorMessage(err?.message || "Unable to load Inclusion Reports.");
    } finally {
      setIsLoadingHistory(false);
    }
  }, []);

  React.useEffect(() => {
    loadReportsAndSchedule();
  }, [loadReportsAndSchedule]);

  // Poll active background report job until completion
  React.useEffect(() => {
    if (!activeJob || (activeJob.status !== "queued" && activeJob.status !== "running")) {
      return;
    }

    const interval = setInterval(async () => {
      try {
        const res = await fetch(`/api/reports/${activeJob.id}`);
        if (!res.ok) return;
        const updated: InclusionReportItem = await res.json();
        setActiveJob(updated);
        if (updated.status === "succeeded" || updated.status === "failed") {
          loadReportsAndSchedule();
        }
      } catch {
        // Ignore transient poll errors
      }
    }, 1500);

    return () => clearInterval(interval);
  }, [activeJob, loadReportsAndSchedule]);

  const toggleSection = (sectionId: string) => {
    setSelectedSections((prev) =>
      prev.includes(sectionId) ? prev.filter((id) => id !== sectionId) : [...prev, sectionId]
    );
  };

  const toggleFormat = (fmt: ReportFormat) => {
    setSelectedFormats((prev) =>
      prev.includes(fmt) ? prev.filter((f) => f !== fmt) : [...prev, fmt]
    );
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setStatusBanner(null);

    if (!confirmAggregateOnly) {
      setErrorMessage("Please confirm that this briefing uses aggregate institutional data only.");
      return;
    }
    if (selectedSections.length === 0) {
      setErrorMessage("Select at least one report section to generate.");
      return;
    }
    if (selectedFormats.length === 0) {
      setErrorMessage("Select at least one output format (PDF or DOCX).");
      return;
    }

    setIsSubmitting(true);
    try {
      const res = await fetch("/api/reports", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          period_label: periodLabel.trim() || "Current Reporting Cycle",
          sections: selectedSections,
          formats: selectedFormats,
          confirm_aggregate_only: confirmAggregateOnly,
        }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(body.detail || `Report request failed (${res.status})`);
      }
      setActiveJob(body as InclusionReportItem);
      setStatusBanner(`Report job queued for "${body.period_label}".`);
      await loadReportsAndSchedule();
    } catch (err: any) {
      setErrorMessage(err?.message || "Failed to enqueue Inclusion Report generation.");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSaveSchedule = async () => {
    setIsSavingSchedule(true);
    setErrorMessage(null);
    setStatusBanner(null);
    try {
      const res = await fetch("/api/reports/schedule", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(schedule),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(body.detail || "Failed to update monthly schedule.");
      }
      setSchedule(body as ReportScheduleConfig);
      setStatusBanner(
        body.enabled
          ? `Monthly automated report enabled (Day ${body.day_of_month} at ${String(body.hour_utc).padStart(2, "0")}:00 UTC).`
          : "Monthly automated report schedule paused."
      );
    } catch (err: any) {
      setErrorMessage(err?.message || "Unable to save monthly schedule.");
    } finally {
      setIsSavingSchedule(false);
    }
  };

  const buildProxyDownloadHref = (signedPath: string | null) => {
    if (!signedPath) return "#";
    // Convert backend /reports/{id}/download?... to /api/reports/{id}/download?...
    return signedPath.startsWith("/reports/") ? `/api${signedPath}` : signedPath;
  };

  return (
    <div className="space-y-6">
      {/* Aggregate Data Only Privacy Notice Banner */}
      <div
        role="note"
        aria-label="Aggregate data privacy notice"
        className="flex items-start gap-3 rounded-xl border border-primary/30 bg-primary-soft/60 px-4 py-3 text-xs text-text-main shadow-2xs"
      >
        <ShieldCheck className="h-5 w-5 text-primary shrink-0 mt-0.5" aria-hidden="true" />
        <div className="space-y-1">
          <p className="font-bold">Aggregate Data Only — Zero Individual Records Included</p>
          <p className="text-text-muted leading-relaxed">
            Every PDF and DOCX Inclusion Report is compiled server-side through the privacy-protected service layer.
            Small demographic cells (fewer than 5 people) are suppressed automatically, hidden group identities are never named,
            and individual employee identifiers, names, or personal risk scores are strictly excluded.
          </p>
        </div>
      </div>

      {/* Feedback & Error Alerts */}
      {errorMessage && (
        <div
          role="alert"
          className="flex items-center gap-2.5 rounded-xl border border-danger/40 bg-danger-soft/30 p-3.5 text-xs text-danger"
        >
          <AlertCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span className="font-medium">{errorMessage}</span>
        </div>
      )}

      {statusBanner && (
        <div
          role="status"
          aria-live="polite"
          className="flex items-center gap-2.5 rounded-xl border border-success/40 bg-success-soft/40 p-3.5 text-xs text-text-main"
        >
          <CheckCircle2 className="h-4 w-4 text-success shrink-0" aria-hidden="true" />
          <span className="font-medium">{statusBanner}</span>
        </div>
      )}

      {/* Active Background Job Progress Card */}
      {activeJob && (
        <div
          role="status"
          aria-live="polite"
          className="rounded-2xl border border-border bg-surface p-5 shadow-xs space-y-3"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              {activeJob.status === "succeeded" ? (
                <CheckCircle2 className="h-5 w-5 text-success" aria-hidden="true" />
              ) : activeJob.status === "failed" ? (
                <AlertCircle className="h-5 w-5 text-danger" aria-hidden="true" />
              ) : (
                <Loader2 className="h-5 w-5 animate-spin text-primary" aria-hidden="true" />
              )}
              <div>
                <h2 className="text-sm font-bold text-text-main">
                  Latest Report Job: {activeJob.period_label}
                </h2>
                <p className="text-xs text-text-muted">
                  Status:{" "}
                  <span className="font-semibold capitalize text-text-main">{activeJob.status}</span>
                  {activeJob.suppressed_groups_count !== null &&
                    ` • ${activeJob.suppressed_groups_count} small cells hidden`}
                </p>
              </div>
            </div>

            {activeJob.status === "succeeded" && activeJob.download_links && (
              <div className="flex items-center gap-2">
                {activeJob.download_links.pdf && (
                  <a
                    href={buildProxyDownloadHref(activeJob.download_links.pdf)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3 py-1.5 text-xs font-semibold text-on-primary shadow-xs hover:bg-primary-hover"
                  >
                    <Download className="h-3.5 w-3.5" aria-hidden="true" />
                    Download PDF
                  </a>
                )}
                {activeJob.download_links.docx && (
                  <a
                    href={buildProxyDownloadHref(activeJob.download_links.docx)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-canvas px-3 py-1.5 text-xs font-semibold text-text-main hover:bg-surface"
                  >
                    <Download className="h-3.5 w-3.5" aria-hidden="true" />
                    Download DOCX
                  </a>
                )}
              </div>
            )}
          </div>

          {activeJob.status === "failed" && activeJob.error_message && (
            <p className="text-xs text-danger bg-danger-soft/20 rounded-lg p-2.5 border border-danger/20">
              {activeJob.error_message}
            </p>
          )}
        </div>
      )}

      {/* Top Two-Column Workspace: Generator Form + Monthly Schedule */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Generate On-Demand Report Form (2 cols) */}
        <form
          onSubmit={handleGenerate}
          className="lg:col-span-2 rounded-2xl border border-border bg-surface p-5 sm:p-6 shadow-xs space-y-5"
        >
          <div className="flex items-center gap-2 border-b border-border/80 pb-3">
            <FileText className="h-4 w-4 text-primary" aria-hidden="true" />
            <h2 className="text-sm font-bold text-text-main">Generate On-Demand Inclusion Report</h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label htmlFor="report-period-input" className="block text-xs font-semibold text-text-main">
                Reporting Period Label
              </label>
              <input
                id="report-period-input"
                type="text"
                value={periodLabel}
                onChange={(e) => setPeriodLabel(e.target.value)}
                required
                maxLength={120}
                placeholder="e.g., FY 2026 Annual Review"
                className="w-full rounded-lg border border-border-input bg-canvas px-3 py-2 text-xs text-text-main focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>

            <div className="space-y-1.5">
              <span className="block text-xs font-semibold text-text-main">Output Formats</span>
              <div className="flex items-center gap-4 pt-1.5">
                <label className="inline-flex items-center gap-2 text-xs text-text-main cursor-pointer">
                  <input
                    type="checkbox"
                    checked={selectedFormats.includes("pdf")}
                    onChange={() => toggleFormat("pdf")}
                    className="h-4 w-4 accent-primary rounded"
                  />
                  <span>Accessible PDF</span>
                </label>
                <label className="inline-flex items-center gap-2 text-xs text-text-main cursor-pointer">
                  <input
                    type="checkbox"
                    checked={selectedFormats.includes("docx")}
                    onChange={() => toggleFormat("docx")}
                    className="h-4 w-4 accent-primary rounded"
                  />
                  <span>Word (.docx)</span>
                </label>
              </div>
            </div>
          </div>

          {/* Section Toggles */}
          <fieldset className="space-y-2.5">
            <legend className="text-xs font-semibold text-text-main">
              Report Sections to Include ({selectedSections.length} of {REPORT_SECTION_OPTIONS.length})
            </legend>
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2.5">
              {REPORT_SECTION_OPTIONS.map((sec) => {
                const checked = selectedSections.includes(sec.id);
                return (
                  <label
                    key={sec.id}
                    className={`flex items-start gap-2 rounded-xl border p-2.5 text-xs cursor-pointer transition-colors ${
                      checked
                        ? "border-primary/50 bg-primary-soft/30"
                        : "border-border bg-canvas/50 opacity-80"
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleSection(sec.id)}
                      className="mt-0.5 h-3.5 w-3.5 accent-primary rounded"
                    />
                    <div>
                      <span className="block font-semibold text-text-main">{sec.label}</span>
                      <span className="block text-[11px] text-text-muted leading-snug">
                        {sec.description}
                      </span>
                    </div>
                  </label>
                );
              })}
            </div>
          </fieldset>

          {/* Aggregate Confirmation & Submit */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-t border-border/80 pt-4">
            <label className="inline-flex items-start gap-2 text-xs text-text-main cursor-pointer max-w-md">
              <input
                type="checkbox"
                checked={confirmAggregateOnly}
                onChange={(e) => setConfirmAggregateOnly(e.target.checked)}
                className="mt-0.5 h-4 w-4 accent-primary rounded"
              />
              <span>
                I confirm this briefing contains aggregate institutional metrics only and is intended for
                decision support, not automated decisions.
              </span>
            </label>

            <Button type="submit" disabled={isSubmitting} className="shrink-0">
              {isSubmitting ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
                  Queuing...
                </>
              ) : (
                <>
                  <FileSpreadsheet className="mr-2 h-4 w-4" aria-hidden="true" />
                  Generate Report
                </>
              )}
            </Button>
          </div>
        </form>

        {/* Monthly Automated Schedule Card (1 col) */}
        <div className="rounded-2xl border border-border bg-surface p-5 sm:p-6 shadow-xs flex flex-col justify-between space-y-4">
          <div className="space-y-4">
            <div className="flex items-center justify-between border-b border-border/80 pb-3">
              <div className="flex items-center gap-2">
                <CalendarClock className="h-4 w-4 text-primary" aria-hidden="true" />
                <h2 className="text-sm font-bold text-text-main">Monthly Schedule</h2>
              </div>
              <Badge variant={schedule.enabled ? "success" : "default"} className="text-[11px]">
                {schedule.enabled ? "Active" : "Paused"}
              </Badge>
            </div>

            <p className="text-xs text-text-muted leading-relaxed">
              Automatically compile an idempotent monthly executive briefing for leadership archival.
            </p>

            <label className="flex items-center justify-between rounded-xl border border-border bg-canvas px-3 py-2.5 text-xs font-semibold text-text-main cursor-pointer">
              <span>Enable monthly auto-generation</span>
              <input
                type="checkbox"
                checked={schedule.enabled}
                onChange={(e) => setSchedule((prev) => ({ ...prev, enabled: e.target.checked }))}
                className="h-4 w-4 accent-primary rounded"
              />
            </label>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1">
                <label htmlFor="sched-day" className="block text-[11px] font-semibold text-text-main">
                  Day of Month (1–28)
                </label>
                <input
                  id="sched-day"
                  type="number"
                  min={1}
                  max={28}
                  value={schedule.day_of_month}
                  onChange={(e) =>
                    setSchedule((prev) => ({
                      ...prev,
                      day_of_month: Math.max(1, Math.min(28, Number(e.target.value) || 1)),
                    }))
                  }
                  className="w-full rounded-lg border border-border-input bg-canvas px-2.5 py-1.5 text-xs text-text-main"
                />
              </div>

              <div className="space-y-1">
                <label htmlFor="sched-hour" className="block text-[11px] font-semibold text-text-main">
                  Hour (UTC 0–23)
                </label>
                <input
                  id="sched-hour"
                  type="number"
                  min={0}
                  max={23}
                  value={schedule.hour_utc}
                  onChange={(e) =>
                    setSchedule((prev) => ({
                      ...prev,
                      hour_utc: Math.max(0, Math.min(23, Number(e.target.value) || 0)),
                    }))
                  }
                  className="w-full rounded-lg border border-border-input bg-canvas px-2.5 py-1.5 text-xs text-text-main"
                />
              </div>
            </div>
          </div>

          <Button
            type="button"
            variant="secondary"
            onClick={handleSaveSchedule}
            disabled={isSavingSchedule}
            className="w-full"
          >
            {isSavingSchedule ? "Saving Schedule..." : "Save Schedule"}
          </Button>
        </div>
      </div>

      {/* Report History Table */}
      <div className="rounded-2xl border border-border bg-surface shadow-xs overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-5 py-4 bg-canvas/30">
          <div>
            <h2 className="text-sm font-bold text-text-main">Generated Inclusion Reports History</h2>
            <p className="text-xs text-text-muted">
              Retained for {history?.retention_months ?? 12} months per institutional policy. Download links expire after 15 minutes.
            </p>
          </div>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={loadReportsAndSchedule}
            className="h-8 text-xs"
          >
            <RefreshCw className="mr-1.5 h-3.5 w-3.5" aria-hidden="true" />
            Refresh
          </Button>
        </div>

        {isLoadingHistory ? (
          <div className="p-6 space-y-3">
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
          </div>
        ) : !history || !history.items || history.items.length === 0 ? (
          <div className="p-8">
            <EmptyState
              title="No Inclusion Reports generated yet"
              description="Configure your sections above and click Generate Report to compile your institution's first aggregate PDF and DOCX briefing."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse" aria-label="Inclusion Reports History">
              <thead>
                <tr className="border-b border-border bg-canvas text-[11px] font-semibold text-text-muted">
                  <th scope="col" className="p-3.5">Report Period &amp; Provenance</th>
                  <th scope="col" className="p-3.5">Status</th>
                  <th scope="col" className="p-3.5">Trigger</th>
                  <th scope="col" className="p-3.5">Generated</th>
                  <th scope="col" className="p-3.5">Retention Until</th>
                  <th scope="col" className="p-3.5 text-right">Downloads (Signed)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border text-xs">
                {history.items.map((rep) => (
                  <tr key={rep.id} className="hover:bg-canvas/40 transition-colors">
                    <td className="p-3.5">
                      <span className="block font-bold text-text-main">{rep.period_label}</span>
                      <span className="block text-[11px] text-text-muted">
                        Provenance: {rep.data_provenance || "tenant_internal"}
                        {rep.suppressed_groups_count !== null &&
                          ` • ${rep.suppressed_groups_count} hidden small cells`}
                      </span>
                    </td>
                    <td className="p-3.5">
                      <Badge
                        variant={
                          rep.status === "succeeded"
                            ? "success"
                            : rep.status === "failed"
                            ? "danger"
                            : "warning"
                        }
                        className="capitalize text-[11px]"
                      >
                        {rep.status}
                      </Badge>
                    </td>
                    <td className="p-3.5 text-text-muted capitalize">
                      {rep.trigger_type.replace("_", " ")}
                    </td>
                    <td className="p-3.5 text-text-muted">{formatDateDisplay(rep.created_at)}</td>
                    <td className="p-3.5 text-text-muted">{formatDateDisplay(rep.expires_at)}</td>
                    <td className="p-3.5 text-right">
                      {rep.status === "succeeded" && rep.download_links ? (
                        <div className="inline-flex items-center gap-2">
                          {rep.download_links.pdf && (
                            <a
                              href={buildProxyDownloadHref(rep.download_links.pdf)}
                              className="inline-flex items-center gap-1 rounded-md bg-primary px-2.5 py-1 text-[11px] font-semibold text-on-primary hover:bg-primary-hover"
                              aria-label={`Download PDF report for ${rep.period_label}`}
                            >
                              <Download className="h-3 w-3" aria-hidden="true" />
                              PDF
                            </a>
                          )}
                          {rep.download_links.docx && (
                            <a
                              href={buildProxyDownloadHref(rep.download_links.docx)}
                              className="inline-flex items-center gap-1 rounded-md border border-border bg-canvas px-2.5 py-1 text-[11px] font-semibold text-text-main hover:bg-surface"
                              aria-label={`Download DOCX report for ${rep.period_label}`}
                            >
                              <Download className="h-3 w-3" aria-hidden="true" />
                              DOCX
                            </a>
                          )}
                        </div>
                      ) : rep.status === "failed" ? (
                        <span className="text-[11px] text-danger">Failed</span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[11px] text-text-muted">
                          <Clock className="h-3 w-3" aria-hidden="true" />
                          Processing
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
