import * as React from "react";
import { CheckCircle2, Lock, ShieldAlert, XCircle } from "lucide-react";

export function PrivacyBand() {
  return (
    <section
      id="privacy"
      aria-labelledby="privacy-heading"
      className="w-full bg-canvas py-20 text-text-main lg:py-28"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 items-start gap-12 lg:grid-cols-12">
          {/* Left Column: Context & Guarantees */}
          <div className="flex flex-col justify-between lg:col-span-6">
            <div>
              <span className="font-mono text-xs uppercase tracking-widest text-text-muted">
                Statistical Disclosure Controls
              </span>
              <h2
                id="privacy-heading"
                className="mt-2 font-display text-4xl uppercase leading-[0.95] tracking-tight text-text-main sm:text-5xl lg:text-6xl"
              >
                PRIVACY BUILT INTO THE MATH.
              </h2>
              <p className="mt-4 font-sans text-base leading-relaxed text-text-muted sm:text-lg">
                When auditing diversity benchmarks, small demographic cohorts (such as individual
                intersectional groups) risk inadvertent identification. Our system prevents this by
                design through automated suppression algorithms.
              </p>
            </div>

            <div className="mt-8 space-y-4">
              <div className="flex items-start gap-4 rounded-lg border border-border bg-surface p-4">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded bg-primary-soft font-bold text-primary">
                  k=5
                </div>
                <div>
                  <h3 className="font-sans text-sm font-bold text-text-main">
                    Automated Primary Cell Suppression
                  </h3>
                  <p className="mt-1 text-xs leading-relaxed text-text-muted">
                    Any cohort containing fewer than 5 employees is automatically masked with{" "}
                    <code className="rounded bg-primary-soft px-1 py-0.5 font-mono text-[11px] text-primary">
                      value = None
                    </code>{" "}
                    before reporting.
                  </p>
                </div>
              </div>

              <div className="flex items-start gap-4 rounded-lg border border-border bg-surface p-4">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded bg-primary-soft font-bold text-primary">
                  <Lock className="h-5 w-5" aria-hidden="true" />
                </div>
                <div>
                  <h3 className="font-sans text-sm font-bold text-text-main">
                    Secondary Complementary Masking
                  </h3>
                  <p className="mt-1 text-xs leading-relaxed text-text-muted">
                    If only a single cell in a department were suppressed, an observer could
                    subtract the visible values from the unit total to reverse-calculate the hidden
                    number. We automatically suppress a second cell to make reverse-derivation
                    mathematically impossible.
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Right Column: Honest "What This Tool Does NOT Do" Notice */}
          <div className="rounded-2xl border-2 border-border-input bg-surface p-8 shadow-sm sm:p-10 lg:col-span-6">
            <div className="flex items-center gap-3 border-b border-border pb-6">
              <ShieldAlert className="h-6 w-6 shrink-0 text-warning" aria-hidden="true" />
              <div>
                <h3 className="font-sans text-lg font-bold text-text-main">
                  Our Institutional Trust Commitments
                </h3>
                <p className="text-xs text-text-muted">
                  Honest boundaries for ethical workforce analytics
                </p>
              </div>
            </div>

            <div className="mt-6 space-y-6">
              <div>
                <h4 className="mb-3 flex items-center gap-1.5 font-mono text-xs font-bold uppercase tracking-wider text-danger">
                  <XCircle className="h-4 w-4" aria-hidden="true" />
                  What This Tool Does NOT Do
                </h4>
                <ul className="space-y-2.5 text-xs leading-relaxed text-text-main">
                  <li className="flex items-start gap-2">
                    <span className="shrink-0 font-bold text-danger">✕</span>
                    <span>
                      <strong>Never ranks individuals</strong> or outputs automated punitive scoring
                      against employees.
                    </span>
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="shrink-0 font-bold text-danger">✕</span>
                    <span>
                      <strong>Never publishes raw compensation</strong> or individual employee
                      salaries to viewers.
                    </span>
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="shrink-0 font-bold text-danger">✕</span>
                    <span>
                      <strong>Never pools cross-tenant data</strong>: university datasets are
                      strictly partitioned by tenant ID and never mix in training sets.
                    </span>
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="shrink-0 font-bold text-danger">✕</span>
                    <span>
                      <strong>Never exposes cohorts &lt; 5</strong> under any permission tier or
                      dashboard drill-down.
                    </span>
                  </li>
                </ul>
              </div>

              <div className="border-t border-border pt-6">
                <h4 className="mb-3 flex items-center gap-1.5 font-mono text-xs font-bold uppercase tracking-wider text-success">
                  <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                  What This Tool Delivers
                </h4>
                <ul className="space-y-2 text-xs leading-relaxed text-text-muted">
                  <li className="flex items-center gap-2">
                    <span className="shrink-0 font-bold text-success">✓</span>
                    <span>
                      Auditable equity ratios for board presentations and accreditation reviews.
                    </span>
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="shrink-0 font-bold text-success">✓</span>
                    <span>
                      Actionable SHAP transparency highlighting systemic drivers behind retention
                      gaps.
                    </span>
                  </li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
