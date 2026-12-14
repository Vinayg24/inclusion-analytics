import { MetricStatus, MetricType } from "./metrics";

export type MetricParam = "representation" | "promotion-gap" | "pay-gap" | "attrition";

export interface MetricDefinitionConfig {
  id: MetricParam;
  metricType: MetricType;
  title: string;
  shortTitle: string;
  unit: string;
  parityBenchmark: number;
  parityLabel: string;
  summarySentence: string;
  definition: string;
  interpretation: {
    parity: string;
    favorable: string;
    unfavorable: string;
  };
  workedExample: {
    context: string;
    cohortA: string;
    cohortB: string;
    calculation: string;
    result: string;
    interpretation: string;
  };
}

export interface DrilldownFilterState {
  departments: string[];
  dimension: "gender" | "ethnicity" | "intersectional";
  jobLevel: string;
  dateRange: string;
  sortBy: string;
  sortOrder: "asc" | "desc";
  page: number;
  pageSize: number;
  searchQuery?: string;
}

export interface DrilldownSummaryStats {
  widestGap: {
    title: string;
    department: string;
    group: string;
    value: string;
    sentence: string;
  };
  mostImproved: {
    title: string;
    department: string;
    group: string;
    value: string;
    sentence: string;
  };
  privacySuppressed: {
    title: string;
    count: number;
    sentence: string;
  };
}

export interface BreakdownTableRow {
  id: string;
  department: string;
  group: string;
  dimension: "gender" | "ethnicity" | "intersectional";
  jobLevel?: string;
  headcount: number;
  isSuppressed: boolean;
  value: number | null;
  formattedValue: string;
  referenceValue: number | null;
  formattedReference: string;
  difference: number | null;
  formattedDifference: string;
  status: MetricStatus;
  statusLabel: string;
  sparkline: number[];
  institutionAvg: number;
  ci_low?: number | null;
  ci_high?: number | null;
  significance?: "clear" | "unclear" | "insufficient_data" | "suppressed" | null;
  adjusted_significance?: "adjusted_clear" | "unclear" | "insufficient_data" | "suppressed" | null;
}

export interface CompareEntity {
  id: string;
  name: string;
  type: "department" | "group";
  value: number | null;
  formattedValue: string;
  headcount: number;
  isSuppressed: boolean;
  status: MetricStatus;
}
