import * as React from "react";
import Link from "next/link";
import { ArrowLeft, FileText, Scale, AlertTriangle, ShieldCheck, UserCheck } from "lucide-react";
import { PRIVACY_PLACEHOLDERS, TERMS_SECTIONS } from "@/lib/privacy-constants";

export const metadata = {
  title: "Terms of Service | Inclusion Analytics Platform",
  description:
    "Institutional terms of use, decision support disclaimer, and data governance obligations.",
};

export default function TermsOfServicePage() {
  return (
    <div className="min-h-screen bg-canvas text-foreground">
      {/* Top Header */}
      <header className="border-b border-border bg-surface sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between">
          <Link
            href="/"
            className="inline-flex items-center gap-2 text-sm font-semibold text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded px-2 py-1"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Platform
          </Link>
          <div className="flex items-center gap-2 text-xs text-foreground-muted">
            <span>Last Updated:</span>
            <span className="font-mono font-medium text-foreground">
              {PRIVACY_PLACEHOLDERS.LAST_UPDATED_DATE}
            </span>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-5xl mx-auto px-4 sm:px-6 py-10">
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
          {/* Table of Contents - Sidebar */}
          <aside className="lg:col-span-1 hidden lg:block">
            <div className="sticky top-24 space-y-3">
              <h2 className="text-xs font-bold uppercase tracking-wider text-foreground-muted">
                Table of Contents
              </h2>
              <nav className="space-y-1" aria-label="Terms sections">
                {TERMS_SECTIONS.map((sec) => (
                  <a
                    key={sec.id}
                    href={`#${sec.id}`}
                    className="block text-xs py-1.5 px-2 rounded text-foreground-muted hover:text-foreground hover:bg-canvas-subtle transition-colors"
                  >
                    {sec.title}
                  </a>
                ))}
              </nav>

              <div className="pt-4 border-t border-border">
                <Link
                  href="/privacy"
                  className="block text-xs font-semibold text-primary hover:underline"
                >
                  View Privacy Policy →
                </Link>
              </div>
            </div>
          </aside>

          {/* Terms Text - Max Line Length 4xl */}
          <article className="lg:col-span-3 max-w-3xl space-y-10 leading-relaxed text-sm">
            {/* Header */}
            <div className="border-b border-border pb-6 space-y-3">
              <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded bg-primary-soft text-primary text-xs font-semibold">
                <Scale className="h-3.5 w-3.5" aria-hidden="true" />
                Institutional Agreement
              </div>
              <h1 className="text-3xl font-extrabold text-foreground tracking-tight">
                Terms of Service
              </h1>
              <p className="text-foreground-muted text-base">
                These terms govern institutional access to and operational use of the{" "}
                {PRIVACY_PLACEHOLDERS.PLATFORM_NAME}.
              </p>
            </div>

            {/* Section 1 */}
            <section id="acceptance" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground">
                1. Acceptance & Authority
              </h2>
              <p>
                By accessing, uploading data to, or configuring the{" "}
                {PRIVACY_PLACEHOLDERS.PLATFORM_NAME}, you represent and warrant that you possess
                documented authority from {PRIVACY_PLACEHOLDERS.INSTITUTION_NAME} to administer
                workforce records and agree to comply with these terms.
              </p>
            </section>

            {/* Section 2 */}
            <section id="authorized-use" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground">
                2. Authorized Workforce Data Usage
              </h2>
              <p>
                The platform is licensed solely for internal equity analytics, organizational
                benchmarking, diversity representation tracking, and attrition pattern discovery.
                Users shall not:
              </p>
              <ul className="list-disc pl-5 space-y-1 text-foreground-muted">
                <li>Upload direct identifiers (such as national ID numbers, bank records, or medical history).</li>
                <li>Attempt to bypass tenant boundary controls or access data belonging to another tenant.</li>
                <li>Inject formulas or executable code into dataset columns.</li>
              </ul>
            </section>

            {/* Section 3 - Critical Decision Support Disclaimer */}
            <section id="decision-support" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground flex items-center gap-2">
                <AlertTriangle className="h-5 w-5 text-warning shrink-0" aria-hidden="true" />
                3. Decision Support Disclaimer
              </h2>
              <div className="rounded-lg border border-warning/30 bg-surface p-4 space-y-2">
                <p className="font-semibold text-foreground text-sm">
                  Advisory Nature of Analytical & Machine Learning Models
                </p>
                <p className="text-xs text-foreground-muted">
                  All predictive scores, attrition risk indicators, parity metrics, and SHAP
                  importance factors generated by this platform are strictly advisory tools intended
                  to support human oversight. They do NOT constitute automated decisions, legal
                  findings of discrimination, or binding performance evaluations. Employment
                  decisions (including hiring, promotion, disciplinary action, or termination) must
                  always be made by qualified human professionals exercising independent judgment.
                </p>
              </div>
            </section>

            {/* Section 4 */}
            <section id="tenant-responsibilities" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground">
                4. Institutional Responsibilities
              </h2>
              <p>
                {PRIVACY_PLACEHOLDERS.INSTITUTION_NAME} is responsible for ensuring that all data
                uploaded to the platform was obtained lawfully, in accordance with applicable
                organizational employment agreements and institutional privacy policies.
              </p>
            </section>

            {/* Section 5 */}
            <section id="privacy-suppression" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground">
                5. Suppression & Anti-Reidentification
              </h2>
              <p>
                The platform systematically suppresses cohorts with fewer than 5 members (&lt; 5).
                Users agree:
              </p>
              <ul className="list-disc pl-5 space-y-1 text-foreground-muted">
                <li>Not to perform correlation attacks or external joins designed to re-identify individuals in suppressed cohorts.</li>
                <li>To report any unexpected exposure of individual identities immediately to the system administrator.</li>
              </ul>
            </section>

            {/* Section 6 */}
            <section id="account-termination" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground">
                6. Deletion, Retention & Cooling-Off
              </h2>
              <p>
                Institutions may delete individual datasets, erase specific employee records, or
                request full institutional deletion at any time:
              </p>
              <div className="rounded-lg border border-border bg-canvas-subtle p-4 space-y-1.5 text-xs text-foreground-muted">
                <p>
                  <strong className="text-foreground">7-Day Cooling-Off Period:</strong> Full
                  institutional deletion initiates a 7-day grace window during which data is hidden
                  from platform access but retained. An Administrator may cancel the deletion
                  during this window. Following the 7 days, all tenant records across all database
                  tables are permanently and irrevocably purged.
                </p>
              </div>
            </section>

            {/* Section 7 */}
            <section id="jurisdiction" className="space-y-3 scroll-mt-24 border-t border-border pt-6">
              <h2 className="text-xl font-bold text-foreground">
                7. Applicable Law & Dispute Resolution
              </h2>
              <p>
                These terms are governed by the laws and jurisdiction of{" "}
                <strong className="text-foreground">{PRIVACY_PLACEHOLDERS.JURISDICTION}</strong>.
                For legal inquiries, contact{" "}
                <a
                  href={`mailto:${PRIVACY_PLACEHOLDERS.CONTACT_EMAIL}`}
                  className="text-primary hover:underline"
                >
                  {PRIVACY_PLACEHOLDERS.CONTACT_EMAIL}
                </a>
                .
              </p>
            </section>
          </article>
        </div>
      </main>
    </div>
  );
}

