/**
 * TypeScript interfaces for Workforce Representation Scenario Simulation.
 * Aligned with docs/api-contract.md Section 11 and docs/simulator.md.
 */

export interface SimulationRequest {
  dataset_id?: string;
  dimension: "gender" | "ethnicity";
  focal_group: string;
  reference_group?: string;
  years: number;
  n_simulations?: number;
  seed?: number;
  promotion_gap_reduction_pct: number;
  attrition_delta_pct: number;
  target_hiring_pct?: number;
}

export interface LevelProjectionItem {
  level: string;
  focal_headcount_median: number | null;
  total_headcount_median: number | null;
  representation_median: number | null;
  suppressed: boolean;
}

export interface YearlyProjection {
  year: number;
  representation_median: number | null;
  representation_p10: number | null;
  representation_p90: number | null;
  focal_headcount_median: number | null;
  total_headcount_median: number | null;
  suppressed: boolean;
  levels: LevelProjectionItem[];
}

export interface ModelAssumptions {
  baseline_promotion_rates: Record<string, number>;
  scenario_promotion_rates: Record<string, number>;
  baseline_attrition_rates: Record<string, number>;
  scenario_attrition_rates: Record<string, number>;
  baseline_hiring_mix: Record<string, number>;
  scenario_hiring_mix: Record<string, number>;
  job_levels: string[];
  sample_sizes: Record<string, number>;
}

export interface NotModelledGroup {
  group: string;
  reason: string;
}

export interface SimulationResponse {
  status: "ok" | "gated" | "insufficient_data" | "error";
  dimension: string;
  focal_group: string;
  reference_group: string;
  years: number;
  n_simulations: number;
  seed: number;
  disclaimer: string;
  baseline: YearlyProjection[];
  scenario: YearlyProjection[];
  assumptions: ModelAssumptions;
  not_modelled: NotModelledGroup[];
}
