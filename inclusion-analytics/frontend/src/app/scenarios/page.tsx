"use client";

import * as React from "react";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { ScenarioSimulator } from "@/components/scenarios/scenario-simulator";

export default function ScenariosPage() {
  return (
    <ProtectedRoute>
      <AppShell
        title="Scenario Simulator"
        breadcrumbs={[
          { label: "Home", href: "/dashboard" },
          { label: "Scenario Simulator" },
        ]}
      >
        <div className="space-y-6">
          <div className="space-y-1">
            <h1 className="text-xl font-extrabold text-text-main sm:text-2xl">
              Workforce Representation Scenario Simulator
            </h1>
            <p className="text-xs text-text-muted">
              Project multi-year representation across job levels under adjustable promotion, attrition, and hiring assumptions with Monte Carlo uncertainty bands.
            </p>
          </div>

          <ScenarioSimulator />
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
