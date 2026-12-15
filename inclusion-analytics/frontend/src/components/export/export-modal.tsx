"use client";

import * as React from "react";
import { Download, FileSpreadsheet, ShieldAlert, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";

export interface ExportModalProps {
  isOpen: boolean;
  onClose: () => void;
  exportType: "metrics" | "alerts" | "audit-log";
  title?: string;
  description?: string;
  downloadEndpoint: string;
  filtersSummary?: Record<string, string>;
  filenamePrefix?: string;
}

export function ExportModal({
  isOpen,
  onClose,
  exportType,
  title,
  description,
  downloadEndpoint,
  filtersSummary = {},
  filenamePrefix,
}: ExportModalProps) {
  const [isExporting, setIsExporting] = React.useState(false);
  const closeBtnRef = React.useRef<HTMLButtonElement>(null);

  React.useEffect(() => {
    if (isOpen && closeBtnRef.current) {
      closeBtnRef.current.focus();
    }
  }, [isOpen]);

  React.useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && isOpen && !isExporting) {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, isExporting, onClose]);

  if (!isOpen) return null;

  const defaultTitle =
    title ||
    (exportType === "metrics"
      ? "Confirm Metrics Export"
      : exportType === "alerts"
      ? "Confirm Alerts Export"
      : "Confirm Audit Log Export");

  const defaultDesc =
    description ||
    (exportType === "metrics"
      ? "Export aggregated institutional and departmental inclusion metrics as a safe CSV file. All cohorts with fewer than 5 people are suppressed."
      : exportType === "alerts"
      ? "Export active and historical disparity alerts for your institution as a safe CSV file."
      : "Export immutable governance audit log records matching your active filters.");

  const defaultPrefix = filenamePrefix || exportType;

  const handleDownload = async () => {
    setIsExporting(true);
    try {
      const res = await fetch(downloadEndpoint);
      if (!res.ok) throw new Error(`Export failed with status ${res.status}`);
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${defaultPrefix}_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      onClose();
    } catch (err) {
      alert("Export failed: " + (err instanceof Error ? err.message : String(err)));
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="export-dialog-title"
    >
      <button
        type="button"
        tabIndex={-1}
        aria-label="Close export modal"
        className="fixed inset-0 bg-black/60 backdrop-blur-sm cursor-default"
        onClick={onClose}
      />
      <div
        className="relative z-10 w-full max-w-md rounded-xl border border-border bg-surface p-6 shadow-2xl flex flex-col gap-4 text-text-main"
      >
        {/* Header */}
        <div className="flex items-center justify-between pb-2 border-b border-border">
          <div className="flex items-center gap-2.5 text-primary">
            <FileSpreadsheet className="h-5 w-5" aria-hidden="true" />
            <h3 id="export-dialog-title" className="text-base font-bold text-text-main">
              {defaultTitle}
            </h3>
          </div>
          <button
            ref={closeBtnRef}
            onClick={onClose}
            disabled={isExporting}
            className="rounded p-1 text-text-muted hover:bg-surface-alt hover:text-text-main focus:outline-none focus:ring-2 focus:ring-primary min-h-[36px] min-w-[36px] flex items-center justify-center"
            aria-label="Close export dialog"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Description */}
        <p className="text-xs text-text-muted leading-relaxed">
          {defaultDesc}
        </p>

        {/* Safety Badges */}
        <div className="rounded-lg bg-surface-alt p-3 border border-border text-xs flex flex-col gap-1.5">
          <div className="flex justify-between items-center">
            <span className="text-text-muted">Privacy Suppression:</span>
            <span className="font-semibold text-success">Applied (k &lt; 5 hidden)</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-text-muted">Formula Injection Defense:</span>
            <span className="font-semibold text-success">Neutralized</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-text-muted">Individual Predictions:</span>
            <span className="font-semibold text-text-main">Excluded (Bulk Safe)</span>
          </div>
          {Object.entries(filtersSummary).map(([k, v]) => (
            <div key={k} className="flex justify-between items-center text-text-muted">
              <span>{k}:</span>
              <span className="font-mono text-text-main">{v}</span>
            </div>
          ))}
        </div>

        {/* Action Buttons */}
        <div className="flex items-center justify-end gap-3 pt-2">
          <Button
            variant="outline"
            onClick={onClose}
            disabled={isExporting}
            className="min-h-[44px]"
          >
            Cancel
          </Button>
          <Button
            variant="primary"
            onClick={handleDownload}
            disabled={isExporting}
            className="min-h-[44px] gap-2"
          >
            {isExporting ? <Spinner size="sm" /> : <Download className="h-4 w-4" />}
            <span>{isExporting ? "Exporting..." : "Download CSV"}</span>
          </Button>
        </div>
      </div>
    </div>
  );
}

