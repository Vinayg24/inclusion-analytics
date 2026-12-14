export type AlertSeverity = "action" | "watch" | "info";
export type AlertStatus = "open" | "acknowledged" | "resolved";

export type AlertType =
  | "promotion_gap"
  | "pay_gap"
  | "representation_low"
  | "attrition_concentration"
  | "attrition_spike"
  | "fairness_drift"
  | "data_quality";

export interface AlertScope {
  department?: string;
  dimension?: string;
  group_key?: string;
  job_level?: string;
  model?: string;
  attribute?: string;
  criterion?: string;
  field?: string;
  issue?: string;
  [key: string]: any;
}

export interface AlertEvent {
  id: string;
  alert_id: string;
  actor_id?: string;
  actor_email?: string;
  action: "created" | "escalated" | "acknowledged" | "resolved";
  note?: string;
  created_at: string;
}

export interface MetricSparklinePoint {
  date: string;
  value: number;
  label?: string;
}

export interface AlertItem {
  id: string;
  tenant_id: string;
  dataset_id: string;
  type: AlertType;
  severity: AlertSeverity;
  title: string;
  message: string;
  metric: string;
  scope: AlertScope;
  value?: number;
  threshold: number;
  status: AlertStatus;
  dedupe_key: string;
  first_seen_at: string;
  last_seen_at: string;
  created_at: string;
  drill_down_href?: string;
  rule_explanation?: string;
  events?: AlertEvent[];
  sparkline?: MetricSparklinePoint[];
}

export interface AlertListResponse {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  items: AlertItem[];
  suppressed_groups_note?: string;
}

export interface AlertSummaryResponse {
  total_open: number;
  by_severity: {
    action: number;
    watch: number;
    info: number;
  };
  by_status: {
    open: number;
    acknowledged: number;
    resolved: number;
  };
  resolved_this_month?: number;
  suppressed_groups_note?: string;
}

export interface AlertThresholdItem {
  id: string;
  alert_type: AlertType;
  threshold: number;
  severity: AlertSeverity;
  enabled: boolean;
  unit?: string;
  updated_by?: string;
  updated_at: string;
  min_val?: number;
  max_val?: number;
  step?: number;
}

export interface AlertThresholdsResponse {
  tenant_id: string;
  thresholds: AlertThresholdItem[];
}

export interface AlertPreviewItem {
  type: AlertType;
  severity: AlertSeverity;
  title: string;
  message: string;
  metric: string;
  scope: AlertScope;
  value?: number;
  threshold: number;
  drill_down_href?: string;
}

export interface AlertPreviewResponse {
  dataset_id?: string;
  total_would_trigger: number;
  suppressed_count: number;
  counts_by_type: Record<string, number>;
  preview_items: AlertPreviewItem[];
}

export interface AlertFilterParams {
  status?: AlertStatus;
  severity?: AlertSeverity;
  type?: AlertType | "all";
  department?: string;
  page?: number;
  page_size?: number;
  sort_by?: "severity" | "created_at" | "last_seen_at" | "value";
  sort_order?: "asc" | "desc";
}

