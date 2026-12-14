"use client";

import * as React from "react";
import { Info, Lock, ShieldCheck, X } from "lucide-react";
import { Button } from "@/components/ui/button";

export interface DataProtectionStripProps {
  suppressedCount?: number;
}

export function DataProtectionStrip({ suppressedCount = 2 }: DataProtectionStripProps) {
  const [modalOpen, setModalOpen] = React.useState(false);

  return (
    <>
      <aside
        aria-label="Privacy and Data Protection Notice"
        className="border-border/80 shadow-xs flex flex-col justify-between gap-3 rounded-xl border bg-surface p-3.5 text-xs text-text-muted transition-colors sm:flex-row sm:items-center sm:px-5"
      >
        <div className="flex items-center gap-2.5">
          <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-primary-soft text-primary">
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
          </div>
          <p className="font-medium text-text-main">
            <strong className="font-semibold text-primary">{suppressedCount} small groups</strong>{" "}
            are hidden to protect individual identity and uphold strict privacy thresholds.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className="flex items-center gap-1 self-start rounded px-1 font-semibold text-primary hover:underline focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary sm:self-auto"
        >
          <Info className="h-3.5 w-3.5" aria-hidden="true" />
          <span>How this works</span>
        </button>
      </aside>

      {/* Modal Dialog */}
      {modalOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="privacy-modal-title"
          className="animate-in fade-in fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
        >
          <div className="max-h-[90vh] w-full max-w-lg space-y-4 overflow-y-auto rounded-2xl border border-border bg-surface p-6 text-xs shadow-2xl">
            <div className="flex items-start justify-between border-b border-border pb-3">
              <div className="flex items-center gap-2.5">
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary-soft text-primary">
                  <ShieldCheck className="h-5 w-5" aria-hidden="true" />
                </div>
                <div>
                  <h3 id="privacy-modal-title" className="text-base font-bold text-text-main">
                    Privacy Protection & Cell Masking
                  </h3>
                  <p className="text-xs text-text-muted">
                    Automated secondary suppression in compliance with statistical disclosure
                    limits.
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="rounded p-1 text-text-muted hover:text-text-main focus:outline-none focus:ring-1 focus:ring-primary"
                aria-label="Close dialog"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>

            <div className="space-y-3 leading-relaxed text-text-main">
              <div className="border-border/60 flex items-start gap-2.5 rounded-lg border bg-canvas p-3">
                <Lock className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
                <div>
                  <h4 className="mb-0.5 font-semibold text-text-main">The k ≥ 5 Privacy Rule</h4>
                  <p className="text-text-muted">
                    Any demographic subgroup containing fewer than 5 individuals is automatically
                    suppressed. Their specific headcount, salary averages, and promotion rates are
                    never displayed in charts, tables, tooltips, or underlying DOM elements.
                  </p>
                </div>
              </div>

              <div>
                <h4 className="mb-1 font-semibold text-text-main">Secondary Cell Masking</h4>
                <p className="text-text-muted">
                  To prevent malicious reverse-calculation from department totals, complementary
                  cohort cells are masked alongside primary suppressed cohorts.
                </p>
              </div>

              <div>
                <h4 className="mb-1 font-semibold text-text-main">Row-Level Tenant Isolation</h4>
                <p className="text-text-muted">
                  All institutional analytics are partitioned by tenant identifier. Data from one
                  university is never mixed with another.
                </p>
              </div>
            </div>

            <div className="flex justify-end border-t border-border pt-3">
              <Button variant="primary" size="sm" onClick={() => setModalOpen(false)}>
                Understood
              </Button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
