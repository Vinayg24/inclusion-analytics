/**
 * Types for Machine Learning Explainability & Turnover Risk Insights
 * Complies with docs/api-contract.md and WCAG Level AA visual rules.
 */

export type RiskBand = "Low" | "Medium" | "High";

export type WaterfallDirection = "base" | "increases_risk" | "decreases_risk" | "final";

export interface DepartmentRiskSummary {
  department: string;
  total_headcount: number | null;
  low_risk_count: number | null;
  medium_risk_count: number | null;
  high_risk_count: number | null;
  high_risk_percentage: number | null;
  suppressed: boolean;
  complementary_suppressed: boolean;
}

export interface RiskSummaryResponse {
  tenant_id: string;
  dataset_id: string;
  model_version: string;
  total_evaluated: number;
  suppressed_departments_count: number;
  departments: DepartmentRiskSummary[];
  state?: "ready" | "model_unavailable" | "empty" | "error";
}

export interface GlobalImportanceItem {
  feature: string;
  label: string;
  importance: number;
  direction_hint: string;
}

export interface GlobalImportanceResponse {
  model_name: string;
  model_version: string;
  items: GlobalImportanceItem[];
  disclaimer: string;
  state?: "ready" | "model_unavailable" | "empty" | "error";
}

export interface PredictionItem {
  employee_ref: string;
  department: string | null;
  job_level: string | null;
  risk_band: RiskBand | null;
  suppressed: boolean;
  created_at: string;
  top_factor_label?: string;
}

export interface PredictionsListResponse {
  dataset_id: string;
  model_version: string;
  total: number;
  page: number;
  page_size: number;
  items: PredictionItem[];
  state?: "ready" | "model_unavailable" | "empty" | "error";
}

export interface TopFactor {
  feature: string;
  label: string;
  shap_value: number;
  direction: "increases_risk" | "decreases_risk" | "base";
  plain_text: string;
}

export interface WaterfallStep {
  label: string;
  start: number;
  end: number;
  delta: number;
  direction: WaterfallDirection;
  feature?: string;
  plain_text?: string;
}

export interface DepartmentMedianComparison {
  feature: string;
  label: string;
  employee_value: string | number;
  department_median: string | number;
  unit: string;
  difference_note: string;
}

export interface ExplanationResponse {
  employee_ref: string;
  department?: string;
  job_level?: string;
  score: number;
  risk_band: RiskBand;
  model_name: string;
  model_version: string;
  base_value: number;
  top_factors: TopFactor[];
  waterfall: WaterfallStep[];
  plain_language_sentences: string[];
  disclaimer: string;
  scored_at?: string;
  comparisons?: DepartmentMedianComparison[];
  state?: "ready" | "model_unavailable" | "empty" | "error";
}

export interface RescoreResponse {
  status: string;
  tenant_id: string;
  dataset_id: string;
  model_version: string;
  predictions_count: number;
  explanations_count: number;
  duration_ms: number;
  message: string;
}
