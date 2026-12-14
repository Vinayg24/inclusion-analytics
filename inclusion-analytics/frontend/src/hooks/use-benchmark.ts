import * as React from "react";
import { BenchmarkCompareResponse } from "@/types/benchmark";

export function useBenchmarkCompare() {
  const [comparison, setComparison] = React.useState<BenchmarkCompareResponse | null>(null);
  const [isLoading, setIsLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const fetchComparison = React.useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await fetch("/api/benchmarks/compare?measure=median");
      if (res.ok) {
        const data: BenchmarkCompareResponse = await res.json();
        setComparison(data);
      } else {
        setError(`Failed to fetch comparison (HTTP ${res.status})`);
      }
    } catch (err: any) {
      setError(err?.message || "Failed to load benchmark comparison");
    } finally {
      setIsLoading(false);
    }
  }, []);

  React.useEffect(() => {
    fetchComparison();
  }, [fetchComparison]);

  return { comparison, isLoading, error, refetch: fetchComparison };
}

