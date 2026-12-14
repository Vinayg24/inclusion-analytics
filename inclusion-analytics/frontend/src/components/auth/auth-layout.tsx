import * as React from "react";
import Link from "next/link";
import { Database, HelpCircle, ShieldCheck, Sparkles } from "lucide-react";
import { ThemeToggle } from "@/components/layout/theme-toggle";

export interface AuthLayoutProps {
  children: React.ReactNode;
  subtitle?: string;
}

export function AuthLayout({ children, subtitle }: AuthLayoutProps) {
  return (
    <div className="flex min-h-screen w-full flex-col bg-canvas text-text-main selection:bg-primary-soft selection:text-primary lg:flex-row">
      {/* ── Left Institutional Trust Panel (Desktop Only) ── */}
      <aside
        aria-label="Platform Overview and Security Commitments"
        className="relative hidden select-none flex-col justify-between overflow-hidden bg-[#07518A] p-12 text-[#FFF0D5] lg:flex lg:w-5/12 xl:w-1/2 xl:p-16"
      >
        {/* Brand header */}
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded bg-[#F5E500] font-extrabold text-[#07518A] shadow-sm">
            <ShieldCheck className="h-6 w-6" aria-hidden="true" />
          </div>
          <div className="flex flex-col">
            <span className="text-xl font-bold tracking-tight text-[#FFF0D5]">Inclusion</span>
            <span className="text-xs font-normal uppercase tracking-widest text-[#B3D1E8]">
              Analytics Platform
            </span>
          </div>
        </div>

        {/* Center value statement with Electric Yellow accent element */}
        <div className="my-auto max-w-lg space-y-6">
          <div className="space-y-3">
            <h1 className="font-display text-4xl uppercase leading-[0.95] tracking-tight text-[#FFF0D5] xl:text-5xl">
              Actionable Equity, Without Compromising Privacy.
            </h1>
            {/* The Inviolable Electric Yellow Rule: Used strictly as a decorative bar on deep blue */}
            <div className="h-2 w-20 rounded-full bg-[#F5E500]" aria-hidden="true" />
          </div>

          <p className="text-base leading-relaxed text-[#B3D1E8]">
            A secure multi-tenant analytics platform empowering universities and enterprise
            institutions to audit diversity benchmarks, close pay disparities, and review
            explainable ML insights.
          </p>

          {/* 3 Verified Trust Points with SVG Icons */}
          <div className="space-y-4 border-t border-[#054270] pt-4">
            <div className="flex items-start gap-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded bg-[#0A5C9B] text-[#F5E500]">
                <ShieldCheck className="h-5 w-5" aria-hidden="true" />
              </div>
              <div className="text-sm">
                <p className="font-semibold text-[#FFF0D5]">
                  Small groups are automatically protected
                </p>
                <p className="mt-0.5 text-xs text-[#B3D1E8]">
                  Subgroups smaller than 5 individuals are suppressed with secondary cell masking to
                  prevent reverse calculation.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded bg-[#0A5C9B] text-[#F5E500]">
                <Sparkles className="h-5 w-5" aria-hidden="true" />
              </div>
              <div className="text-sm">
                <p className="font-semibold text-[#FFF0D5]">Every prediction is explained</p>
                <p className="mt-0.5 text-xs text-[#B3D1E8]">
                  Auditable machine learning with SHAP transparency highlights concrete equity
                  drivers.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded bg-[#0A5C9B] text-[#F5E500]">
                <Database className="h-5 w-5" aria-hidden="true" />
              </div>
              <div className="text-sm">
                <p className="font-semibold text-[#FFF0D5]">Your data stays isolated</p>
                <p className="mt-0.5 text-xs text-[#B3D1E8]">
                  Strict row-level tenant partitioning prevents datasets from mixing across
                  institutions.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Footer info */}
        <div className="flex items-center justify-between border-t border-[#054270] pt-6 text-xs text-[#B3D1E8]">
          <span>Institutional Partitioning</span>
          <span>WCAG 2.1 Level AA</span>
        </div>
      </aside>

      {/* ── Right Form Container (Desktop & Mobile) ── */}
      <main className="flex flex-1 flex-col justify-between overflow-y-auto p-4 sm:p-8 lg:p-12 xl:p-16">
        {/* Top bar with Theme Toggle */}
        <div className="mx-auto flex w-full max-w-xl items-center justify-between pb-4">
          {/* Mobile brand header */}
          <div className="flex items-center gap-2 lg:hidden">
            <div className="flex h-8 w-8 items-center justify-center rounded bg-[#07518A] font-bold text-[#F5E500]">
              <ShieldCheck className="h-5 w-5" aria-hidden="true" />
            </div>
            <span className="text-sm font-bold text-text-main">Inclusion Analytics</span>
          </div>

          <div className="ml-auto flex items-center gap-2">
            <ThemeToggle />
          </div>
        </div>

        {/* Form Card */}
        <div className="mx-auto my-auto w-full max-w-xl py-4">{children}</div>

        {/* Bottom footer links */}
        <footer className="mx-auto w-full max-w-xl pt-6 text-center text-xs text-text-muted">
          <p>© 2026 Inclusion Analytics Platform. All rights reserved.</p>
        </footer>
      </main>
    </div>
  );
}
