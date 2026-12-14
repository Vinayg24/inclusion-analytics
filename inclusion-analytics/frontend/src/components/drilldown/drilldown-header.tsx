"use client";

import * as React from "react";
import Link from "next/link";
import { ChevronDown, ChevronRight, HelpCircle, Info, Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { MetricDefinitionConfig } from "@/types/drilldown";

export interface DrilldownHeaderProps {
  config: MetricDefinitionConfig;
}

export function DrilldownHeader({ config }: DrilldownHeaderProps) {
  const [isOpen, setIsOpen] = React.useState(false);
  const contentId = `how-to-read-${config.id}`;

  return (
    <header className="space-y-4">
      {/* Breadcrumbs Navigation */}
      <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs text-text-muted">
        <Link
          href="/dashboard"
          className="-mx-1 rounded px-1 transition-colors hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
        >
          Home
        </Link>
        <ChevronRight className="h-3 w-3 shrink-0" aria-hidden="true" />
        <Link
          href="/dashboard"
          className="-mx-1 rounded px-1 transition-colors hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
        >
          Overview
        </Link>
        <ChevronRight className="h-3 w-3 shrink-0" aria-hidden="true" />
        <span aria-current="page" className="font-semibold text-text-main">
          {config.title}
        </span>
      </nav>

      {/* Main Title Band */}
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="font-sans text-2xl font-extrabold tracking-tight text-text-main md:text-3xl">
              {config.title} Breakdown
            </h1>
            <Badge variant="primary" size="sm" className="hidden sm:inline-flex">
              Core Metric
            </Badge>
          </div>
          <p className="mt-1 max-w-3xl text-sm leading-relaxed text-text-muted">
            {config.summarySentence}
          </p>
        </div>

        {/* Collapsible Trigger */}
        <button
          type="button"
          aria-expanded={isOpen}
          aria-controls={contentId}
          onClick={() => setIsOpen((prev) => !prev)}
          className="bg-primary-soft/60 border-primary/20 inline-flex min-h-[44px] items-center gap-2 self-start rounded-lg border px-3.5 py-2 text-xs font-semibold text-primary transition-all hover:bg-primary-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary md:self-center"
        >
          <HelpCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>How to read this metric</span>
          <ChevronDown
            className={`h-4 w-4 shrink-0 transition-transform duration-200 ${
              isOpen ? "rotate-180" : ""
            }`}
            aria-hidden="true"
          />
        </button>
      </div>

      {/* Collapsible Worked Example Accordion */}
      {isOpen && (
        <section
          id={contentId}
          aria-label={`Detailed guide for ${config.title}`}
          className="border-primary/30 shadow-xs animate-in fade-in slide-in-from-top-2 space-y-4 rounded-xl border bg-surface p-5 duration-200 md:p-6"
        >
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
            {/* Left: Definition & Interpretation */}
            <div className="space-y-3">
              <h2 className="flex items-center gap-2 text-sm font-bold text-text-main">
                <Info className="h-4 w-4 text-primary" aria-hidden="true" />
                <span>Plain-Language Definition & Target</span>
              </h2>
              <p className="text-xs leading-relaxed text-text-muted">{config.definition}</p>
              <div className="bg-surface-elevated/60 border-border/80 space-y-2 rounded-lg border p-3 text-xs">
                <div className="flex items-start gap-2">
                  <span className="w-24 shrink-0 font-semibold text-text-main">Parity Target:</span>
                  <span className="text-text-muted">{config.interpretation.parity}</span>
                </div>
                <div className="flex items-start gap-2">
                  <span className="w-24 shrink-0 font-semibold text-success">Favorable:</span>
                  <span className="text-text-muted">{config.interpretation.favorable}</span>
                </div>
                <div className="flex items-start gap-2">
                  <span className="w-24 shrink-0 font-semibold text-danger">Disparity:</span>
                  <span className="text-text-muted">{config.interpretation.unfavorable}</span>
                </div>
              </div>
            </div>

            {/* Right: Worked Example from Real Institutional Data */}
            <div className="space-y-3">
              <h2 className="flex items-center gap-2 text-sm font-bold text-text-main">
                <Sparkles className="h-4 w-4 text-accent" aria-hidden="true" />
                <span>Worked Example from Institutional Data</span>
              </h2>
              <p className="text-xs text-text-muted">{config.workedExample.context}</p>
              <div className="space-y-1.5 rounded-lg border border-border bg-canvas p-3 font-mono text-xs">
                <div className="text-text-muted">A: {config.workedExample.cohortA}</div>
                <div className="text-text-muted">B: {config.workedExample.cohortB}</div>
                <div className="border-border/60 border-t pt-1 font-bold text-primary">
                  {config.workedExample.calculation}
                </div>
                <div className="font-semibold text-success">
                  Result = {config.workedExample.result}
                </div>
              </div>
              <p className="font-sans text-xs italic text-text-main">
                &ldquo;{config.workedExample.interpretation}&rdquo;
              </p>
            </div>
          </div>
        </section>
      )}
    </header>
  );
}
