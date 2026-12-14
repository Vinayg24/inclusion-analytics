"use client";

import * as React from "react";
import {
  AlertTriangle,
  ArrowRight,
  BarChart3,
  CheckCircle,
  Database,
  Download,
  Info,
  Layers,
  Plus,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Type,
  Upload,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { IconButton } from "@/components/ui/icon-button";
import { Input } from "@/components/ui/input";
import { PasswordInput } from "@/components/ui/password-input";
import { Select } from "@/components/ui/select";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Modal } from "@/components/ui/modal";
import { Tooltip, TermTooltip } from "@/components/ui/tooltip";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/ui/empty-state";
import { Tab, TabList, TabPanel, Tabs } from "@/components/ui/tabs";
import { Pagination } from "@/components/ui/pagination";
import { ProgressBar } from "@/components/ui/progress-bar";
import { Alert } from "@/components/ui/alert";
import { StatTile } from "@/components/ui/stat-tile";
import { Sparkline } from "@/components/ui/sparkline";
import { SectionHeader } from "@/components/ui/section-header";
import { InsightBanner } from "@/components/ui/insight-banner";
import { ChartCard } from "@/components/ui/chart-card";
import { toast } from "@/hooks/use-toast";
import { BRAND_COLORS, OKABE_ITO_PALETTE, YELLOW_USAGE_RULES } from "@/lib/tokens";
import { PLAIN_LANGUAGE_COPY } from "@/lib/copy";

export default function DesignSystemPage() {
  const [isModalOpen, setIsModalOpen] = React.useState(false);
  const [currentPage, setCurrentPage] = React.useState(2);
  const [checkboxChecked, setCheckboxChecked] = React.useState(true);

  return (
    <AppShell
      breadcrumbs={[{ label: "Dashboard", href: "/dashboard" }, { label: "Design System" }]}
    >
      <div className="mx-auto flex max-w-6xl flex-col gap-10 pb-16">
        {/* Page Title & Intro */}
        <div className="flex flex-col gap-2">
          <div className="flex items-center gap-2">
            <span className="rounded-full bg-primary-soft px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wider text-primary">
              Component Specification
            </span>
            <span className="text-xs text-text-muted">WCAG 2.1 Level AA</span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-text-main md:text-3xl">
            Inclusion Analytics Design System & Visual QA
          </h1>
          <p className="max-w-3xl text-sm leading-relaxed text-text-muted md:text-base">
            Deliberate, trustworthy, and accessible component library designed specifically for HR
            administrators and institutional leadership evaluating sensitive diversity, equity, and
            pay-parity data.
          </p>
        </div>

        {/* ── 1. Color Palette, Elevation Levels & WCAG Contrast ── */}
        <section aria-labelledby="palette-heading" className="flex flex-col gap-4">
          <SectionHeader
            title="1. Brand Colors & Elevation Depth"
            description="Institutional palette with 3 distinct elevation levels (Canvas, Surface, Raised) ensuring dark mode is never a flat navy slab."
          />

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="flex flex-col gap-2 rounded-xl border border-border bg-surface p-4">
              <div
                className="shadow-xs h-16 w-full rounded-lg border border-black/10"
                style={{ backgroundColor: BRAND_COLORS.deepBlue }}
              />
              <div className="flex items-center justify-between text-sm font-semibold text-text-main">
                <span>Deep Blue</span>
                <code className="font-mono text-xs">{BRAND_COLORS.deepBlue}</code>
              </div>
              <p className="text-xs text-text-muted">Primary interactive surfaces & sidebar</p>
              <span className="text-xs font-medium text-success">Contrast: 7.32:1 (AAA)</span>
            </div>

            <div className="flex flex-col gap-2 rounded-xl border border-border bg-surface p-4">
              <div
                className="shadow-xs h-16 w-full rounded-lg border border-border"
                style={{ backgroundColor: BRAND_COLORS.warmCream }}
              />
              <div className="flex items-center justify-between text-sm font-semibold text-text-main">
                <span>Warm Cream</span>
                <code className="font-mono text-xs">{BRAND_COLORS.warmCream}</code>
              </div>
              <p className="text-xs text-text-muted">Base canvas in light mode</p>
              <span className="text-xs font-medium text-success">Contrast: 12.98:1 (AAA)</span>
            </div>

            <div className="flex flex-col gap-2 rounded-xl border border-border bg-surface p-4">
              <div
                className="shadow-xs h-16 w-full rounded-lg border border-black/10"
                style={{ backgroundColor: BRAND_COLORS.electricYellow }}
              />
              <div className="flex items-center justify-between text-sm font-semibold text-text-main">
                <span>Electric Yellow</span>
                <code className="font-mono text-xs">{BRAND_COLORS.electricYellow}</code>
              </div>
              <p className="text-xs text-text-muted">Accent fill on blue/dark only</p>
              <span className="text-xs font-medium text-success">Navy on Yellow: 6.30:1 (AA)</span>
            </div>
          </div>

          {/* Three Elevation Levels Callout */}
          <div className="grid grid-cols-1 gap-4 pt-2 md:grid-cols-3">
            <div className="flex flex-col gap-1 rounded-xl border border-border bg-canvas p-4">
              <span className="text-xs font-semibold uppercase tracking-wider text-text-muted">
                Level 1: Canvas
              </span>
              <p className="text-sm font-bold text-text-main">Page Background</p>
              <p className="text-xs text-text-muted">
                Light: <code className="font-mono">#FFF0D5</code> | Dark:{" "}
                <code className="font-mono">#0A1B2C</code>
              </p>
            </div>
            <div className="shadow-xs flex flex-col gap-1 rounded-xl border border-border bg-surface p-4">
              <span className="text-xs font-semibold uppercase tracking-wider text-text-muted">
                Level 2: Surface
              </span>
              <p className="text-sm font-bold text-text-main">Cards & Content Panels</p>
              <p className="text-xs text-text-muted">
                Light: <code className="font-mono">#FFFBF2</code> | Dark:{" "}
                <code className="font-mono">#12293F</code>
              </p>
            </div>
            <div className="flex flex-col gap-1 rounded-xl border border-border bg-surface-elevated p-4 shadow-md">
              <span className="text-xs font-semibold uppercase tracking-wider text-text-muted">
                Level 3: Raised
              </span>
              <p className="text-sm font-bold text-text-main">Dark Sidebar, Modals, Menus</p>
              <p className="text-xs text-text-muted">
                Light: <code className="font-mono">#FFFFFF</code> | Dark:{" "}
                <code className="font-mono">#1A3654</code>
              </p>
            </div>
          </div>

          {/* Yellow Rules Callout */}
          <Alert variant="warning" title="Strict Rules for Electric Yellow (#F5E500)">
            <ul className="mt-1 list-inside list-disc space-y-1 text-xs">
              {YELLOW_USAGE_RULES.map((rule, idx) => (
                <li key={idx}>{rule}</li>
              ))}
            </ul>
          </Alert>
        </section>

        {/* ── 2. Typography Scale ── */}
        <section aria-labelledby="typography-heading" className="flex flex-col gap-4">
          <SectionHeader
            title="2. Typographic Scale & Editorial Hierarchy"
            description="Clear institutional hierarchy: Anton display font for high-impact hero titles and big KPI numerals; Inter for dense UI tables, forms, and reading copy."
          />

          <div className="divide-border/60 flex flex-col divide-y rounded-xl border border-border bg-surface p-5">
            <div className="flex flex-col justify-between gap-2 py-3 sm:flex-row sm:items-baseline">
              <span className="w-36 font-mono text-xs uppercase text-text-muted">Hero Display</span>
              <span className="font-display text-4xl uppercase tracking-tight text-text-main sm:text-5xl">
                INCLUSION ANALYTICS
              </span>
              <span className="font-mono text-xs text-text-muted">Anton / Clamp 2.5–5rem</span>
            </div>

            <div className="flex flex-col justify-between gap-2 py-3 sm:flex-row sm:items-baseline">
              <span className="w-36 font-mono text-xs uppercase text-text-muted">Page Title</span>
              <span className="text-3xl font-bold tracking-tight text-text-main">
                Diversity & Pay-Equity Overview
              </span>
              <span className="font-mono text-xs text-text-muted">Inter / 30px Bold</span>
            </div>

            <div className="flex flex-col justify-between gap-2 py-3 sm:flex-row sm:items-baseline">
              <span className="w-36 font-mono text-xs uppercase text-text-muted">
                Section Header
              </span>
              <span className="text-xl font-semibold text-text-main">
                Departmental Representation Snapshot
              </span>
              <span className="font-mono text-xs text-text-muted">Inter / 20px SemiBold</span>
            </div>

            <div className="flex flex-col justify-between gap-2 py-3 sm:flex-row sm:items-baseline">
              <span className="w-36 font-mono text-xs uppercase text-text-muted">Card Title</span>
              <span className="text-base font-semibold text-text-main">
                Executive Leadership Cohort
              </span>
              <span className="font-mono text-xs text-text-muted">Inter / 16px SemiBold</span>
            </div>

            <div className="flex flex-col justify-between gap-2 py-3 sm:flex-row sm:items-baseline">
              <span className="w-36 font-mono text-xs uppercase text-text-muted">
                Body & Reading
              </span>
              <span className="max-w-xl text-sm text-text-main sm:text-base">
                Differential privacy suppression automatically protects cohorts with fewer than 5
                employees.
              </span>
              <span className="font-mono text-xs text-text-muted">Inter / 14–16px Regular</span>
            </div>

            <div className="flex flex-col justify-between gap-2 py-3 sm:flex-row sm:items-baseline">
              <span className="w-36 font-mono text-xs uppercase text-text-muted">
                Caption & Label
              </span>
              <span className="text-xs text-text-muted">
                Last published baseline: November 14, 2026
              </span>
              <span className="font-mono text-xs text-text-muted">Inter / 12px Regular</span>
            </div>
          </div>
        </section>

        {/* ── 3. High-Impact Overhaul Components (StatTile, Sparkline, InsightBanner) ── */}
        <section aria-labelledby="new-components-heading" className="flex flex-col gap-4">
          <SectionHeader
            title="3. New Analytical Components"
            description="StatTile with Anton display numerals, SVG Sparklines, InsightBanner, and ChartCard."
          />

          {/* Insight Banner Preview */}
          <InsightBanner
            headline="Institutional Baseline Established: 1,500 active employee records verified."
            description="Engineering and Business departments exhibit promotion and pay differences requiring review."
            action={<Button size="sm">Review Details</Button>}
          />

          {/* 4 StatTiles Grid */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatTile
              title={PLAIN_LANGUAGE_COPY.totalRecords.label}
              tooltipDefinition={PLAIN_LANGUAGE_COPY.totalRecords.tooltip}
              value="1,500"
              subtitle="Validated baseline snapshot"
              trendLabel="+8% YoY"
              trendVariant="success"
              sparklineData={[1380, 1420, 1450, 1475, 1500]}
              icon={<Database className="h-4 w-4" />}
            />

            <StatTile
              title={PLAIN_LANGUAGE_COPY.genderBalance.label}
              tooltipDefinition={PLAIN_LANGUAGE_COPY.genderBalance.tooltip}
              value="0.91"
              subtitle="Target parity: 1.00"
              trendLabel="9% median gap"
              trendVariant="warning"
              sparklineData={[0.85, 0.87, 0.88, 0.89, 0.91]}
              icon={<BarChart3 className="h-4 w-4" />}
            />

            <StatTile
              title={PLAIN_LANGUAGE_COPY.privacyThreshold.label}
              tooltipDefinition={PLAIN_LANGUAGE_COPY.privacyThreshold.tooltip}
              value="< 5"
              subtitle="Differential privacy enabled"
              trendLabel="k ≥ 5 active"
              trendVariant="success"
              icon={<ShieldCheck className="h-4 w-4" />}
            />

            <StatTile
              title={PLAIN_LANGUAGE_COPY.gapsToReview.label}
              tooltipDefinition={PLAIN_LANGUAGE_COPY.gapsToReview.tooltip}
              value="3"
              subtitle="Promotion & pay flags"
              trendLabel="Action needed"
              trendVariant="danger"
              sparklineData={[5, 4, 4, 3, 3]}
              icon={<ShieldAlert className="h-4 w-4" />}
            />
          </div>

          {/* ChartCard with Table Toggle */}
          <ChartCard
            title="Promotion Velocity by Demographic Group"
            takeaway="Under-represented cohorts advance 1.4 years slower to Associate Professor rank."
            tableContent={
              <TableContainer>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Cohort</TableHead>
                      <TableHead className="text-right">Headcount</TableHead>
                      <TableHead className="text-right">Avg Tenure (Years)</TableHead>
                      <TableHead>Status</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    <TableRow>
                      <TableCell className="font-semibold text-text-main">Female Cohort</TableCell>
                      <TableCell className="text-right tabular-nums">720</TableCell>
                      <TableCell className="text-right tabular-nums">4.8</TableCell>
                      <TableCell>
                        <Badge variant="warning" dot>
                          Promotion Gap
                        </Badge>
                      </TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-semibold text-text-main">Male Cohort</TableCell>
                      <TableCell className="text-right tabular-nums">720</TableCell>
                      <TableCell className="text-right tabular-nums">3.4</TableCell>
                      <TableCell>
                        <Badge variant="success" dot>
                          Benchmark
                        </Badge>
                      </TableCell>
                    </TableRow>
                  </TableBody>
                </Table>
              </TableContainer>
            }
          >
            <div className="bg-canvas/40 rounded-xl border border-border p-4 py-8 text-center">
              <BarChart3 className="mx-auto mb-2 h-10 w-10 text-primary" />
              <p className="text-sm font-semibold text-text-main">Visual Chart View Active</p>
              <p className="text-xs text-text-muted">
                Click &quot;View as table&quot; to toggle accessible data view.
              </p>
            </div>
          </ChartCard>
        </section>

        {/* ── 4. Buttons & Micro-Interactions ── */}
        <section aria-labelledby="buttons-heading" className="flex flex-col gap-4">
          <SectionHeader
            title="4. Buttons & Interactive Variants"
            description="Buttons use a 44px min touch target, pressed scale (0.98), and 150ms ease-out timing."
          />

          <div className="flex flex-wrap items-center gap-4 rounded-xl border border-border bg-surface p-5">
            <Button variant="primary">Primary Button</Button>
            <Button variant="secondary">Secondary Button</Button>
            <Button variant="ghost">Ghost Button</Button>
            <Button variant="danger">Destructive Action</Button>
            <Button variant="highlight" rightIcon={<ArrowRight className="h-4 w-4" />}>
              Highlight Action
            </Button>
            <Button variant="pill" size="pill">
              Pill CTA (Hero)
            </Button>
          </div>
        </section>

        {/* ── 5. Status Badges (Dot & Icon Variants) ── */}
        <section aria-labelledby="badges-heading" className="flex flex-col gap-4">
          <SectionHeader
            title="5. Status Badges & Pill-Dot Style"
            description="Badges never use color alone; they pair text with SVG icons or a clear 6px status dot."
          />

          <div className="flex flex-wrap items-center gap-3 rounded-xl border border-border bg-surface p-5">
            <Badge variant="success" dot>
              Active Baseline
            </Badge>
            <Badge variant="warning" dot>
              Pay Gap Detected
            </Badge>
            <Badge variant="danger" dot>
              Action Required
            </Badge>
            <Badge variant="primary" dot>
              Differential Privacy Active
            </Badge>
            <Badge variant="default" dot>
              Small Group Hidden
            </Badge>
            <Badge variant="highlight">Institutional Benchmark</Badge>
          </div>
        </section>

        {/* ── 6. Plain Language Copy Dictionary ── */}
        <section aria-labelledby="copy-heading" className="flex flex-col gap-4">
          <SectionHeader
            title="6. Plain Language Governance Dictionary"
            description="All technical jargon replaced with reassuring, plain words; technical terms accessible in interactive tooltips."
          />

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {Object.entries(PLAIN_LANGUAGE_COPY).map(([key, item]) => (
              <div
                key={key}
                className="shadow-2xs flex flex-col gap-1.5 rounded-xl border border-border bg-surface p-4"
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold text-text-main">{item.label}</span>
                  <TermTooltip
                    term={
                      <code className="rounded bg-primary-soft px-1.5 py-0.5 font-mono text-xs text-primary">
                        {item.technicalTerm}
                      </code>
                    }
                    definition={item.tooltip}
                  />
                </div>
                <p className="text-xs text-text-muted">{item.subtitle}</p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </AppShell>
  );
}
