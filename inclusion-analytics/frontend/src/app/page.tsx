import * as React from "react";
import type { Metadata } from "next";
import { SkipLink } from "@/components/layout/skip-link";
import { LandingNav } from "@/components/landing/landing-nav";
import { LandingHero } from "@/components/landing/landing-hero";
import { StatStrip } from "@/components/landing/stat-strip";
import { FeaturesSection } from "@/components/landing/features-section";
import { HowItWorksSection } from "@/components/landing/how-it-works-section";
import { PrivacyBand } from "@/components/landing/privacy-band";
import { LandingCta } from "@/components/landing/landing-cta";
import { LandingFooter } from "@/components/landing/landing-footer";

export const metadata: Metadata = {
  title: "Inclusion Analytics — Actionable Equity Without Compromising Privacy",
  description:
    "Auditable institutional diversity and pay-equity platform empowering universities and enterprise leaders with automated representation ratios, pay gap audits, and explainable ML insights.",
};

export default function LandingPage() {
  return (
    <div className="flex min-h-screen flex-col bg-canvas text-text-main selection:bg-primary-soft selection:text-primary">
      {/* Skip link for keyboard accessibility */}
      <SkipLink targetId="main-content" />

      {/* Sticky top navigation */}
      <LandingNav />

      {/* Main Landmark */}
      <main id="main-content" tabIndex={-1} className="flex-1 focus:outline-none">
        {/* Poster Mode Hero Section */}
        <LandingHero />

        {/* Dynamic Numerical Stat Strip */}
        <StatStrip />

        {/* Core Pillars: Measure, Explain, Protect */}
        <FeaturesSection />

        {/* How It Works Sequential Workflow */}
        <HowItWorksSection />

        {/* Statistical Privacy & Honest Trust Commitments */}
        <PrivacyBand />

        {/* Final High-Impact Call to Action Band */}
        <LandingCta />
      </main>

      {/* Minimal Footer with Accessibility & Compliance Badges */}
      <LandingFooter />
    </div>
  );
}
