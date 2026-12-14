import * as React from "react";
import { BarChart3, ShieldCheck, Sparkles } from "lucide-react";

interface FeatureCard {
  id: string;
  title: string;
  category: string;
  description: string;
  details: string[];
  icon: React.ReactNode;
}

const FEATURES: FeatureCard[] = [
  {
    id: "measure",
    title: "MEASURE",
    category: "Four Core Benchmarks",
    description:
      "Automated computation of representation ratios, unadjusted & within-level pay gaps, and cohort departure rates across all departments.",
    details: [
      "Unit vs. institutional representation parity",
      "Pay equity controlling for job level",
      "Promotion rate disparities in percentage points",
    ],
    icon: <BarChart3 className="h-8 w-8 text-[#07518A]" aria-hidden="true" />,
  },
  {
    id: "explain",
    title: "EXPLAIN",
    category: "Transparent Machine Learning",
    description:
      "Pinpoint systemic drivers behind retention and pay disparities using auditable SHAP interpretability values instead of opaque black-box scores.",
    details: [
      "Every prediction is mathematically explained",
      "Actionable equity drivers for HR policy",
      "Zero automated punitive rankings",
    ],
    icon: <Sparkles className="h-8 w-8 text-[#07518A]" aria-hidden="true" />,
  },
  {
    id: "protect",
    title: "PROTECT",
    category: "Provable Suppression",
    description:
      "Statistical cell suppression automatically masks any cohort with fewer than 5 individuals, with complementary secondary masking to prevent reverse math.",
    details: [
      "Strict k=5 privacy threshold",
      "Complementary masking protects single cells",
      "Multi-tenant database partition isolation",
    ],
    icon: <ShieldCheck className="h-8 w-8 text-[#07518A]" aria-hidden="true" />,
  },
];

export function FeaturesSection() {
  return (
    <section
      id="features"
      aria-labelledby="features-heading"
      className="w-full bg-canvas py-20 text-text-main lg:py-28"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Section Header in Poster Mode */}
        <div className="mb-16 max-w-2xl">
          <span className="font-mono text-xs uppercase tracking-widest text-text-muted">
            Auditable Diversity Infrastructure
          </span>
          <h2
            id="features-heading"
            className="mt-2 font-display text-4xl uppercase leading-[0.95] tracking-tight text-text-main sm:text-5xl lg:text-6xl"
          >
            THREE PILLARS OF EQUITY.
          </h2>
          <p className="mt-4 font-sans text-base leading-relaxed text-text-muted sm:text-lg">
            Designed specifically for institutional leaders and non-technical HR administrators who
            require rigorous mathematical evidence without sacrificing employee privacy.
          </p>
        </div>

        {/* 3 Large Cards Grid with Hover Lift & Border Highlight */}
        <div className="grid grid-cols-1 gap-8 md:grid-cols-3">
          {FEATURES.map((feature) => (
            <div
              key={feature.id}
              className="group relative flex flex-col justify-between rounded-xl border border-border bg-surface p-8 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:border-primary hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
            >
              <div>
                {/* Header with Icon and Category Tag */}
                <div className="border-border/60 flex items-center justify-between border-b pb-6">
                  <div className="flex h-14 w-14 items-center justify-center rounded-lg bg-primary-soft text-primary transition-transform duration-200 group-hover:scale-105">
                    {feature.icon}
                  </div>
                  <span className="font-mono text-xs uppercase tracking-wider text-text-muted">
                    {feature.category}
                  </span>
                </div>

                {/* Display Title in Poster Style */}
                <h3 className="mt-6 font-display text-3xl uppercase tracking-tight text-text-main transition-colors group-hover:text-primary lg:text-4xl">
                  {feature.title}
                </h3>

                <p className="mt-3 font-sans text-sm leading-relaxed text-text-muted">
                  {feature.description}
                </p>
              </div>

              {/* Bulleted Capabilities in Inter */}
              <ul className="border-border/60 mt-8 space-y-2 border-t pt-6 text-xs font-medium text-text-main">
                {feature.details.map((detail, dIdx) => (
                  <li key={dIdx} className="flex items-center gap-2">
                    <span
                      className="h-1.5 w-1.5 shrink-0 rounded-full bg-primary"
                      aria-hidden="true"
                    />
                    <span>{detail}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
