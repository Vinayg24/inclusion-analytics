"use client";

import * as React from "react";
import Link from "next/link";
import { CheckCircle2, ChevronRight, Sparkles, X } from "lucide-react";
import { Button } from "@/components/ui/button";

export interface OnboardingBannerProps {
  isAdmin?: boolean;
  hasUploadedData?: boolean;
}

export function OnboardingBanner({
  isAdmin = false,
  hasUploadedData = true,
}: OnboardingBannerProps) {
  const [isDismissed, setIsDismissed] = React.useState(false);
  const [isExpanded, setIsExpanded] = React.useState(false);

  React.useEffect(() => {
    if (typeof window !== "undefined") {
      const dismissed = localStorage.getItem("ia_onboarding_dismissed");
      if (dismissed === "true") {
        setIsDismissed(true);
      }
    }
  }, []);

  if (!isAdmin || isDismissed) {
    return null;
  }

  const steps = [
    { id: 1, label: "Register institution", completed: true },
    { id: 2, label: "Upload baseline dataset", completed: hasUploadedData },
    { id: 3, label: "Invite governance members", completed: false },
  ];

  const completedCount = steps.filter((s) => s.completed).length;
  const isAllComplete = completedCount === steps.length;

  const handleDismiss = () => {
    setIsDismissed(true);
    if (typeof window !== "undefined") {
      localStorage.setItem("ia_onboarding_dismissed", "true");
    }
  };

  // When all steps are done, collapse to a slim single line
  if (isAllComplete) {
    return (
      <div className="border-success/30 flex items-center justify-between rounded-xl border bg-success-soft px-4 py-2 text-xs text-text-main">
        <div className="flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 text-success" aria-hidden="true" />
          <span className="font-semibold">
            Setup complete: All institutional baseline steps finished.
          </span>
        </div>
        <button
          onClick={handleDismiss}
          className="rounded p-1 text-text-muted hover:text-text-main focus:outline-none focus:ring-1 focus:ring-primary"
          aria-label="Dismiss setup banner"
        >
          <X className="h-3.5 w-3.5" aria-hidden="true" />
        </button>
      </div>
    );
  }

  return (
    <aside
      aria-label="Institutional Setup Checklist"
      className="shadow-xs rounded-xl border border-border bg-surface p-3 text-xs transition-all sm:px-4 sm:py-2.5"
    >
      <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
        <div className="flex items-center gap-2.5">
          <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary-soft text-primary">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-text-main">Setup Checklist</span>
            <span className="text-text-muted">·</span>
            <span className="text-text-muted">
              {completedCount} of {steps.length} completed
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2 self-end sm:self-auto">
          {!isExpanded ? (
            <button
              type="button"
              onClick={() => setIsExpanded(true)}
              className="flex items-center gap-0.5 rounded px-1 text-xs font-medium text-primary hover:underline focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
            >
              View steps <ChevronRight className="h-3 w-3" aria-hidden="true" />
            </button>
          ) : (
            <button
              type="button"
              onClick={() => setIsExpanded(false)}
              className="rounded px-1 text-xs font-medium text-text-muted hover:text-text-main focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
            >
              Hide steps
            </button>
          )}
          <button
            type="button"
            onClick={handleDismiss}
            className="ml-1 rounded p-1 text-text-muted hover:text-text-main focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
            title="Dismiss checklist"
            aria-label="Dismiss setup checklist"
          >
            <X className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </div>
      </div>

      {isExpanded && (
        <div className="border-border/60 mt-3 grid grid-cols-1 gap-2 border-t pt-3 text-xs md:grid-cols-3">
          {steps.map((step) => (
            <div
              key={step.id}
              className={`flex items-center justify-between rounded-lg border p-2.5 ${
                step.completed
                  ? "bg-canvas/50 border-border/40 text-text-muted line-through"
                  : "bg-surface-elevated/40 border-primary/30 font-semibold text-text-main"
              }`}
            >
              <div className="flex items-center gap-2">
                {step.completed ? (
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-success" aria-hidden="true" />
                ) : (
                  <span className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full border border-primary text-[10px] text-primary">
                    {step.id}
                  </span>
                )}
                <span>{step.label}</span>
              </div>
              {!step.completed && (
                <Link href={step.id === 2 ? "/upload" : "/settings"}>
                  <Button variant="primary" size="sm" className="h-6 px-2 text-[11px]">
                    {step.id === 2 ? "Upload" : "Invite"}
                  </Button>
                </Link>
              )}
            </div>
          ))}
        </div>
      )}
    </aside>
  );
}
