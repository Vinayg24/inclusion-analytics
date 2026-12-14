import * as React from "react";
import Link from "next/link";
import { ArrowLeft, Shield, Eye, Lock, Database, Trash2, Clock, Mail } from "lucide-react";
import { PRIVACY_PLACEHOLDERS, PRIVACY_POLICY_SECTIONS } from "@/lib/privacy-constants";

export const metadata = {
  title: "Privacy Policy | Inclusion Analytics Platform",
  description:
    "Plain-language explanation of data collection, processing, suppression thresholds, and data controls.",
};

export default function PrivacyPolicyPage() {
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
              <nav className="space-y-1" aria-label="Privacy sections">
                {PRIVACY_POLICY_SECTIONS.map((sec) => (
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
                  href="/terms"
                  className="block text-xs font-semibold text-primary hover:underline"
                >
                  View Terms of Use →
                </Link>
              </div>
            </div>
          </aside>

          {/* Policy Text - Max Line Length 4xl */}
          <article className="lg:col-span-3 max-w-3xl space-y-10 leading-relaxed text-sm">
            {/* Header */}
            <div className="border-b border-border pb-6 space-y-3">
              <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded bg-primary-soft text-primary text-xs font-semibold">
                <Shield className="h-3.5 w-3.5" aria-hidden="true" />
                Data Protection & Privacy Notice
              </div>
              <h1 className="text-3xl font-extrabold text-foreground tracking-tight">
                Privacy Policy
              </h1>
              <p className="text-foreground-muted text-base">
                This document describes the actual data processing behaviors, safeguards, and
                controls implemented within the {PRIVACY_PLACEHOLDERS.PLATFORM_NAME} on behalf of{" "}
                <span className="font-semibold text-foreground">
                  {PRIVACY_PLACEHOLDERS.INSTITUTION_NAME}
                </span>
                .
              </p>
            </div>

            {/* Section 1 */}
            <section id="overview" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground">
                1. Platform Purpose & Scope
              </h2>
              <p>
                The {PRIVACY_PLACEHOLDERS.PLATFORM_NAME} is an institutional analytics system built
                to help organizations measure workforce representation, pay equity parity, promotion
                velocity, and attrition risk patterns. The platform operates under multi-tenant
                isolation: data uploaded by one organization is completely separated and inaccessible
                to any other organization.
              </p>
            </section>

            {/* Section 2 */}
            <section id="collection" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground">
                2. Data We Collect & Process
              </h2>
              <p>The system ingests and processes only authorized workforce records, including:</p>
              <ul className="list-disc pl-5 space-y-1.5 text-foreground-muted">
                <li>
                  <strong className="text-foreground">Pseudonymised Identifiers:</strong> Internal
                  employee reference codes (e.g., EMP-1049). We do not collect direct personal
                  identifiers such as national identity numbers, home addresses, or personal phone
                  numbers.
                </li>
                <li>
                  <strong className="text-foreground">Organizational Attributes:</strong> Department,
                  division, job title, job level, tenure (years of service), and hire date.
                </li>
                <li>
                  <strong className="text-foreground">Demographic Categories:</strong> Gender and
                  ethnicity groupings for aggregate representation modeling.
                </li>
                <li>
                  <strong className="text-foreground">Employment Outcomes:</strong> Promotion history
                  flags, compensation ratios, and attrition status.
                </li>
              </ul>
            </section>

            {/* Section 3 */}
            <section id="access-roles" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground">
                3. Access Controls (Admin vs. Viewer)
              </h2>
              <p>Role-Based Access Control (RBAC) is strictly enforced on all data interfaces:</p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
                <div className="rounded-lg border border-border bg-surface p-4 space-y-2">
                  <h3 className="font-bold text-foreground text-sm flex items-center gap-2">
                    <Lock className="h-4 w-4 text-primary" aria-hidden="true" />
                    Administrator Role
                  </h3>
                  <ul className="text-xs text-foreground-muted space-y-1 list-disc pl-4">
                    <li>Upload and manage institutional datasets</li>
                    <li>Configure retention policies and privacy settings</li>
                    <li>Erase employee records and initiate deletion</li>
                    <li>Export sanitized aggregate institutional bundles</li>
                    <li>View machine learning explainability factors (if enabled)</li>
                  </ul>
                </div>

                <div className="rounded-lg border border-border bg-surface p-4 space-y-2">
                  <h3 className="font-bold text-foreground text-sm flex items-center gap-2">
                    <Eye className="h-4 w-4 text-primary" aria-hidden="true" />
                    Viewer Role
                  </h3>
                  <ul className="text-xs text-foreground-muted space-y-1 list-disc pl-4">
                    <li>View aggregate dashboard metrics and disparities</li>
                    <li>Inspect department-level trends with suppression applied</li>
                    <li>Strictly blocked from uploading datasets</li>
                    <li>Strictly blocked from accessing individual-level explanations</li>
                    <li>Blocked from system settings and data controls</li>
                  </ul>
                </div>
              </div>
            </section>

            {/* Section 4 */}
            <section id="suppression" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground">
                4. Small Group Privacy Floor (k &lt; 5 Suppression)
              </h2>
              <p>
                To prevent re-identification through small cohort intersection, the platform enforces
                an immutable privacy floor:
              </p>
              <div className="rounded-lg border border-border bg-canvas-subtle p-4 space-y-2">
                <p className="font-semibold text-foreground text-sm">
                  Suppression Invariant: Minimum Cohort Size = 5
                </p>
                <p className="text-xs text-foreground-muted">
                  Whenever an organizational, demographic, or intersectional sub-group contains
                  fewer than 5 individuals, its exact metrics, headcounts, and percentages are withheld
                  from all views and displays as{" "}
                  <code className="font-mono bg-surface px-1.5 py-0.5 rounded border border-border">
                    &lt; 5 (Suppressed)
                  </code>
                  . This threshold is immutable in the user interface and cannot be overridden by
                  administrators.
                </p>
              </div>
            </section>

            {/* Section 5 */}
            <section id="explainability" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground">
                5. Machine Learning & Individual Explanations
              </h2>
              <p>
                The platform utilizes predictive models strictly for decision support and risk factor
                analysis. Model outputs do not replace human judgment. Individual SHAP explanations
                are restricted to authorized Administrators only.
              </p>
              <p className="text-foreground-muted">
                Institutions maintain complete control: an Administrator may disable individual
                explanations organization-wide at any time via{" "}
                <Link href="/settings/privacy" className="text-primary underline">
                  Privacy Settings
                </Link>
                . When disabled, individual factor breakdowns are permanently inaccessible across the
                entire tenant.
              </p>
            </section>

            {/* Section 6 */}
            <section id="retention" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground">
                6. Data Retention & Automatic Purge
              </h2>
              <p>
                Organizations configure retention limits between 1 and 60 months (defaulting to 12
                months). An automated purge job executes on schedule to remove expired records.
              </p>
              <div className="rounded-lg border border-border bg-surface p-4 space-y-2">
                <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
                  <Clock className="h-4 w-4 text-primary" aria-hidden="true" />
                  Lifecycle Behavior
                </div>
                <p className="text-xs text-foreground-muted">
                  When retention expires, all underlying raw employee records, predictions, and
                  explanations are permanently purged from storage. Aggregate metrics are retained
                  only if the institutional toggle &quot;Keep aggregates after purge&quot; is
                  specifically enabled (default is OFF).
                </p>
              </div>
            </section>

            {/* Section 7 */}
            <section id="controls" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground">
                7. Your Data Controls (Export, Erase, Delete)
              </h2>
              <p>
                Administrators have complete self-service data management tools directly in the
                application:
              </p>
              <ul className="list-disc pl-5 space-y-2 text-foreground-muted">
                <li>
                  <strong className="text-foreground">Institution Data Export (ZIP):</strong> Generates
                  a bundle of dataset metadata, aggregate metrics, and alerts. Formula-injection
                  neutralization is applied to spreadsheet fields. Individual-level predictions and
                  explanations are strictly excluded.
                </li>
                <li>
                  <strong className="text-foreground">Single Dataset Deletion:</strong> Permanently
                  removes an ingested dataset, its employee rows, associated predictions, and
                  explanations, triggering a recomputation of aggregate metrics.
                </li>
                <li>
                  <strong className="text-foreground">Employee Record Erasure:</strong> Permanently
                  removes an employee record, their predictions, and SHAP values by reference ID.
                  The audit log records the erasure action with no personal data in the log entry.
                </li>
                <li>
                  <strong className="text-foreground">Institution Deletion (7-Day Cooling Off):</strong>{" "}
                  Requires typed confirmation of the institution name. An intentional 7-day
                  cooling-off window is initiated during which data is hidden from view and deletion
                  can be cancelled by an Administrator. After 7 days, a purge job deletes all
                  tenant records across all tables.
                </li>
              </ul>
            </section>

            {/* Section 8 */}
            <section id="security" className="space-y-3 scroll-mt-24">
              <h2 className="text-xl font-bold text-foreground">
                8. Storage & Cryptographic Protection
              </h2>
              <p>
                All data in transit is encrypted using TLS. Tenant data is isolated using foreign key
                isolation and tenant scoping verified on every database transaction. Immutable audit
                logging records security and administrative actions with HMAC integrity checks.
              </p>
            </section>

            {/* Section 9 */}
            <section id="contact" className="space-y-3 scroll-mt-24 border-t border-border pt-6">
              <h2 className="text-xl font-bold text-foreground">
                9. Contact Information
              </h2>
              <p>
                For questions regarding organizational data practices or privacy controls, please
                contact:
              </p>
              <div className="rounded-lg border border-border bg-surface p-4 text-xs space-y-1.5 text-foreground-muted">
                <p>
                  <strong className="text-foreground">Institution:</strong>{" "}
                  {PRIVACY_PLACEHOLDERS.INSTITUTION_NAME}
                </p>
                <p>
                  <strong className="text-foreground">Privacy Lead / DPO:</strong>{" "}
                  {PRIVACY_PLACEHOLDERS.DPO_CONTACT}
                </p>
                <p>
                  <strong className="text-foreground">Contact Email:</strong>{" "}
                  <a
                    href={`mailto:${PRIVACY_PLACEHOLDERS.CONTACT_EMAIL}`}
                    className="text-primary hover:underline"
                  >
                    {PRIVACY_PLACEHOLDERS.CONTACT_EMAIL}
                  </a>
                </p>
                <p>
                  <strong className="text-foreground">Mailing Address:</strong>{" "}
                  {PRIVACY_PLACEHOLDERS.MAILING_ADDRESS}
                </p>
                <p>
                  <strong className="text-foreground">Governing Jurisdiction:</strong>{" "}
                  {PRIVACY_PLACEHOLDERS.JURISDICTION}
                </p>
              </div>
            </section>
          </article>
        </div>
      </main>
    </div>
  );
}

