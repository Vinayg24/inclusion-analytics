import * as React from "react";
import { cn } from "@/lib/utils";

export interface SectionHeaderProps {
  /** Section title */
  title: string;
  /** One-line plain description */
  description?: string;
  /** Optional badge or pill element */
  badge?: React.ReactNode;
  /** Optional action slot (button, link, or dropdown) */
  action?: React.ReactNode;
  className?: string;
}

export function SectionHeader({
  title,
  description,
  badge,
  action,
  className,
}: SectionHeaderProps) {
  return (
    <div
      className={cn(
        "border-border/60 flex flex-col justify-between gap-3 border-b pb-3 sm:flex-row sm:items-center",
        className
      )}
    >
      <div className="flex flex-col gap-0.5">
        <div className="flex items-center gap-2">
          <h3 className="text-lg font-semibold leading-snug tracking-tight text-text-main md:text-xl">
            {title}
          </h3>
          {badge}
        </div>
        {description && (
          <p className="max-w-2xl text-sm leading-normal text-text-muted">{description}</p>
        )}
      </div>

      {action && <div className="flex shrink-0 items-center gap-2">{action}</div>}
    </div>
  );
}
