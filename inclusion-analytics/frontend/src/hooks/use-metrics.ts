"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/apiClient";
import {
  MetricType,
  MetricsCompositionResponse,
  MetricsFilterParams,
  MetricsHeatmapResponse,
  MetricsInsightsResponse,
  MetricsSummaryResponse,
  MetricsTrendResponse,
} from "@/types/metrics";
import {
  FIXTURE_METRICS_SUMMARY,
  FIXTURE_METRICS_INSIGHTS,
  FIXTURE_METRICS_TRENDS,
  FIXTURE_METRICS_HEATMAP,
  FIXTURE_METRICS_COMPOSITION,
} from "@/mocks/fixtures";

/**
 * React Query Hooks for Inclusion Metrics
 */

export function useMetricsSummary() {
  return useQuery<MetricsSummaryResponse>({
    queryKey: ["metrics", "summary"],
    queryFn: async () => {
      try {
        return await apiClient<MetricsSummaryResponse>("/api/metrics/summary");
      } catch {
        return FIXTURE_METRICS_SUMMARY;
      }
    },
    staleTime: 60 * 1000,
  });
}

export function useMetricsTrend(metric: MetricType, filters?: MetricsFilterParams) {
  return useQuery<MetricsTrendResponse>({
    queryKey: ["metrics", "trend", metric, filters],
    queryFn: async () => {
      try {
        return await apiClient<MetricsTrendResponse>("/api/metrics/trend", {
          params: {
            metric,
            department: filters?.department,
            dimension: filters?.dimension,
            dateRange: filters?.dateRange,
          },
        });
      } catch {
        return FIXTURE_METRICS_TRENDS[metric] || FIXTURE_METRICS_TRENDS.representation;
      }
    },
    staleTime: 60 * 1000,
  });
}

export function useMetricsInsights() {
  return useQuery<MetricsInsightsResponse>({
    queryKey: ["metrics", "insights"],
    queryFn: async () => {
      try {
        return await apiClient<MetricsInsightsResponse>("/api/metrics/insights");
      } catch {
        return FIXTURE_METRICS_INSIGHTS;
      }
    },
    staleTime: 60 * 1000,
  });
}

export function useMetricsHeatmap(filters?: MetricsFilterParams) {
  return useQuery<MetricsHeatmapResponse>({
    queryKey: ["metrics", "heatmap", filters],
    queryFn: async () => {
      try {
        return await apiClient<MetricsHeatmapResponse>("/api/metrics/heatmap", {
          params: {
            department: filters?.department,
            dimension: filters?.dimension,
            dateRange: filters?.dateRange,
          },
        });
      } catch {
        return FIXTURE_METRICS_HEATMAP;
      }
    },
    staleTime: 60 * 1000,
  });
}

export function useMetricsComposition(dimension: "gender" | "ethnicity" = "gender") {
  return useQuery<MetricsCompositionResponse>({
    queryKey: ["metrics", "composition", dimension],
    queryFn: async () => {
      try {
        return await apiClient<MetricsCompositionResponse>("/api/metrics/composition", {
          params: { dimension },
        });
      } catch {
        return FIXTURE_METRICS_COMPOSITION;
      }
    },
    staleTime: 60 * 1000,
  });
}
