export interface BenchmarkPercentiles {
  p10: number;
  p25: number;
  p50: number;
  p75: number;
  p90: number;
}

export interface BenchmarkQuartilesAvg {
  lower_female: number | null;
  lower_middle_female: number | null;
  upper_middle_female: number | null;
  top_female: number | null;
}

export interface BenchmarkSource {
  name: string;
  licence: string;
  attribution: string;
  url: string;
}

export interface BenchmarkDistributionResponse {
  status: "ok" | "insufficient_data";
  year: number;
  measure: "median" | "mean";
  sector: string | null;
  size_band: string | null;
  n_employers: number;
  percentiles: BenchmarkPercentiles | null;
  quartiles_avg: BenchmarkQuartilesAvg | null;
  message?: string | null;
  source: BenchmarkSource;
}

export interface BenchmarkCompareResponse {
  tenant_status: "available" | "suppressed" | "unavailable";
  tenant_pay_gap: number | null;
  measure: "median" | "mean";
  benchmark_status: "ok" | "insufficient_data";
  benchmark_percentiles: BenchmarkPercentiles | null;
  benchmark_n_employers: number;
  percentile_band:
    | "below_p10"
    | "p10_to_p25"
    | "p25_to_p50"
    | "p50_to_p75"
    | "p75_to_p90"
    | "above_p90"
    | "suppressed"
    | "insufficient_data"
    | "unavailable";
  comparability: string[];
  tenant_provenance: "tenant_internal" | "public_survey";
  source: BenchmarkSource;
}

export interface BenchmarkMetaResponse {
  years: number[];
  default_year: number;
  sectors: string[];
  size_bands: string[];
  total_records: number;
  licence: string;
  attribution: string;
}

