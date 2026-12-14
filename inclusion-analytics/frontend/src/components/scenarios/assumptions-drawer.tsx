"use client";

import * as React from "react";
import { AlertCircle, BookOpen, Info, Shield, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ModelAssumptions, NotModelledGroup } from "@/types/simulation";

export interface AssumptionsDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  assumptions: ModelAssumptions;
  notModelled: NotModelledGroup[];
  focalGroup: string;
  referenceGroup: string;
}

export function AssumptionsDrawer({
  isOpen,
  onClose,
  assumptions,
  notModelled,
  focalGroup,
  referenceGroup,
}: AssumptionsDrawerProps) {
  if (!isOpen) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="assumptions-title"
      className="fixed inset-0 z-50 flex justify-end bg-black/50 backdrop-blur-xs transition-opacity"
    >
      <div className="relative flex h-full w-full max-w-lg flex-col overflow-y-auto bg-surface p-6 shadow-2xl border-l border-border animate-in slide-in-from-right duration-200">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-border pb-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-soft text-primary">
              <BookOpen className="h-4 w-4" aria-hidden="true" />
            </div>
            <div>
              <h2 id="assumptions-title" className="text-base font-bold text-text-main">
                Simulation Assumptions & Model
              </h2>
              <p className="text-xs text-text-muted">
                Transparent parameter estimates derived from institutional history
              </p>
            </div>
          </div>
          <Button
            variant="ghost"
            size="sm"
            onClick={onClose}
            className="h-8 w-8 rounded-lg p-0 text-text-muted hover:text-text-main"
            aria-label="Close assumptions drawer"
          >
            <X className="h-4 w-4" />
          </Button>
        </div>

        {/* Content Body */}
        <div className="mt-5 space-y-6 text-xs text-text-main">
          {/* Methodology Explainer */}
          <div className="rounded-xl border border-border bg-canvas p-4 space-y-2">
            <h3 className="font-bold flex items-center gap-1.5 text-text-main">
              <Info className="h-4 w-4 text-primary shrink-0" aria-hidden="true" />
              Markov Cohort Flow Formulation
            </h3>
            <p className="text-text-muted leading-relaxed">
              The model evaluates transition probabilities between ordered job levels ({assumptions.job_levels.join(" &rarr; ")}).
              Each year, departures are simulated using binomial attrition, eligible employees advance to the next rank using binomial promotion,
              and replacement hiring backfills vacancies.
            </p>
          </div>

          {/* Rate Estimates Table */}
          <div className="space-y-3">
            <h3 className="font-bold text-text-main">1. Estimated Baseline vs Scenario Annual Rates</h3>
            <div className="overflow-x-auto rounded-lg border border-border">
              <table className="w-full text-left border-collapse" aria-label="Transition rates by group">
                <thead>
                  <tr className="border-b border-border bg-canvas text-[11px] font-semibold text-text-muted">
                    <th scope="col" className="p-2.5">Metric & Demographic Group</th>
                    <th scope="col" className="p-2.5">Sample (N)</th>
                    <th scope="col" className="p-2.5">Baseline Rate</th>
                    <th scope="col" className="p-2.5 text-primary">Scenario Rate</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border text-[11px]">
                  <tr>
                    <td className="p-2.5 font-medium">{focalGroup} Promotion Rate</td>
                    <td className="p-2.5 text-text-muted">{assumptions.sample_sizes[focalGroup] || "—"}</td>
                    <td className="p-2.5">{((assumptions.baseline_promotion_rates[focalGroup] || 0) * 100).toFixed(1)}%</td>
                    <td className="p-2.5 font-bold text-primary">{((assumptions.scenario_promotion_rates[focalGroup] || 0) * 100).toFixed(1)}%</td>
                  </tr>
                  <tr>
                    <td className="p-2.5 font-medium">{referenceGroup} Promotion Rate</td>
                    <td className="p-2.5 text-text-muted">{assumptions.sample_sizes[referenceGroup] || "—"}</td>
                    <td className="p-2.5">{((assumptions.baseline_promotion_rates[referenceGroup] || 0) * 100).toFixed(1)}%</td>
                    <td className="p-2.5">{((assumptions.scenario_promotion_rates[referenceGroup] || 0) * 100).toFixed(1)}%</td>
                  </tr>
                  <tr>
                    <td className="p-2.5 font-medium">{focalGroup} Attrition Rate</td>
                    <td className="p-2.5 text-text-muted">{assumptions.sample_sizes[focalGroup] || "—"}</td>
                    <td className="p-2.5">{((assumptions.baseline_attrition_rates[focalGroup] || 0) * 100).toFixed(1)}%</td>
                    <td className="p-2.5 font-bold text-primary">{((assumptions.scenario_attrition_rates[focalGroup] || 0) * 100).toFixed(1)}%</td>
                  </tr>
                  <tr>
                    <td className="p-2.5 font-medium">{referenceGroup} Attrition Rate</td>
                    <td className="p-2.5 text-text-muted">{assumptions.sample_sizes[referenceGroup] || "—"}</td>
                    <td className="p-2.5">{((assumptions.baseline_attrition_rates[referenceGroup] || 0) * 100).toFixed(1)}%</td>
                    <td className="p-2.5">{((assumptions.scenario_attrition_rates[referenceGroup] || 0) * 100).toFixed(1)}%</td>
                  </tr>
                  <tr>
                    <td className="p-2.5 font-medium">{focalGroup} Hiring Share</td>
                    <td className="p-2.5 text-text-muted">—</td>
                    <td className="p-2.5">{((assumptions.baseline_hiring_mix[focalGroup] || 0) * 100).toFixed(1)}%</td>
                    <td className="p-2.5 font-bold text-primary">{((assumptions.scenario_hiring_mix[focalGroup] || 0) * 100).toFixed(1)}%</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          {/* Privacy Exclusions (Not Modelled) */}
          <div className="space-y-3">
            <h3 className="font-bold text-text-main flex items-center gap-1.5">
              <Shield className="h-4 w-4 text-warning shrink-0" aria-hidden="true" />
              2. Privacy Suppression Exclusions (Not Modelled)
            </h3>
            {notModelled.length === 0 ? (
              <p className="text-xs text-text-muted">
                All demographic groups in the selected dimension met the minimum statistical threshold (k &ge; 5).
              </p>
            ) : (
              <div className="space-y-2">
                {notModelled.map((item, idx) => (
                  <div key={idx} className="rounded-lg border border-warning/30 bg-warning-soft/20 p-3">
                    <div className="flex items-center gap-1.5 font-semibold text-text-main">
                      <AlertCircle className="h-3.5 w-3.5 text-warning" />
                      <span>{item.group}</span>
                    </div>
                    <p className="mt-1 text-[11px] text-text-muted leading-relaxed">{item.reason}</p>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Model Limits & Non-Forecast Declarations */}
          <div className="rounded-xl border border-border p-4 space-y-2 text-text-muted bg-surface">
            <h4 className="font-bold text-text-main">What this simulator is NOT:</h4>
            <ul className="list-disc pl-4 space-y-1 text-[11px]">
              <li>Not an econometric forecast or legal certainty.</li>
              <li>Not an individual employee performance or retention predictor.</li>
              <li>Assumes fixed macro economic and turnover stability over the projection window.</li>
            </ul>
          </div>
        </div>

        {/* Footer */}
        <div className="mt-auto border-t border-border pt-4">
          <Button onClick={onClose} className="w-full">
            Done
          </Button>
        </div>
      </div>
    </div>
  );
}
