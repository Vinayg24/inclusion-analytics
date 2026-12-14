"use client";

import * as React from "react";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { ReportsManager } from "@/components/reports/reports-manager";

export default function ReportsPage() {
  return (
    <ProtectedRoute requiredRole="admin">
      <AppShell
        title="Inclusion Reports"
        breadcrumbs={[
          { label: "Home", href: "/dashboard" },
          { label: "Inclusion Reports" },
        ]}
      >
        <div className="space-y-6">
          <div className="space-y-1">
            <h1 className="text-xl font-extrabold text-text-main sm:text-2xl">
              Executive Inclusion Reports (PDF &amp; DOCX)
            </h1>
            <p className="text-xs text-text-muted">
              Compile on-demand or scheduled institutional equity briefings with automatic small-cell privacy protection, statistical uncertainty statements, and accessible visual charts.
            </p>
          </div>

          <ReportsManager />
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
