"use client";

import * as React from "react";
import { AlertTriangle, RefreshCw, Mail, Home } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  React.useEffect(() => {
    // Log exception to monitoring service
    console.error("Global ErrorBoundary captured an error:", error);
  }, [error]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-canvas p-4 text-text-main">
      <div
        role="alert"
        aria-live="assertive"
        className="w-full max-w-lg space-y-6 rounded-2xl border border-border bg-surface p-8 text-center shadow-xl"
      >
        <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-danger-soft text-danger">
          <AlertTriangle className="h-8 w-8" aria-hidden="true" />
        </div>

        <div className="space-y-2">
          <h1 className="text-2xl font-bold tracking-tight text-text-main">Something went wrong</h1>
          <p className="text-sm leading-relaxed text-text-muted">
            An unexpected error occurred while loading this view. You can try refreshing the current
            page or report the issue to our technical support team.
          </p>
          {error.digest && (
            <p className="bg-canvas/60 inline-block rounded px-3 py-1 font-mono text-xs text-text-muted">
              Incident ID: {error.digest}
            </p>
          )}
        </div>

        <div className="flex flex-col items-center justify-center gap-3 pt-2 sm:flex-row">
          <Button
            variant="primary"
            onClick={() => reset()}
            leftIcon={<RefreshCw className="h-4 w-4" />}
            className="w-full sm:w-auto"
          >
            Try Again
          </Button>

          <Button
            variant="outline"
            onClick={() => (window.location.href = "/dashboard")}
            leftIcon={<Home className="h-4 w-4" />}
            className="w-full sm:w-auto"
          >
            Go to Dashboard
          </Button>

          <a
            href={`mailto:support@inclusion-analytics.org?subject=Problem%20Report&body=Error%20Digest:%20${encodeURIComponent(
              error.digest || error.message || "Unknown"
            )}`}
            className="inline-flex min-h-[44px] items-center justify-center gap-2 rounded px-3 text-xs font-semibold text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
          >
            <Mail className="h-4 w-4" aria-hidden="true" />
            Report a problem
          </a>
        </div>
      </div>
    </div>
  );
}
