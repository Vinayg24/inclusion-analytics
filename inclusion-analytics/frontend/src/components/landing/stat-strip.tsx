"use client";

import * as React from "react";

interface StatItem {
  id: string;
  value: string;
  targetNumber?: number;
  suffix?: string;
  label: string;
  sublabel: string;
}

const STATS: StatItem[] = [
  {
    id: "stat-1",
    value: "k ≥ 5",
    label: "Suppression Floor",
    sublabel: "Cohorts < 5 masked by default",
  },
  {
    id: "stat-2",
    value: "TreeSHAP",
    label: "Local Factor Attribution",
    sublabel: "Additive factor attributions on every prediction",
  },
  {
    id: "stat-3",
    value: "Benchmark",
    label: "HRIS Metrics Suite",
    sublabel: "Representation, pay gap, promotion & attrition",
  },
  {
    id: "stat-4",
    value: "0 Cross-Tenant",
    label: "Partition Isolation",
    sublabel: "Strict tenant foreign key query scoping",
  },
];

export function StatStrip() {
  const containerRef = React.useRef<HTMLDivElement>(null);
  const [hasAnimated, setHasAnimated] = React.useState(false);
  const [counts, setCounts] = React.useState<Record<string, number>>({
    "stat-1": 0,
    "stat-2": 0,
  });

  React.useEffect(() => {
    // Check user preference for reduced motion
    const prefersReducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (prefersReducedMotion) {
      setHasAnimated(true);
      setCounts({
        "stat-1": 5,
        "stat-2": 100,
      });
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting && !hasAnimated) {
          setHasAnimated(true);

          // Animate count-up smoothly over 600ms
          const startTime = performance.now();
          const duration = 600;

          const step = (currentTime: number) => {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);

            setCounts({
              "stat-1": Math.floor(progress * 5),
              "stat-2": Math.floor(progress * 100),
            });

            if (progress < 1) {
              requestAnimationFrame(step);
            } else {
              setCounts({
                "stat-1": 5,
                "stat-2": 100,
              });
            }
          };

          requestAnimationFrame(step);
        }
      },
      { threshold: 0.25 }
    );

    if (containerRef.current) {
      observer.observe(containerRef.current);
    }

    return () => observer.disconnect();
  }, [hasAnimated]);

  return (
    <section
      ref={containerRef}
      aria-label="Platform Statistics and Equity Benchmarks"
      className="w-full border-y border-[#0A5C9B] bg-[#053459] py-12 text-[#FFF0D5] lg:py-16"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-2 gap-8 divide-y divide-[#0A5C9B]/50 sm:divide-x sm:divide-y-0 lg:grid-cols-4 lg:gap-12">
          {STATS.map((stat, idx) => {
            const isCountable = stat.targetNumber !== undefined;
            const displayValue = isCountable
              ? hasAnimated
                ? `${counts[stat.id]}${stat.suffix}`
                : `0${stat.suffix}`
              : stat.value;

            return (
              <div
                key={stat.id}
                className={`flex flex-col justify-center ${idx > 0 ? "pt-6 sm:pl-6 sm:pt-0 lg:pl-10" : ""}`}
              >
                <div
                  className="font-display text-4xl uppercase tracking-tight text-[#FFF0D5] sm:text-5xl lg:text-6xl"
                  aria-label={`${stat.value} ${stat.label}`}
                >
                  {displayValue}
                </div>
                <div className="mt-2 font-sans text-sm font-bold text-[#FFF0D5] sm:text-base">
                  {stat.label}
                </div>
                <div className="mt-1 font-sans text-xs leading-snug text-[#B3D1E8]">
                  {stat.sublabel}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
