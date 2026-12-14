import * as React from "react";
import Link from "next/link";
import { ArrowRight, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";

export function LandingCta() {
  return (
    <section
      aria-label="Get Started"
      className="relative w-full overflow-hidden bg-[#07518A] py-20 text-[#FFF0D5] lg:py-28"
    >
      {/* Background architectural pattern */}
      <div
        className="pointer-events-none absolute inset-0 opacity-10"
        style={{
          backgroundImage:
            "linear-gradient(#FFF0D5 1px, transparent 1px), linear-gradient(90deg, #FFF0D5 1px, transparent 1px)",
          backgroundSize: "48px 48px",
        }}
        aria-hidden="true"
      />

      {/* Decorative Electric Yellow Accent Ring */}
      <div
        className="pointer-events-none absolute -bottom-16 -right-16 h-80 w-80 rounded-full border-8 border-[#F5E500]/20"
        aria-hidden="true"
      />

      <div className="relative z-10 mx-auto flex max-w-5xl flex-col items-center px-4 text-center sm:px-6 lg:px-8">
        <div className="mb-6 inline-flex items-center gap-2 rounded-full bg-[#0A5C9B] px-3 py-1.5 font-mono text-xs uppercase text-[#B3D1E8]">
          <ShieldCheck className="h-4 w-4 text-[#F5E500]" aria-hidden="true" />
          <span>Institutional Pilot Program</span>
        </div>

        <h2 className="max-w-4xl font-display text-4xl uppercase leading-[0.92] tracking-tight text-[#FFF0D5] sm:text-6xl lg:text-7xl">
          READY TO AUDIT EQUITY WITH CONFIDENCE?
        </h2>

        {/* Decorative Yellow Bar */}
        <div className="my-6 h-1.5 w-24 rounded-full bg-[#F5E500]" aria-hidden="true" />

        <p className="mb-8 max-w-2xl font-sans text-base leading-relaxed text-[#B3D1E8] sm:text-lg">
          Join universities and enterprise organizations using privacy-preserving analytics to
          uncover pay gaps, track retention equity, and explain systemic disparity drivers.
        </p>

        <div className="flex flex-col items-center gap-4 sm:flex-row">
          <Link href="/register" tabIndex={-1}>
            <Button
              variant="pill"
              size="pill"
              rightIcon={<ArrowRight className="h-4 w-4" aria-hidden="true" />}
            >
              Start free trial
            </Button>
          </Link>
          <Link
            href="/login"
            className="inline-flex min-h-[44px] items-center justify-center rounded px-6 text-sm font-medium text-[#FFF0D5] underline-offset-4 hover:text-[#F5E500] hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]"
          >
            Sign in to your institution
          </Link>
        </div>
      </div>
    </section>
  );
}
