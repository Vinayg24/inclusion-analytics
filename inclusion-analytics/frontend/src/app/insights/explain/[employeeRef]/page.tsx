"use client";

import * as React from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  Check,
  CheckCircle2,
  Copy,
  HelpCircle,
  Info,
  MessageSquare,
  RefreshCw,
  Scale,
  ShieldAlert,
  Sparkles,
  UserX,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/components/auth/auth-provider";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/ui/empty-state";
import { Alert } from "@/components/ui/alert";
import { ShapWaterfall } from "@/components/charts/ShapWaterfall";
import { FactorComparisonChart } from "@/components/charts/FactorComparisonChart";
import { apiClient } from "@/lib/apiClient";
import { ExplanationResponse } from "@/types/ml";
import { getConversationStartersForFactors } from "@/lib/retention-conversations";

function ExplainEmployeeContent() {
  const params = useParams();
  const router = useRouter();
  const employeeRef = params?.employeeRef as string;

  const [explanation, setExplanation] = React.useState<ExplanationResponse | null>(null);
  const [isLoading, setIsLoading] = React.useState(true);
  const [isNotFound, setIsNotFound] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [copied, setCopied] = React.useState(false);

  // Cross-highlighting state between waterfall bars and plain-language sentences
  const [activeFactor, setActiveFactor] = React.useState<string | null>(null);

  const fetchExplanation = React.useCallback(async () => {
    if (!employeeRef) return;
    setIsLoading(true);
    setError(null);
    setIsNotFound(false);

    try {
      const data = await apiClient<ExplanationResponse>(
        `/api/ml/explain/${encodeURIComponent(employeeRef)}`
      );
      setExplanation(data);
    } catch (err: any) {
      if (err?.status === 404 || err?.code === "NOT_FOUND") {
        setIsNotFound(true);
      } else if (err?.status === 403 || err?.code === "FORBIDDEN") {
        setError("Individual explanation feature is disabled or restricted for this institution.");
      } else {
        setError("Unable to retrieve attribution details for this record.");
      }
    } finally {
      setIsLoading(false);
    }
  }, [employeeRef]);

  React.useEffect(() => {
    fetchExplanation();
  }, [fetchExplanation]);

  const handleCopyLink = () => {
    if (typeof window !== "undefined" && navigator?.clipboard?.writeText) {
      navigator.clipboard.writeText(window.location.href);
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    }
  };

  // ── 1. LOADING SKELETON ──
  if (isLoading) {
    return (
      <div className="animate-in fade-in mx-auto max-w-5xl space-y-6 pb-16 duration-200">
        <Skeleton className="h-6 w-32" />
        <div className="space-y-4 rounded-2xl border border-border bg-surface p-6">
          <Skeleton className="h-8 w-64" />
          <Skeleton className="h-4 w-96" />
          <Skeleton className="h-16 w-full" />
        </div>
        <div className="rounded-2xl border border-border bg-surface p-6">
          <Skeleton className="h-64 w-full" />
        </div>
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          <Skeleton className="h-48 w-full rounded-2xl" />
          <Skeleton className="h-48 w-full rounded-2xl" />
        </div>
      </div>
    );
  }

  // ── 2. FRIENDLY 404 NOT FOUND (Never revealing existence of other tenant refs) ──
  if (isNotFound) {
    return (
      <div className="mx-auto max-w-md py-16">
        <Card className="border border-border bg-surface p-8 text-center shadow-sm">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-slate-100 text-text-muted dark:bg-slate-800">
            <UserX className="h-7 w-7" aria-hidden="true" />
          </div>
          <CardTitle className="text-xl font-bold text-text-main">
            Employee Record Not Found
          </CardTitle>
          <CardDescription className="mt-2 text-sm leading-relaxed text-text-muted">
            The requested reference <span className="font-mono font-semibold">{employeeRef}</span>{" "}
            does not exist in the active dataset snapshot for your institution.
          </CardDescription>
          <div className="mt-6 flex justify-center">
            <Link href="/insights/attrition-risk">
              <Button variant="primary" leftIcon={<ArrowLeft className="h-4 w-4" />}>
                Back to Risk Insights
              </Button>
            </Link>
          </div>
        </Card>
      </div>
    );
  }

  // ── 3. ERROR OR FEATURE DISABLED STATE ──
  if (error || !explanation) {
    return (
      <div className="mx-auto max-w-lg py-16">
        <EmptyState
          icon={<AlertTriangle className="h-7 w-7 text-danger" aria-hidden="true" />}
          title="Explanation Unavailable"
          description={error || "Could not retrieve employee attribution."}
          action={
            <div className="flex gap-3">
              <Link href="/insights/attrition-risk">
                <Button variant="secondary" leftIcon={<ArrowLeft className="h-4 w-4" />}>
                  Back to List
                </Button>
              </Link>
              <Button
                variant="primary"
                onClick={fetchExplanation}
                leftIcon={<RefreshCw className="h-4 w-4" />}
              >
                Retry
              </Button>
            </div>
          }
        />
      </div>
    );
  }

  // Extract features present in top factors for conversation starters
  const factorFeatures = explanation.top_factors.map((f) => f.feature);
  const conversationStarters = getConversationStartersForFactors(factorFeatures);

  return (
    <div className="mx-auto max-w-5xl space-y-6 pb-16">
      {/* ── TOP UTILITY BAR: BACK LINK & COPY LINK ── */}
      <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
        <Link
          href="/insights/attrition-risk"
          className="focus-visible:ring-focus-ring inline-flex min-h-[44px] items-center gap-1.5 rounded-md px-1 py-2 font-semibold text-text-muted transition-colors hover:text-text-main focus-visible:outline-none focus-visible:ring-2"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>Back to Risk Insights</span>
        </Link>

        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={handleCopyLink}
            leftIcon={
              copied ? (
                <Check className="h-3.5 w-3.5 text-success" />
              ) : (
                <Copy className="h-3.5 w-3.5" />
              )
            }
            className="min-h-[44px]"
          >
            {copied ? "Link Copied" : "Copy Link"}
          </Button>
        </div>
      </div>

      {/* ── HEADER CARD: METADATA, RISK BAND & MANDATORY NON-CAUSAL DISCLAIMER ── */}
      <Card className="space-y-4 border border-border bg-surface p-6 shadow-sm">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="space-y-1">
            <div className="flex items-center gap-2.5">
              <h1 className="font-mono text-2xl font-bold tracking-tight text-text-main">
                {explanation.employee_ref}
              </h1>
              {explanation.risk_band === "High" ? (
                <Badge variant="danger" dot>
                  High Risk ({(explanation.score * 100).toFixed(1)}%)
                </Badge>
              ) : explanation.risk_band === "Medium" ? (
                <Badge variant="warning" dot>
                  Medium Risk ({(explanation.score * 100).toFixed(1)}%)
                </Badge>
              ) : (
                <Badge variant="success" dot>
                  Low Risk ({(explanation.score * 100).toFixed(1)}%)
                </Badge>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-2 text-xs text-text-muted">
              <span>{explanation.department || "Faculty Staff"}</span>
              <span>•</span>
              <span>{explanation.job_level || "Associate Grade"}</span>
              <span>•</span>
              <span>
                Model: <strong>{explanation.model_name}</strong> v{explanation.model_version}
              </span>
              <span>•</span>
              <span>
                Scored:{" "}
                {explanation.scored_at
                  ? new Date(explanation.scored_at).toLocaleDateString()
                  : "Active Snapshot"}
              </span>
            </div>
          </div>
        </div>

        {/* ── PERSISTENT INSTITUTIONAL INFO BANNER (MANDATORY NON-CAUSAL ADVISORY) ── */}
        <div
          role="region"
          aria-label="Statistical Non-Causality Notice"
          className="bg-primary-soft/50 border-primary/20 dark:border-primary/40 flex items-start gap-3 rounded-xl border p-3.5 text-xs text-text-muted dark:bg-[#173754]/40"
        >
          <Info
            className="mt-0.5 h-4 w-4 shrink-0 text-primary dark:text-[#7FB8E6]"
            aria-hidden="true"
          />
          <div className="leading-relaxed">
            <strong className="font-semibold text-text-main">Institutional Advisory: </strong>
            This explanation shows factors statistically associated with the prediction. It does not
            prove cause and must not be used as the only basis for any employment decision.
            Protected demographics (gender, ethnicity) are strictly excluded from all models.
          </div>
        </div>
      </Card>

      {/* ── WATERFALL ATTRIBUTION CHART ── */}
      <section aria-label="Attribution Waterfall Visual">
        <ShapWaterfall
          waterfall={explanation.waterfall}
          baseValue={explanation.base_value}
          finalScore={explanation.score}
          activeFactorFeature={activeFactor}
          onSelectFactor={(feat) => setActiveFactor(feat)}
        />
      </section>

      {/* ── TWO-COLUMN PANELS: "IN PLAIN LANGUAGE" & "WHAT COULD HELP" ── */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* PANEL 1: "In plain language" (Cross-highlighting with waterfall) */}
        <Card className="flex flex-col justify-between border border-border bg-surface">
          <CardHeader className="border-border/40 border-b p-5 pb-3">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-primary dark:text-[#7FB8E6]" aria-hidden="true" />
              <CardTitle className="text-base font-semibold text-text-main">
                In Plain Language
              </CardTitle>
            </div>
            <CardDescription className="mt-1 text-xs leading-relaxed text-text-muted">
              Observed statistical associations for this record. Hover or tap any statement to
              cross-highlight the corresponding step in the waterfall chart above.
            </CardDescription>
          </CardHeader>

          <CardContent className="flex-1 p-5">
            <ul aria-label="Plain language predictive associations" className="space-y-3">
              {explanation.plain_language_sentences.map((sentence, idx) => {
                // Find matching top factor to link feature
                const matchedFactor = explanation.top_factors[idx];
                const feat = matchedFactor?.feature || "";
                const isHighlighted = activeFactor === feat;

                return (
                  <li key={idx}>
                    <button
                      type="button"
                      onMouseEnter={() => setActiveFactor(feat)}
                      onMouseLeave={() => setActiveFactor(null)}
                      onFocus={() => setActiveFactor(feat)}
                      onBlur={() => setActiveFactor(null)}
                      onClick={() => setActiveFactor(feat)}
                      className={cn(
                        "focus-visible:ring-focus-ring w-full cursor-pointer rounded-lg border p-3 text-left text-xs leading-relaxed outline-none transition-all focus-visible:ring-2 sm:text-sm",
                        isHighlighted
                          ? "bg-primary-soft/60 shadow-xs border-primary font-medium text-text-main dark:bg-[#173754]"
                          : "bg-surface-elevated/50 border-border/60 hover:border-primary/40 text-text-muted hover:text-text-main"
                      )}
                    >
                      <div className="flex items-start gap-2.5">
                        <span
                          className={cn(
                            "mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[11px] font-bold",
                            matchedFactor?.direction === "increases_risk"
                              ? "bg-[#D55E00]/15 text-[#D55E00]"
                              : "bg-primary/15 text-primary dark:text-[#7FB8E6]"
                          )}
                          aria-hidden="true"
                        >
                          {matchedFactor?.direction === "increases_risk" ? "↑" : "↓"}
                        </span>
                        <span>{sentence}</span>
                      </div>
                    </button>
                  </li>
                );
              })}
            </ul>
          </CardContent>
        </Card>

        {/* PANEL 2: "What could help" (Supportive conversation starters) */}
        <Card className="flex flex-col justify-between border border-border bg-surface">
          <CardHeader className="border-border/40 border-b p-5 pb-3">
            <div className="flex items-center gap-2">
              <MessageSquare
                className="h-4 w-4 text-primary dark:text-[#7FB8E6]"
                aria-hidden="true"
              />
              <CardTitle className="text-base font-semibold text-text-main">
                What Could Help (Conversation Starters)
              </CardTitle>
            </div>
            <CardDescription className="mt-1 text-xs leading-relaxed text-text-muted">
              Constructive dialogue prompts for managers or HR leadership. Not designed as actions
              against the staff member.
            </CardDescription>
          </CardHeader>

          <CardContent className="flex-1 p-5">
            <div role="list" aria-label="Manager conversation starters" className="space-y-3.5">
              {conversationStarters.map((starter, sIdx) => (
                <div
                  key={sIdx}
                  role="listitem"
                  className="border-border/60 space-y-1.5 rounded-lg border bg-surface-elevated p-3.5 text-xs sm:text-sm"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-wide text-text-main">
                      {starter.topic}
                    </span>
                    <Badge variant="default" size="sm">
                      {starter.category}
                    </Badge>
                  </div>
                  <p className="font-medium leading-relaxed text-text-main">
                    &ldquo;{starter.starter}&rdquo;
                  </p>
                  <p className="text-xs italic leading-relaxed text-text-muted">
                    Follow-up: {starter.followUp}
                  </p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* ── PANEL 3: COMPARE TO TYPICAL IN DEPARTMENT ── */}
      {explanation.comparisons && explanation.comparisons.length > 0 && (
        <section aria-label="Department Benchmark Comparison">
          <FactorComparisonChart
            department={explanation.department || "the Department"}
            comparisons={explanation.comparisons}
          />
        </section>
      )}
    </div>
  );
}

export default function ExplainPage() {
  const params = useParams();
  const employeeRef = (params?.employeeRef as string) || "Staff Member";

  return (
    <ProtectedRoute requiredRole="admin">
      <AppShell
        title="Staff Retention Attribution"
        breadcrumbs={[
          { label: "Home", href: "/dashboard" },
          { label: "Risk insights", href: "/insights/attrition-risk" },
          { label: employeeRef },
        ]}
      >
        <ExplainEmployeeContent />
      </AppShell>
    </ProtectedRoute>
  );
}
