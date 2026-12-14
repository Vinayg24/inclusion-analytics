"use client";

import * as React from "react";
import Image from "next/image";
import Link from "next/link";
import { ArrowRight, BarChart2, Shield } from "lucide-react";
import { Button } from "@/components/ui/button";

interface LandingHeroProps {
  useImageCutout?: boolean;
}

export function LandingHero({ useImageCutout = true }: LandingHeroProps) {
  const [imageFailed, setImageFailed] = React.useState(!useImageCutout);

  return (
    <section
      aria-label="Hero Overview"
      className="relative flex min-h-[90vh] w-full flex-col justify-between overflow-hidden bg-[#07518A] pb-12 pt-6 text-[#FFF0D5] lg:min-h-[92vh] lg:pb-16 lg:pt-10"
    >
      {/* ── Background Subtle Grid Lines (Architectural/Institutional Poster feel) ── */}
      <div
        className="pointer-events-none absolute inset-0 opacity-10"
        style={{
          backgroundImage:
            "linear-gradient(#FFF0D5 1px, transparent 1px), linear-gradient(90deg, #FFF0D5 1px, transparent 1px)",
          backgroundSize: "64px 64px",
        }}
        aria-hidden="true"
      />

      {/* ── Top Meta Bar: Edition Tag & Status Badge ── */}
      <div className="relative z-20 mx-auto flex w-full max-w-7xl items-center justify-between border-b border-[#0A5C9B]/50 px-4 pb-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-2">
          <span className="flex h-2.5 w-2.5 animate-pulse rounded-full bg-[#F5E500] motion-reduce:animate-none" />
          <span className="font-mono text-xs uppercase tracking-widest text-[#B3D1E8]">
            Phase 2 Metrics Active
          </span>
        </div>
        <div className="font-mono text-xs font-semibold uppercase tracking-widest text-[#FFF0D5]/90 sm:text-sm">
          No. 01 / Inclusion Analytics
        </div>
      </div>

      {/* ── Center Hero Container with Layered Typography ── */}
      <div className="relative z-10 mx-auto my-auto w-full max-w-7xl px-4 py-8 sm:px-6 lg:px-8 lg:py-12">
        <div className="grid grid-cols-1 items-center gap-8 lg:grid-cols-12">
          {/* Left Column: Headline and Contextual Call to Action */}
          <div className="flex flex-col justify-center lg:col-span-8">
            {/* Real <h1> Display Headline: Staggered slide up */}
            <h1 className="select-none font-display text-poster-xl uppercase leading-[0.88] tracking-tight text-[#FFF0D5]">
              <span className="block animate-poster-slide-1 motion-reduce:transform-none motion-reduce:opacity-100">
                SEE EVERY
              </span>
              <span className="block animate-poster-slide-2 text-[#FFF0D5] motion-reduce:transform-none motion-reduce:opacity-100">
                VOICE.
              </span>
            </h1>

            {/* Decorative Electric Yellow Underline Bar (Yellow rule: aria-hidden accent on deep blue) */}
            <div
              className="my-6 h-2 w-28 animate-poster-slide-3 rounded-full bg-[#F5E500] motion-reduce:transform-none motion-reduce:opacity-100"
              aria-hidden="true"
            />

            {/* Supporting Copy & Action Row */}
            <div className="flex flex-col justify-between gap-6 pt-2 sm:flex-row sm:items-end">
              <p className="max-w-md text-base leading-relaxed text-[#B3D1E8] sm:text-lg">
                Empower university leaders and HR executives with automated representation ratios,
                unadjusted pay equity audits, and explainable ML insights—with provable privacy
                suppression.
              </p>

              <div className="flex shrink-0 flex-col items-stretch gap-4 sm:flex-row sm:items-center">
                <Link href="/register" tabIndex={-1}>
                  <Button
                    variant="pill"
                    size="pill"
                    className="w-full sm:w-auto"
                    rightIcon={<ArrowRight className="h-4 w-4" aria-hidden="true" />}
                  >
                    Start free trial
                  </Button>
                </Link>
                <a
                  href="#how-it-works"
                  className="inline-flex min-h-[44px] items-center justify-center rounded px-4 text-sm font-medium text-[#FFF0D5] underline-offset-4 hover:text-[#F5E500] hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]"
                >
                  How it works
                </a>
              </div>
            </div>
          </div>

          {/* Right Column: Layered Cutout Image or Intentional Data Motif */}
          <div className="relative flex items-center justify-center lg:col-span-4 lg:justify-end">
            {!imageFailed ? (
              <div className="relative z-20 h-[420px] w-full max-w-[340px] animate-poster-fade motion-reduce:opacity-100 sm:h-[480px] sm:max-w-[400px] lg:h-[580px] lg:max-w-none">
                {/* Visual Backdrop: Electric Yellow Circle Element behind cutout */}
                <div
                  className="absolute -right-6 -top-6 -z-10 h-56 w-56 rounded-full bg-[#F5E500] opacity-90 blur-0 sm:h-72 sm:w-72"
                  aria-hidden="true"
                />

                {/* Gradient Shadow Under Cutout to ensure >= 4.5:1 contrast behind any text overlap */}
                <div
                  className="pointer-events-none absolute inset-0 z-10 bg-gradient-to-t from-[#07518A] via-transparent to-transparent"
                  aria-hidden="true"
                />

                <Image
                  src="/images/hero-person.svg"
                  alt="Institutional diversity officer reviewing equity data"
                  width={800}
                  height={1000}
                  priority
                  onError={() => setImageFailed(true)}
                  className="h-full w-full select-none object-contain object-bottom drop-shadow-2xl"
                />
              </div>
            ) : (
              /* Fallback Graphic: Intentional Geometric Data-Visual Poster Motif */
              <div
                data-testid="hero-fallback-motif"
                className="relative flex h-[380px] w-full max-w-[380px] flex-col justify-between overflow-hidden rounded-2xl border border-[#B3D1E8]/20 bg-[#0A5C9B]/50 p-8 shadow-2xl"
              >
                {/* Yellow geometric circle */}
                <div
                  className="absolute -right-10 -top-10 flex h-48 w-48 items-end justify-start rounded-full bg-[#F5E500] p-8 font-display text-4xl text-[#07518A]"
                  aria-hidden="true"
                >
                  5+
                </div>

                <div className="z-10">
                  <div className="mb-4 flex h-10 w-10 items-center justify-center rounded bg-[#FFF0D5] font-bold text-[#07518A] shadow-md">
                    <Shield className="h-6 w-6" aria-hidden="true" />
                  </div>
                  <span className="font-mono text-xs uppercase tracking-widest text-[#B3D1E8]">
                    Data Integrity Protocol
                  </span>
                  <h2 className="mt-1 font-display text-2xl uppercase text-[#FFF0D5]">
                    Zero Subgroup Exposure
                  </h2>
                </div>

                {/* SVG Concentric Benchmark Graphic */}
                <div className="z-10 space-y-3 border-t border-[#0A5C9B] pt-6">
                  <div className="flex items-center justify-between text-xs text-[#B3D1E8]">
                    <span>Representation Ratio</span>
                    <span className="font-mono font-bold text-[#F5E500]">1.00 Balanced</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-[#053459]">
                    <div className="h-full w-4/5 rounded-full bg-[#F5E500]" />
                  </div>
                  <div className="flex items-center justify-between text-xs text-[#B3D1E8]">
                    <span>Privacy Masking</span>
                    <span className="font-mono font-bold text-emerald-400">Protected</span>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* ── Bottom Section Divider: Decorative Pill Tag Bar ── */}
      <div className="relative z-10 mx-auto flex w-full max-w-7xl flex-wrap items-center justify-between gap-4 px-4 pt-4 font-mono text-xs uppercase tracking-wider text-[#B3D1E8]/80 sm:px-6 lg:px-8">
        <span>WCAG 2.1 Level AA</span>
        <span>Row-Level Tenant Isolation</span>
        <span>Explainable SHAP Drivers</span>
      </div>
    </section>
  );
}
