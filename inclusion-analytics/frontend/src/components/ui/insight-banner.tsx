import * as React from "react";
import { Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";

export interface InsightBannerProps {
  /** Bold highlight headline or takeaway */
  headline: string;
  /** Plain language explanation or actionable recommendation */
  description: React.ReactNode;
  /** Optional icon to replace the default Sparkles icon */
  icon?: React.ReactNode;
  /** Optional right-side action button */
  action?: React.ReactNode;
  /** Subtle tone */
  tone?: "primary" | "warning" | "success" | "accent";
  className?: string;
}

export function InsightBanner({
  headline,
  description,
  icon,
  action,
  tone = "primary",
  className,
}: InsightBannerProps) {
  const toneStyles = {
    primary:
      "bg-primary-soft/60 border-primary/30 text-text-main dark:bg-[#1A3654]/60 dark:border-[#234970]",
    warning:
      "bg-warning-soft/60 border-warning/30 text-text-main dark:bg-[#382813]/60 dark:border-warning/30",
    success:
      "bg-success-soft/60 border-success/30 text-text-main dark:bg-[#143822]/60 dark:border-success/30",
    accent: "bg-[#07518A] text-[#FFF0D5] border-[#0A5C9B]",
  }[tone];

  const iconColors = {
    primary: "text-primary dark:text-[#7FB8E6]",
    warning: "text-warning",
    success: "text-success",
    accent: "text-[#F5E500]",
  }[tone];

  return (
    <div
      role="region"
      aria-label="Institutional Insight"
      className={cn(
        "shadow-xs relative flex flex-col justify-between gap-4 rounded-xl border p-4 transition-colors sm:flex-row sm:items-center sm:p-5",
        toneStyles,
        className
      )}
    >
      <div className="flex items-start gap-3.5">
        <div className={cn("mt-0.5 shrink-0", iconColors)}>
          {icon ?? <Sparkles className="h-5 w-5" aria-hidden="true" />}
        </div>
        <div className="flex flex-col gap-0.5 text-sm">
          <span className="font-semibold leading-snug text-text-main">{headline}</span>
          <div className="leading-relaxed text-text-muted">{description}</div>
        </div>
      </div>

      {action && <div className="shrink-0 pl-8 sm:self-center sm:pl-0">{action}</div>}
    </div>
  );
}
