import * as React from "react";
import { ArrowUpRight } from "lucide-react";

interface StepItem {
  number: string;
  title: string;
  subtitle: string;
  description: string;
}

const STEPS: StepItem[] = [
  {
    number: "01",
    title: "UPLOAD DATASET",
    subtitle: "Automated Schema Validation",
    description:
      "Admins upload HR spreadsheets (.csv or .xlsx). The pipeline inspects types, catches nulls and duplicates, and rejects invalid data before any record touches production.",
  },
  {
    number: "02",
    title: "COMPUTE METRICS",
    subtitle: "Vectorized Parity Calculations",
    description:
      "Representation ratios, promotion gaps, and pay parity calculations are generated in sub-second background routines strictly partitioned by tenant ID.",
  },
  {
    number: "03",
    title: "EXPLAIN & ACT",
    subtitle: "Suppression & SHAP Insights",
    description:
      "Cohorts smaller than 5 are suppressed with complementary cell masking. Institutional leaders review explainable driver graphs to enact confident policy changes.",
  },
];

export function HowItWorksSection() {
  return (
    <section
      id="how-it-works"
      aria-labelledby="how-it-works-heading"
      className="w-full border-y border-border bg-surface py-20 text-text-main lg:py-28"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mb-16 max-w-xl">
          <span className="font-mono text-xs uppercase tracking-widest text-text-muted">
            Auditable Workflow
          </span>
          <h2
            id="how-it-works-heading"
            className="mt-2 font-display text-4xl uppercase leading-[0.95] tracking-tight text-text-main sm:text-5xl lg:text-6xl"
          >
            HOW IT WORKS.
          </h2>
          <p className="mt-4 font-sans text-base leading-relaxed text-text-muted sm:text-lg">
            From raw institutional files to privacy-filtered board reports in three transparent
            steps.
          </p>
        </div>

        {/* 3 Step Sequence with Connecting Line */}
        <div className="relative grid grid-cols-1 gap-12 md:grid-cols-3 lg:gap-8">
          {/* Subtle connecting line across desktop steps */}
          <div
            className="left-1/6 right-1/6 bg-border-input/40 absolute top-14 z-0 hidden h-[1px] md:block"
            aria-hidden="true"
          />

          {STEPS.map((step, idx) => (
            <div key={step.number} className="relative z-10 flex flex-col justify-between">
              <div>
                {/* Big Step Numeral in Anton Display Font */}
                <div className="flex items-center justify-between">
                  <span className="font-display text-6xl font-normal tracking-tight text-primary sm:text-7xl">
                    {step.number}
                  </span>
                  <span className="rounded border border-border bg-canvas px-2.5 py-1 font-mono text-xs uppercase tracking-wider text-text-muted">
                    Step {idx + 1}
                  </span>
                </div>

                <h3 className="mt-6 font-display text-2xl uppercase tracking-tight text-text-main sm:text-3xl">
                  {step.title}
                </h3>
                <p className="mt-1 text-xs font-semibold uppercase tracking-wide text-primary">
                  {step.subtitle}
                </p>

                <p className="mt-4 font-sans text-sm leading-relaxed text-text-muted">
                  {step.description}
                </p>
              </div>

              <div className="mt-8 flex items-center justify-between border-t border-border pt-4 text-xs text-text-muted">
                <span>Phase {idx + 1} Workflow</span>
                <ArrowUpRight className="h-4 w-4 text-primary" aria-hidden="true" />
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
