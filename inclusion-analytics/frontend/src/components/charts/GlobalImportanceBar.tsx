"use client";

import * as React from "react";
import { HelpCircle, Info, TrendingUp } from "lucide-react";
import { cn } from "@/lib/utils";
import { ChartCard } from "@/components/ui/chart-card";
import {
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { GlobalImportanceItem } from "@/types/ml";

export interface GlobalImportanceBarProps {
  items: GlobalImportanceItem[];
  className?: string;
}

export function GlobalImportanceBar({ items, className }: GlobalImportanceBarProps) {
  const [activeItem, setActiveItem] = React.useState<string | null>(null);
  const [showPopover, setShowPopover] = React.useState(false);

  // Maximum SHAP importance for 100% relative width
  const maxImportance = React.useMemo(() => {
    return Math.max(...items.map((i) => i.importance), 0.45);
  }, [items]);

  const takeaway =
    items.length > 0
      ? `${items[0].label} is the single strongest statistical factor associated with turnover across the organization (${(items[0].importance * 100).toFixed(1)}% relative influence).`
      : "Population-level feature importances reflect average predictive reliance.";

  const tableContent = (
    <TableContainer>
      <Table aria-label="Global feature importance rankings table">
        <TableHeader>
          <TableRow>
            <TableHead>Influence Rank</TableHead>
            <TableHead>Factor (Plain Language)</TableHead>
            <TableHead className="text-right">SHAP Importance</TableHead>
            <TableHead>Directional Interpretation</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {items.map((item, idx) => (
            <TableRow key={item.feature}>
              <TableCell className="font-bold text-text-muted">#{idx + 1}</TableCell>
              <TableCell className="font-semibold text-text-main">{item.label}</TableCell>
              <TableCell className="text-right font-bold tabular-nums">
                {(item.importance * 100).toFixed(1)}%
              </TableCell>
              <TableCell className="text-xs text-text-muted">{item.direction_hint}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );

  return (
    <ChartCard
      title="Key Drivers of Turnover Across the Institution"
      takeaway={takeaway}
      tableContent={tableContent}
      className={className}
      headerAction={
        <div className="relative inline-block">
          <button
            type="button"
            onClick={() => setShowPopover((prev) => !prev)}
            aria-expanded={showPopover}
            aria-label="Explain global feature importance"
            className="border-border/60 focus-visible:ring-focus-ring flex min-h-[36px] items-center gap-1.5 rounded-md border px-2 py-1 text-xs font-medium text-text-muted transition-colors hover:bg-surface hover:text-text-main focus-visible:outline-none focus-visible:ring-2"
          >
            <HelpCircle
              className="h-3.5 w-3.5 text-primary dark:text-[#7FB8E6]"
              aria-hidden="true"
            />
            <span>What does this mean?</span>
          </button>

          {showPopover && (
            <div
              role="tooltip"
              className="animate-in fade-in zoom-in-95 absolute right-0 top-full z-50 mt-2 w-72 rounded-xl border border-border bg-surface-elevated p-3 text-xs text-text-main shadow-xl duration-150"
            >
              <div className="mb-1.5 flex items-start gap-2">
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
                <p className="font-bold text-text-main">Global Model Importance</p>
              </div>
              <p className="leading-relaxed text-text-muted">
                This shows the <strong>average influence across all employees</strong>, not a rule
                about any one person. An individual’s unique circumstances may differ from the
                institutional pattern.
              </p>
            </div>
          )}
        </div>
      }
    >
      <div className="flex flex-col gap-3">
        {/* Callout Notice */}
        <div className="border-border/60 flex items-center gap-2 rounded-lg border bg-surface p-2.5 text-xs text-text-muted">
          <Info className="h-4 w-4 shrink-0 text-primary dark:text-[#7FB8E6]" aria-hidden="true" />
          <span>
            Bars reflect <strong>average predictive weight</strong> derived from historical trends.
            They indicate which structural factors warrant university-wide review.
          </span>
        </div>

        {/* Horizontal Bars */}
        <div role="list" aria-label="Global factors list" className="space-y-3 pt-1">
          {items.map((item, idx) => {
            const widthPct = Math.max(5, (item.importance / maxImportance) * 100);
            const isHovered = activeItem === item.feature;

            return (
              <div
                key={item.feature}
                role="listitem"
                tabIndex={0}
                onMouseEnter={() => setActiveItem(item.feature)}
                onMouseLeave={() => setActiveItem(null)}
                onFocus={() => setActiveItem(item.feature)}
                onBlur={() => setActiveItem(null)}
                aria-label={`${item.label}: ${(item.importance * 100).toFixed(1)}% influence. ${item.direction_hint}`}
                className={cn(
                  "focus-visible:ring-focus-ring rounded-lg p-2.5 outline-none transition-colors focus-visible:ring-2",
                  isHovered && "shadow-xs bg-surface-elevated"
                )}
              >
                {/* Header: Label + Influence % */}
                <div className="mb-1.5 flex items-center justify-between text-xs font-semibold text-text-main sm:text-sm">
                  <span className="flex items-center gap-2">
                    <span className="text-xs font-bold text-text-muted">#{idx + 1}</span>
                    <span>{item.label}</span>
                  </span>
                  <span className="font-bold tabular-nums text-primary dark:text-[#7FB8E6]">
                    {(item.importance * 100).toFixed(1)}%
                  </span>
                </div>

                {/* Progress bar */}
                <div className="border-border/50 h-3 w-full overflow-hidden rounded-full border bg-canvas">
                  <div
                    style={{ width: `${widthPct}%` }}
                    className={cn(
                      "h-full rounded-full transition-all duration-300",
                      idx === 0
                        ? "bg-primary dark:bg-[#7FB8E6]"
                        : "bg-primary/80 dark:bg-[#7FB8E6]/80"
                    )}
                  />
                </div>

                {/* Plain-Language takeaway line */}
                <p className="mt-1.5 text-xs font-normal leading-relaxed text-text-muted">
                  <strong className="font-semibold text-text-main">Takeaway: </strong>
                  {item.direction_hint}
                </p>
              </div>
            );
          })}
        </div>
      </div>
    </ChartCard>
  );
}
