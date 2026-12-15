"use client";

import * as React from "react";
import { useRouter, useSearchParams, usePathname } from "next/navigation";
import {
  AlertCircle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  Download,
  Eye,
  EyeOff,
  Filter,
  Info,
  Lock,
  Search,
  Shield,
  ShieldAlert,
  X,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Spinner } from "@/components/ui/spinner";
import { AuditLogItem } from "@/mocks/audit-fixtures";

interface AuditLogResponse {
  items: AuditLogItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

function formatRelativeTime(dateString: string): string {
  try {
    const now = new Date();
    const past = new Date(dateString);
    const diffMs = now.getTime() - past.getTime();
    const diffSec = Math.floor(diffMs / 1000);
    const diffMin = Math.floor(diffSec / 60);
    const diffHour = Math.floor(diffMin / 60);
    const diffDay = Math.floor(diffHour / 24);

    if (diffSec < 60) return "just now";
    if (diffMin < 60) return `${diffMin}m ago`;
    if (diffHour < 24) return `${diffHour}h ago`;
    if (diffDay < 7) return `${diffDay}d ago`;
    return past.toLocaleDateString("en-US", { month: "short", day: "numeric" });
  } catch {
    return dateString;
  }
}

function formatActionLabel(action: string): string {
  return action
    .replace(/_/g, " ")
    .toLowerCase()
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

function AuditLogContent() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  // URL state
  const pageParam = parseInt(searchParams.get("page") || "1", 10);
  const actionParam = searchParams.get("action") || "all";
  const outcomeParam = searchParams.get("outcome") || "all";
  const searchParam = searchParams.get("search") || "";
  const userParam = searchParams.get("user") || "";

  // Local component state
  const [data, setData] = React.useState<AuditLogResponse | null>(null);
  const [isLoading, setIsLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  // Selected event for detail panel
  const [selectedEvent, setSelectedEvent] = React.useState<AuditLogItem | null>(null);
  const [revealedIps, setRevealedIps] = React.useState<Record<string, string>>({});
  const [isRevealing, setIsRevealing] = React.useState<Record<string, boolean>>({});

  // Export confirmation modal state
  const [showExportModal, setShowExportModal] = React.useState(false);
  const [isExporting, setIsExporting] = React.useState(false);

  // Focus trap ref
  const detailPanelRef = React.useRef<HTMLDivElement>(null);
  const closeButtonRef = React.useRef<HTMLButtonElement>(null);

  // Fetch audit logs
  const fetchLogs = React.useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      params.set("page", String(pageParam));
      params.set("page_size", "20");
      if (actionParam !== "all") params.set("action", actionParam);
      if (outcomeParam !== "all") params.set("outcome", outcomeParam);
      if (searchParam) params.set("search", searchParam);
      if (userParam) params.set("user", userParam);

      const res = await fetch(`/api/audit-log?${params.toString()}`);
      if (!res.ok) {
        throw new Error(`Failed to load audit logs: ${res.statusText}`);
      }
      const json: AuditLogResponse = await res.json();
      setData(json);
    } catch (err) {
      setError(err instanceof Error ? err.message : "An unexpected error occurred");
    } finally {
      setIsLoading(false);
    }
  }, [pageParam, actionParam, outcomeParam, searchParam, userParam]);

  React.useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  // URL sync helpers
  const updateQuery = (key: string, value: string) => {
    const next = new URLSearchParams(searchParams.toString());
    if (value && value !== "all") {
      next.set(key, value);
    } else {
      next.delete(key);
    }
    next.set("page", "1"); // Reset to page 1 on filter change
    router.push(`${pathname}?${next.toString()}`);
  };

  const removeFilter = (key: string) => {
    const next = new URLSearchParams(searchParams.toString());
    next.delete(key);
    next.set("page", "1");
    router.push(`${pathname}?${next.toString()}`);
  };

  const clearAllFilters = () => {
    router.push(pathname);
  };

  // IP Reveal Handler
  const handleRevealIp = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (revealedIps[id]) return;

    setIsRevealing((prev) => ({ ...prev, [id]: true }));
    try {
      const res = await fetch(`/api/audit-log/${id}/reveal-ip`, { method: "POST" });
      if (!res.ok) throw new Error("Failed to unmask IP");
      const json = await res.json();
      setRevealedIps((prev) => ({ ...prev, [id]: json.ip_address }));
    } catch (err) {
      alert("Failed to reveal unmasked IP address");
    } finally {
      setIsRevealing((prev) => ({ ...prev, [id]: false }));
    }
  };

  // Export CSV Handler
  const handleConfirmExport = async () => {
    setIsExporting(true);
    try {
      const params = new URLSearchParams(searchParams.toString());
      const res = await fetch(`/api/audit-log/export?${params.toString()}`);
      if (!res.ok) throw new Error("Export request failed");
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `audit_log_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setShowExportModal(false);
    } catch (err) {
      alert("Error exporting CSV: " + (err instanceof Error ? err.message : String(err)));
    } finally {
      setIsExporting(false);
    }
  };

  // ESC key handler for detail panel
  React.useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (selectedEvent) {
          setSelectedEvent(null);
        } else if (showExportModal) {
          setShowExportModal(false);
        }
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [selectedEvent, showExportModal]);

  // Focus trap for detail panel
  React.useEffect(() => {
    if (selectedEvent && closeButtonRef.current) {
      closeButtonRef.current.focus();
    }
  }, [selectedEvent]);

  return (
    <ProtectedRoute requiredRole="admin">
      <AppShell
        title="Audit Log"
        breadcrumbs={[{ label: "Home", href: "/dashboard" }, { label: "Governance" }, { label: "Audit Log" }]}
      >
        <div className="mx-auto flex max-w-7xl flex-col gap-6 p-4 sm:p-6 lg:p-8">
          {/* Header */}
          <div className="flex flex-col justify-between gap-4 rounded-xl border border-border bg-surface p-6 shadow-sm md:flex-row md:items-center">
            <div className="flex flex-col gap-1">
              <div className="flex items-center gap-2">
                <Shield className="h-6 w-6 text-primary" aria-hidden="true" />
                <h1 className="text-2xl font-bold tracking-tight text-text-main">Audit Log</h1>
                <Badge variant="default" className="border-primary/30 text-xs text-primary">
                  Append-Only
                </Badge>
              </div>
              <p className="text-sm text-text-muted">
                Immutable record of every administrative action, data access, ML view, and export event.
              </p>
            </div>
            <div className="flex items-center gap-3">
              <Button
                variant="outline"
                className="flex items-center gap-2 min-h-[44px]"
                onClick={() => setShowExportModal(true)}
              >
                <Download className="h-4 w-4" aria-hidden="true" />
                <span>Export CSV</span>
              </Button>
            </div>
          </div>

          {/* Filter Bar */}
          <div className="flex flex-col gap-3 rounded-xl border border-border bg-surface p-4 shadow-sm">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-4 lg:grid-cols-5">
              {/* Search */}
              <div className="relative">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-text-muted" aria-hidden="true" />
                <input
                  type="text"
                  placeholder="Search action or resource..."
                  value={searchParam}
                  onChange={(e) => updateQuery("search", e.target.value)}
                  className="w-full rounded-md border border-border bg-surface-alt py-2 pl-9 pr-3 text-sm text-text-main placeholder-text-muted focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary min-h-[44px]"
                  aria-label="Search action or resource"
                />
              </div>

              {/* Action Filter */}
              <div>
                <select
                  value={actionParam}
                  onChange={(e) => updateQuery("action", e.target.value)}
                  className="w-full rounded-md border border-border bg-surface-alt px-3 py-2 text-sm text-text-main focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary min-h-[44px]"
                  aria-label="Filter by action"
                >
                  <option value="all">All Actions</option>
                  <option value="USER_LOGIN">User Login</option>
                  <option value="USER_LOGIN_FAILED">Login Failed</option>
                  <option value="USER_LOGOUT">User Logout</option>
                  <option value="USER_INVITE">User Invite</option>
                  <option value="DATASET_UPLOAD">Dataset Upload</option>
                  <option value="METRICS_SUMMARY">Metrics Summary</option>
                  <option value="ML_EXPLANATION_VIEWED">ML Explanation Viewed</option>
                  <option value="ALERT_ACKNOWLEDGED">Alert Acknowledged</option>
                  <option value="ALERT_RESOLVED">Alert Resolved</option>
                  <option value="EXPORT_METRICS">Export Metrics</option>
                  <option value="EXPORT_ALERTS">Export Alerts</option>
                  <option value="AUDIT_LOG_VIEWED">Audit Log Viewed</option>
                  <option value="AUDIT_LOG_IP_REVEALED">IP Revealed</option>
                </select>
              </div>

              {/* Outcome Filter */}
              <div>
                <select
                  value={outcomeParam}
                  onChange={(e) => updateQuery("outcome", e.target.value)}
                  className="w-full rounded-md border border-border bg-surface-alt px-3 py-2 text-sm text-text-main focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary min-h-[44px]"
                  aria-label="Filter by outcome"
                >
                  <option value="all">All Outcomes</option>
                  <option value="success">Success</option>
                  <option value="denied">Denied / Blocked</option>
                  <option value="error">Error</option>
                </select>
              </div>

              {/* User Email Filter */}
              <div>
                <input
                  type="text"
                  placeholder="Filter by user email..."
                  value={userParam}
                  onChange={(e) => updateQuery("user", e.target.value)}
                  className="w-full rounded-md border border-border bg-surface-alt px-3 py-2 text-sm text-text-main placeholder-text-muted focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary min-h-[44px]"
                  aria-label="Filter by user email"
                />
              </div>

              {/* Reset Button */}
              <div className="flex items-center">
                <Button
                  variant="ghost"
                  className="w-full text-xs text-text-muted hover:text-text-main min-h-[44px]"
                  onClick={clearAllFilters}
                >
                  Reset Filters
                </Button>
              </div>
            </div>

            {/* Removable Chips */}
            {(actionParam !== "all" || outcomeParam !== "all" || searchParam || userParam) && (
              <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-border">
                <span className="text-xs text-text-muted font-medium">Active Filters:</span>
                {actionParam !== "all" && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-primary/10 px-2.5 py-1 text-xs text-primary font-medium">
                    Action: {formatActionLabel(actionParam)}
                    <button
                      onClick={() => removeFilter("action")}
                      className="hover:text-primary-dark ml-1"
                      aria-label="Remove action filter"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </span>
                )}
                {outcomeParam !== "all" && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-primary/10 px-2.5 py-1 text-xs text-primary font-medium">
                    Outcome: {outcomeParam}
                    <button
                      onClick={() => removeFilter("outcome")}
                      className="hover:text-primary-dark ml-1"
                      aria-label="Remove outcome filter"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </span>
                )}
                {searchParam && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-primary/10 px-2.5 py-1 text-xs text-primary font-medium">
                    Query: &quot;{searchParam}&quot;
                    <button
                      onClick={() => removeFilter("search")}
                      className="hover:text-primary-dark ml-1"
                      aria-label="Remove search query"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </span>
                )}
                {userParam && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-primary/10 px-2.5 py-1 text-xs text-primary font-medium">
                    User: {userParam}
                    <button
                      onClick={() => removeFilter("user")}
                      className="hover:text-primary-dark ml-1"
                      aria-label="Remove user filter"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </span>
                )}
              </div>
            )}
          </div>

          {/* Error Alert */}
          {error && (
            <div className="flex items-center gap-3 rounded-lg border border-danger/30 bg-danger/10 p-4 text-sm text-danger">
              <AlertCircle className="h-5 w-5 shrink-0" />
              <span>{error}</span>
              <Button variant="ghost" size="sm" onClick={() => fetchLogs()} className="ml-auto text-xs underline">
                Retry
              </Button>
            </div>
          )}

          {/* Loading Skeleton */}
          {isLoading && (
            <div className="flex min-h-[300px] w-full items-center justify-center rounded-xl border border-border bg-surface p-8">
              <Spinner size="lg" label="Loading audit log entries..." />
            </div>
          )}

          {/* Empty State */}
          {!isLoading && !error && data && data.items.length === 0 && (
            <div className="flex min-h-[300px] flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-border bg-surface p-8 text-center">
              <Shield className="h-10 w-10 text-text-muted" aria-hidden="true" />
              <h3 className="text-base font-semibold text-text-main">No Audit Events Found</h3>
              <p className="max-w-md text-sm text-text-muted">
                No governance events matched your current filter criteria. Try broadening your search or resetting filters.
              </p>
              <Button variant="outline" size="sm" onClick={clearAllFilters} className="mt-2 min-h-[44px]">
                Reset All Filters
              </Button>
            </div>
          )}

          {/* Audit Log Table (Desktop) */}
          {!isLoading && !error && data && data.items.length > 0 && (
            <div className="overflow-hidden rounded-xl border border-border bg-surface shadow-sm">
              {/* Desktop View */}
              <div className="hidden md:block overflow-x-auto">
                <table className="w-full border-collapse text-left text-sm">
                  <thead className="sticky top-0 border-b border-border bg-surface-alt font-medium text-text-muted">
                    <tr>
                      <th scope="col" className="px-4 py-3">Time</th>
                      <th scope="col" className="px-4 py-3">Actor</th>
                      <th scope="col" className="px-4 py-3">Action</th>
                      <th scope="col" className="px-4 py-3">Resource</th>
                      <th scope="col" className="px-4 py-3">Outcome</th>
                      <th scope="col" className="px-4 py-3">IP Address</th>
                      <th scope="col" className="px-4 py-3 text-right">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {data.items.map((item) => {
                      const displayIp = revealedIps[item.id] || item.ip_address || "—";
                      const isRevealed = !!revealedIps[item.id];
                      return (
                        <tr
                          key={item.id}
                          className="transition-colors hover:bg-surface-alt/70 focus-within:bg-surface-alt"
                        >
                          {/* Time */}
                          <td className="px-4 py-3.5 whitespace-nowrap text-text-main">
                            <span title={new Date(item.timestamp).toISOString()}>
                              {formatRelativeTime(item.timestamp)}
                            </span>
                          </td>

                          {/* Actor */}
                          <td className="px-4 py-3.5 whitespace-nowrap text-text-main font-medium">
                            {item.user_email || <span className="text-text-muted italic">System Automated</span>}
                          </td>

                          {/* Action */}
                          <td className="px-4 py-3.5 whitespace-nowrap">
                            <span className="font-mono text-xs font-semibold text-text-main">
                              {item.action}
                            </span>
                          </td>

                          {/* Resource */}
                          <td className="px-4 py-3.5 max-w-[200px] truncate text-text-muted text-xs font-mono">
                            {item.resource || "—"}
                          </td>

                          {/* Outcome */}
                          <td className="px-4 py-3.5 whitespace-nowrap">
                            {item.outcome === "success" && (
                              <Badge variant="success" className="gap-1.5 text-xs">
                                <CheckCircle2 className="h-3 w-3" />
                                Success
                              </Badge>
                            )}
                            {item.outcome === "denied" && (
                              <Badge variant="warning" className="gap-1.5 text-xs">
                                <ShieldAlert className="h-3 w-3" />
                                Denied
                              </Badge>
                            )}
                            {item.outcome === "error" && (
                              <Badge variant="danger" className="gap-1.5 text-xs">
                                <AlertCircle className="h-3 w-3" />
                                Error
                              </Badge>
                            )}
                          </td>

                          {/* IP Address */}
                          <td className="px-4 py-3.5 whitespace-nowrap">
                            <div className="flex items-center gap-2">
                              <span className="font-mono text-xs text-text-muted">{displayIp}</span>
                              {!isRevealed && item.ip_address && (
                                <button
                                  type="button"
                                  onClick={(e) => handleRevealIp(item.id, e)}
                                  disabled={isRevealing[item.id]}
                                  className="rounded p-1 text-text-muted hover:bg-surface-alt hover:text-text-main focus:outline-none focus:ring-1 focus:ring-primary min-h-[32px] min-w-[32px] flex items-center justify-center"
                                  title="Reveal unmasked IP address (action is audit-logged)"
                                  aria-label={`Reveal unmasked IP for audit event ${item.id}`}
                                >
                                  {isRevealing[item.id] ? (
                                    <Spinner size="sm" />
                                  ) : (
                                    <Eye className="h-3.5 w-3.5" />
                                  )}
                                </button>
                              )}
                              {isRevealed && (
                                <Badge variant="default" className="text-[10px] text-primary border-primary/30">
                                  Unmasked
                                </Badge>
                              )}
                            </div>
                          </td>

                          {/* Details Button */}
                          <td className="px-4 py-3.5 text-right whitespace-nowrap">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => setSelectedEvent(item)}
                              aria-label={`View audit event details for ${formatActionLabel(item.action)}`}
                              className="text-xs text-primary hover:text-primary-dark min-h-[36px]"
                            >
                              Inspect
                            </Button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {/* Mobile Card Layout (< 768px) */}
              <div className="block md:hidden divide-y divide-border">
                {data.items.map((item) => (
                  <article
                    key={item.id}
                    className="p-4 flex flex-col gap-2 hover:bg-surface-alt/70"
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-text-main font-mono">{item.action}</span>
                      <span className="text-text-muted">{formatRelativeTime(item.timestamp)}</span>
                    </div>
                    <div className="text-sm font-medium text-text-main">
                      {item.user_email || "System Automated"}
                    </div>
                    <div className="text-xs text-text-muted font-mono truncate">
                      {item.resource || "—"}
                    </div>
                    <div className="flex items-center justify-between pt-1">
                      {item.outcome === "success" && (
                        <Badge variant="success" className="text-xs">Success</Badge>
                      )}
                      {item.outcome === "denied" && (
                        <Badge variant="warning" className="text-xs">Denied</Badge>
                      )}
                      {item.outcome === "error" && (
                        <Badge variant="danger" className="text-xs">Error</Badge>
                      )}
                      <span className="text-xs font-mono text-text-muted">
                        {revealedIps[item.id] || item.ip_address || "—"}
                      </span>
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setSelectedEvent(item)}
                      aria-label={`Inspect mobile audit event ${formatActionLabel(item.action)}`}
                      className="mt-2 w-full text-xs min-h-[44px]"
                    >
                      Inspect Event
                    </Button>
                  </article>
                ))}
              </div>

              {/* Pagination Controls */}
              <div className="flex items-center justify-between border-t border-border bg-surface px-4 py-3 sm:px-6">
                <div className="text-xs text-text-muted">
                  Showing <span className="font-medium text-text-main">{(data.page - 1) * data.page_size + 1}</span> to{" "}
                  <span className="font-medium text-text-main">{Math.min(data.page * data.page_size, data.total)}</span> of{" "}
                  <span className="font-medium text-text-main">{data.total}</span> events
                </div>
                <div className="flex items-center gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={data.page <= 1}
                    onClick={() => updateQuery("page", String(data.page - 1))}
                    className="min-h-[44px] min-w-[44px]"
                    aria-label="Previous page"
                  >
                    <ChevronLeft className="h-4 w-4" />
                  </Button>
                  <span className="text-xs text-text-muted">
                    Page {data.page} of {data.total_pages}
                  </span>
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={data.page >= data.total_pages}
                    onClick={() => updateQuery("page", String(data.page + 1))}
                    className="min-h-[44px] min-w-[44px]"
                    aria-label="Next page"
                  >
                    <ChevronRight className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            </div>
          )}

          {/* Slide-over Detail Panel */}
          {selectedEvent && (
            <div
              className="fixed inset-0 z-50 flex justify-end"
              role="dialog"
              aria-modal="true"
              aria-labelledby="detail-panel-title"
            >
              <button
                type="button"
                tabIndex={-1}
                aria-label="Close audit event details"
                className="fixed inset-0 bg-black/50 backdrop-blur-sm transition-opacity cursor-default"
                onClick={() => setSelectedEvent(null)}
              />
              <div
                ref={detailPanelRef}
                className="relative z-10 w-full max-w-lg bg-surface border-l border-border h-full shadow-2xl flex flex-col p-6 overflow-y-auto"
              >
                {/* Header */}
                <div className="flex items-center justify-between pb-4 border-b border-border">
                  <div className="flex items-center gap-2">
                    <Shield className="h-5 w-5 text-primary" />
                    <h2 id="detail-panel-title" className="text-lg font-bold text-text-main">
                      Audit Event Details
                    </h2>
                  </div>
                  <button
                    ref={closeButtonRef}
                    onClick={() => setSelectedEvent(null)}
                    className="rounded-md p-2 text-text-muted hover:bg-surface-alt hover:text-text-main focus:outline-none focus:ring-2 focus:ring-primary min-h-[44px] min-w-[44px] flex items-center justify-center"
                    aria-label="Close detail panel"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>

                {/* Content */}
                <div className="flex flex-col gap-4 py-4 text-sm">
                  <div>
                    <span className="text-xs font-medium text-text-muted">Event ID</span>
                    <p className="font-mono text-xs text-text-main select-all">{selectedEvent.id}</p>
                  </div>

                  <div>
                    <span className="text-xs font-medium text-text-muted">Timestamp</span>
                    <p className="font-mono text-xs text-text-main">
                      {new Date(selectedEvent.timestamp).toUTCString()} ({selectedEvent.timestamp})
                    </p>
                  </div>

                  <div>
                    <span className="text-xs font-medium text-text-muted">Action</span>
                    <p className="font-semibold text-text-main">{selectedEvent.action}</p>
                  </div>

                  <div>
                    <span className="text-xs font-medium text-text-muted">Actor</span>
                    <p className="font-medium text-text-main">
                      {selectedEvent.user_email || "System Automated / Anonymous"}
                    </p>
                    {selectedEvent.user_id && (
                      <p className="font-mono text-xs text-text-muted">User ID: {selectedEvent.user_id}</p>
                    )}
                  </div>

                  <div>
                    <span className="text-xs font-medium text-text-muted">Outcome</span>
                    <div className="mt-1">
                      {selectedEvent.outcome === "success" && (
                        <Badge variant="success">Success</Badge>
                      )}
                      {selectedEvent.outcome === "denied" && (
                        <Badge variant="warning">Denied / Unauthorized</Badge>
                      )}
                      {selectedEvent.outcome === "error" && (
                        <Badge variant="danger">Internal Error</Badge>
                      )}
                    </div>
                  </div>

                  <div>
                    <span className="text-xs font-medium text-text-muted">Resource</span>
                    <p className="font-mono text-xs text-text-main bg-surface-alt p-2 rounded border border-border">
                      {selectedEvent.resource || "—"}
                    </p>
                  </div>

                  <div>
                    <span className="text-xs font-medium text-text-muted">IP Address</span>
                    <div className="flex items-center gap-2 mt-1">
                      <p className="font-mono text-xs text-text-main">
                        {revealedIps[selectedEvent.id] || selectedEvent.ip_address || "—"}
                      </p>
                      {!revealedIps[selectedEvent.id] && selectedEvent.ip_address && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={(e) => handleRevealIp(selectedEvent.id, e)}
                          disabled={isRevealing[selectedEvent.id]}
                          className="text-xs min-h-[36px]"
                        >
                          Reveal Full IP
                        </Button>
                      )}
                    </div>
                  </div>

                  <div>
                    <span className="text-xs font-medium text-text-muted">Request ID</span>
                    <p className="font-mono text-xs text-text-main select-all">
                      {selectedEvent.request_id || "—"}
                    </p>
                  </div>

                  <div>
                    <span className="text-xs font-medium text-text-muted">User Agent</span>
                    <p className="font-mono text-xs text-text-muted break-words">
                      {selectedEvent.user_agent || "—"}
                    </p>
                  </div>

                  <div>
                    <span className="text-xs font-medium text-text-muted">Event Details JSON</span>
                    <pre className="mt-1 overflow-x-auto rounded bg-surface-alt p-3 font-mono text-xs text-text-main border border-border">
                      {selectedEvent.details
                        ? JSON.stringify(selectedEvent.details, null, 2)
                        : "null"}
                    </pre>
                  </div>
                </div>

                {/* Footer */}
                <div className="mt-auto pt-4 border-t border-border">
                  <Button
                    variant="primary"
                    className="w-full min-h-[44px]"
                    onClick={() => setSelectedEvent(null)}
                  >
                    Close Panel
                  </Button>
                </div>
              </div>
            </div>
          )}

          {/* Export Confirmation Dialog */}
          {showExportModal && (
            <div
              className="fixed inset-0 z-50 flex items-center justify-center p-4"
              role="dialog"
              aria-modal="true"
              aria-labelledby="export-modal-title"
            >
              <button
                type="button"
                tabIndex={-1}
                aria-label="Close export confirmation dialog"
                className="fixed inset-0 bg-black/60 backdrop-blur-sm cursor-default"
                onClick={() => setShowExportModal(false)}
              />
              <div
                className="relative z-10 w-full max-w-md rounded-xl border border-border bg-surface p-6 shadow-2xl flex flex-col gap-4"
              >
                <div className="flex items-center gap-3 text-primary">
                  <Download className="h-6 w-6" aria-hidden="true" />
                  <h3 id="export-modal-title" className="text-lg font-bold text-text-main">
                    Confirm Audit Log Export
                  </h3>
                </div>

                <p className="text-sm text-text-muted">
                  You are about to export institutional audit governance logs as a CSV file.
                  This export will include all records matching your active filters.
                </p>

                <div className="rounded-lg bg-surface-alt p-3 border border-border text-xs text-text-muted flex flex-col gap-1.5">
                  <div className="flex justify-between">
                    <span>Action Filter:</span>
                    <span className="font-semibold text-text-main">{actionParam}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Outcome Filter:</span>
                    <span className="font-semibold text-text-main">{outcomeParam}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Formula Protection:</span>
                    <span className="font-semibold text-success">Neutralized</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Disclaimer Header:</span>
                    <span className="font-semibold text-text-main">Attached</span>
                  </div>
                </div>

                <div className="flex items-center justify-end gap-3 pt-2">
                  <Button
                    variant="outline"
                    onClick={() => setShowExportModal(false)}
                    disabled={isExporting}
                    className="min-h-[44px]"
                  >
                    Cancel
                  </Button>
                  <Button
                    variant="primary"
                    onClick={handleConfirmExport}
                    disabled={isExporting}
                    className="min-h-[44px] gap-2"
                  >
                    {isExporting ? <Spinner size="sm" /> : <Download className="h-4 w-4" />}
                    <span>{isExporting ? "Exporting..." : "Download CSV"}</span>
                  </Button>
                </div>
              </div>
            </div>
          )}
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}

export default function AuditLogPage() {
  return (
    <React.Suspense fallback={<div className="p-8 text-sm text-text-muted">Loading audit log...</div>}>
      <AuditLogContent />
    </React.Suspense>
  );
}
