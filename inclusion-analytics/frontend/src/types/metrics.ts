/**
 * Metrics TypeScript Definitions for Inclusion Analytics.
 * Aligned with docs/api-contract.md and docs/metrics-definitions.md.
 */

export type MetricType = "representation" | "promotion_gap" | "pay_gap" | "attrition";

export type MetricStatus = "on_track" | "watch" | "action_needed" | "suppressed";

export interface MetricKpi {
  id: MetricType;
  title: string;
  tooltipDefinition: string;
  value: string;
  rawValue: number | null;
  unit?: string;
  deltaLabel: string;
  deltaDirection: "positive" | "negative" | "neutral";
  status: MetricStatus;
  statusLabel: string;
  sparkline: number[];
  isSuppressed?: boolean;
  ci_low?: number | null;
  ci_high?: number | null;
  significance?: "clear" | "unclear" | "insufficient_data" | "suppressed" | null;
  adjusted_significance?: "adjusted_clear" | "unclear" | "insufficient_data" | "suppressed" | null;
}

export interface MetricsSummaryResponse {
  tenant_name: string;
  as_of_date: string;
  total_headcount: number;
  suppressed_count: number;
  unresolved_gaps_count: number;
  top_insight: {
    headline: string;
    supporting_text: string;
    drill_down_href: string;
    severity: MetricStatus;
  };
  metrics: {
    representation: MetricKpi;
    promotion_gap: MetricKpi;
    pay_gap: MetricKpi;
    attrition: MetricKpi;
  };
}

export interface TrendDataPoint {
  period: string; // e.g. "Q1 2023", "Q2 2023"
  [groupKey: string]: number | string | boolean | null;
}

export interface TrendSeriesConfig {
  key: string;
  label: string;
  color: string;
  strokeDash?: string;
  markerShape: "circle" | "square" | "triangle" | "diamond";
}

export interface MetricsTrendResponse {
  metric: MetricType;
  unit: string;
  parity_benchmark: number;
  parity_label: string;
  series: TrendSeriesConfig[];
  data: TrendDataPoint[];
}

export interface MetricInsight {
  id: string;
  severity: "action_needed" | "watch" | "on_track";
  title: string;
  description: string;
  department?: string;
  metric: MetricType;
  metricLabel: string;
  drillDownHref: string;
  computedAt: string;
}

export interface MetricsInsightsResponse {
  items: MetricInsight[];
  total: number;
}

export interface HeatmapCell {
  id: string;
  department: string;
  group: string;
  value: number | null;
  formattedValue: string;
  isSuppressed: boolean;
  headcount: number;
  status: MetricStatus;
  unit?: string;
  ci_low?: number | null;
  ci_high?: number | null;
  significance?: "clear" | "unclear" | "insufficient_data" | "suppressed" | null;
  adjusted_significance?: "adjusted_clear" | "unclear" | "insufficient_data" | "suppressed" | null;
}

export interface HeatmapRow {
  department: string;
  cells: HeatmapCell[];
}

// ── Pay Gap Oaxaca-Blinder Decomposition Types ──────────────────────────────

export interface DecompositionFactorItem {
  factor_group: string;
  variables: string[];
  log_diff: number;
  percent_of_gap: number;
  ci_low?: number | null;
  ci_high?: number | null;
}

export interface DecompositionExplainedSummary {
  log_diff: number;
  percent_of_gap: number;
  ci_low?: number | null;
  ci_high?: number | null;
  factors: DecompositionFactorItem[];
}

export interface DecompositionUnexplainedSummary {
  log_diff: number;
  percent_of_gap: number;
  ci_low?: number | null;
  ci_high?: number | null;
}

export interface PayGapDecompositionResponse {
  status: "available" | "insufficient_data" | "suppressed";
  dataset_id?: string;
  dimension?: string;
  focal_group?: string;
  reference_group?: string;
  sample_sizes: {
    focal_count: number;
    reference_count: number;
  };
  decomposition_variant?: string;
  currency?: string;
  total_gap_log?: number;
  total_gap_percent?: number;
  ci_low?: number | null;
  ci_high?: number | null;
  explained?: DecompositionExplainedSummary;
  unexplained?: DecompositionUnexplainedSummary;
  summary_sentence?: string;
  limitation_disclaimer: string;
  covariates_used?: string[];
  protected_attributes_excluded?: string[];
  model_diagnostics?: {
    r_squared_focal?: number;
    r_squared_reference?: number;
    n_boot?: number;
    seed?: number;
  };
  message?: string;
}


export interface MetricsHeatmapResponse {
  metric: MetricType;
  unit: string;
  groups: string[];
  rows: HeatmapRow[];
}

export interface CompositionSegment {
  id: string;
  label: string;
  headcount: number;
  percentage: number;
  color: string;
  isSuppressed: boolean;
}

export interface MetricsCompositionResponse {
  dimension: "gender" | "ethnicity";
  total_headcount: number;
  segments: CompositionSegment[];
}

export interface DepartmentSummaryItem {
  id: string;
  department: string;
  headcount: number;
  womenPercentage: number | null;
  womenSuppressed: boolean;
  urgPercentage: number | null;
  urgSuppressed: boolean;
  payRatio: number | null;
  payRatioSuppressed: boolean;
  status: MetricStatus;
  statusLabel: string;
}

export interface MetricsFilterParams {
  department?: string;
  dimension?: string;
  dateRange?: string;
}
