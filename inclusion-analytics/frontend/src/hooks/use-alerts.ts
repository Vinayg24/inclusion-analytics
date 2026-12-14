import * as React from "react";
import { apiClient } from "@/lib/apiClient";
import { useToast } from "@/hooks/use-toast";
import {
  AlertFilterParams,
  AlertItem,
  AlertListResponse,
  AlertPreviewResponse,
  AlertSummaryResponse,
  AlertThresholdItem,
  AlertThresholdsResponse,
} from "@/types/alerts";

/**
 * Hook for live Alert Summary and unread navigation badge.
 * Automatically refreshes on window focus and every 60 seconds.
 */
export function useAlertsSummary() {
  const [summary, setSummary] = React.useState<AlertSummaryResponse | null>(null);
  const [isLoading, setIsLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const fetchSummary = React.useCallback(async () => {
    try {
      const data = await apiClient<AlertSummaryResponse>("/api/alerts/summary");
      setSummary(data);
      setError(null);
    } catch (err: any) {
      setError(err?.message || "Failed to load alerts summary");
    } finally {
      setIsLoading(false);
    }
  }, []);

  React.useEffect(() => {
    fetchSummary();

    // Refresh on focus
    const handleFocus = () => {
      fetchSummary();
    };
    window.addEventListener("focus", handleFocus);

    // Refresh every 60 seconds
    const interval = setInterval(() => {
      fetchSummary();
    }, 60000);

    return () => {
      window.removeEventListener("focus", handleFocus);
      clearInterval(interval);
    };
  }, [fetchSummary]);

  return { summary, isLoading, error, refetch: fetchSummary };
}

/**
 * Hook for paginated and filtered Alert List.
 */
export function useAlertsList(params: AlertFilterParams = {}) {
  const [data, setData] = React.useState<AlertListResponse | null>(null);
  const [isLoading, setIsLoading] = React.useState(true);
  const [isFetching, setIsFetching] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const queryKey = JSON.stringify(params);

  const fetchList = React.useCallback(async () => {
    setIsFetching(true);
    try {
      const sp = new URLSearchParams();
      if (params.status && params.status !== ("all" as any)) sp.set("status", params.status);
      if (params.severity && params.severity !== ("all" as any))
        sp.set("severity", params.severity);
      if (params.type && params.type !== "all") sp.set("type", params.type);
      if (params.department && params.department !== "all") sp.set("department", params.department);
      if (params.page) sp.set("page", params.page.toString());
      if (params.page_size) sp.set("page_size", params.page_size.toString());
      if (params.sort_by) sp.set("sort_by", params.sort_by);
      if (params.sort_order) sp.set("sort_order", params.sort_order);

      const qs = sp.toString();
      const res = await apiClient<AlertListResponse>(`/api/alerts${qs ? `?${qs}` : ""}`);
      setData(res);
      setError(null);
    } catch (err: any) {
      setError(err?.message || "Failed to load alerts");
    } finally {
      setIsLoading(false);
      setIsFetching(false);
    }
  }, [
    params.status,
    params.severity,
    params.type,
    params.department,
    params.page,
    params.page_size,
    params.sort_by,
    params.sort_order,
  ]);

  React.useEffect(() => {
    fetchList();
  }, [fetchList]);

  return { data, isLoading, isFetching, error, refetch: fetchList };
}

/**
 * Hook for Alert Detail with Optimistic Acknowledge & Resolve actions.
 */
export function useAlertDetail(alertId: string | null) {
  const [alert, setAlert] = React.useState<AlertItem | null>(null);
  const [isLoading, setIsLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const { toast } = useToast();

  const fetchAlert = React.useCallback(async () => {
    if (!alertId) return;
    setIsLoading(true);
    try {
      const data = await apiClient<AlertItem>(`/api/alerts/${encodeURIComponent(alertId)}`);
      setAlert(data);
      setError(null);
    } catch (err: any) {
      setError(err?.message || "Alert not found");
    } finally {
      setIsLoading(false);
    }
  }, [alertId]);

  React.useEffect(() => {
    if (alertId) {
      fetchAlert();
    } else {
      setAlert(null);
    }
  }, [alertId, fetchAlert]);

  // Optimistic Acknowledge
  const acknowledgeAlert = async (note?: string) => {
    if (!alert) return;
    const previous = { ...alert };

    // Optimistic update
    setAlert((prev) =>
      prev
        ? {
            ...prev,
            status: "acknowledged",
            events: [
              ...(prev.events || []),
              {
                id: `temp-${Date.now()}`,
                alert_id: prev.id,
                action: "acknowledged",
                actor_email: "You",
                note: note || "Alert acknowledged",
                created_at: new Date().toISOString(),
              },
            ],
          }
        : null
    );

    try {
      await apiClient(`/api/alerts/${encodeURIComponent(alert.id)}/acknowledge`, {
        method: "POST",
        body: JSON.stringify({ note }),
      });
      toast({
        title: "Alert Acknowledged",
        message: "The alert has been marked as acknowledged.",
        type: "success",
      });
    } catch (err: any) {
      // Rollback using functional updater
      setAlert((current) =>
        current ? { ...current, status: previous.status, events: previous.events } : null
      );
      toast({
        title: "Action Failed",
        message: err?.message || "Could not acknowledge alert. Reverted changes.",
        type: "danger",
      });
      throw err;
    }
  };

  // Optimistic Resolve
  const resolveAlert = async (note?: string) => {
    if (!alert) return;
    const previous = { ...alert };

    // Optimistic update
    setAlert((prev) =>
      prev
        ? {
            ...prev,
            status: "resolved",
            events: [
              ...(prev.events || []),
              {
                id: `temp-${Date.now()}`,
                alert_id: prev.id,
                action: "resolved",
                actor_email: "You",
                note: note || "Alert resolved",
                created_at: new Date().toISOString(),
              },
            ],
          }
        : null
    );

    try {
      await apiClient(`/api/alerts/${encodeURIComponent(alert.id)}/resolve`, {
        method: "POST",
        body: JSON.stringify({ note }),
      });
      toast({
        title: "Alert Resolved",
        message: "The alert has been successfully closed.",
        type: "success",
      });
    } catch (err: any) {
      // Rollback using functional updater
      setAlert((current) =>
        current ? { ...current, status: previous.status, events: previous.events } : null
      );
      toast({
        title: "Action Failed",
        message: err?.message || "Could not resolve alert. Reverted changes.",
        type: "danger",
      });
      throw err;
    }
  };

  return { alert, isLoading, error, refetch: fetchAlert, acknowledgeAlert, resolveAlert };
}

/**
 * Hook for Admin Alert Threshold Configuration with Live Dry-Run Preview.
 */
export function useAlertThresholds() {
  const [thresholds, setThresholds] = React.useState<AlertThresholdItem[]>([]);
  const [isLoading, setIsLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const { toast } = useToast();

  const fetchThresholds = React.useCallback(async () => {
    setIsLoading(true);
    try {
      const data = await apiClient<AlertThresholdsResponse>("/api/alerts/thresholds");
      setThresholds(data.thresholds || []);
      setError(null);
    } catch (err: any) {
      setError(err?.message || "Failed to load thresholds");
    } finally {
      setIsLoading(false);
    }
  }, []);

  React.useEffect(() => {
    fetchThresholds();
  }, [fetchThresholds]);

  const updateThresholds = React.useCallback(
    async (
      updates: Array<{ alert_type: string; threshold: number; severity: string; enabled: boolean }>
    ) => {
      try {
        const res = await apiClient<AlertThresholdsResponse>("/api/alerts/thresholds", {
          method: "PUT",
          body: JSON.stringify({ thresholds: updates }),
        });
        setThresholds(res.thresholds || []);
        toast({
          title: "Settings Saved",
          message: "Alert thresholds updated. Changes are recorded in the audit log.",
          type: "success",
        });
        return res;
      } catch (err: any) {
        toast({
          title: "Save Failed",
          message: err?.message || "Could not update thresholds.",
          type: "danger",
        });
        throw err;
      }
    },
    [toast]
  );

  const previewDryRun = React.useCallback(
    async (
      alertType?: string,
      threshold?: number,
      enabled?: boolean
    ): Promise<AlertPreviewResponse> => {
      const sp = new URLSearchParams();
      if (alertType) sp.set("alert_type", alertType);
      if (threshold !== undefined) sp.set("threshold", threshold.toString());
      if (enabled !== undefined) sp.set("enabled", enabled.toString());
      const qs = sp.toString();
      return apiClient<AlertPreviewResponse>(`/api/alerts/preview${qs ? `?${qs}` : ""}`);
    },
    []
  );

  return {
    thresholds,
    isLoading,
    error,
    refetch: fetchThresholds,
    updateThresholds,
    previewDryRun,
  };
}
