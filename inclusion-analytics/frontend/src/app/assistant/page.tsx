"use client";

import * as React from "react";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { AssistantPanel } from "@/components/assistant/assistant-panel";

export default function AssistantPage() {
  return (
    <ProtectedRoute>
      <AppShell
        title="Metrics Assistant"
        breadcrumbs={[
          { label: "Home", href: "/dashboard" },
          { label: "Metrics Assistant" },
        ]}
      >
        <div className="mx-auto max-w-4xl space-y-6">
          <AssistantPanel />
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
