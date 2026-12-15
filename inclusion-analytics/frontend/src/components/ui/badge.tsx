import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { AlertCircle, AlertTriangle, CheckCircle2, Info, Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";

export const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium tracking-wide select-none transition-colors",
  {
    variants: {
      variant: {
        default: "bg-canvas border border-border text-text-muted",
        primary: "bg-primary-soft text-primary border border-primary/20",
        success: "bg-success-soft text-success border border-success/30 font-semibold",
        warning: "bg-warning-soft text-warning border border-warning/30 font-semibold",
        danger: "bg-danger-soft text-danger border border-danger/30 font-semibold",
        // Highlight variant: Yellow background with deep blue text. Never yellow text on light.
        highlight: "bg-accent text-accent-foreground border border-border/40 font-semibold",
        outline: "bg-transparent border border-border text-text-main",
      },
      size: {
        sm: "px-2 py-0.2 text-[10px]",
        md: "px-2.5 py-0.5 text-xs",
        lg: "px-3 py-1 text-sm",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "md",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>, VariantProps<typeof badgeVariants> {
  icon?: React.ReactNode;
  showDefaultIcon?: boolean;
  /** If true, renders a compact status dot before label instead of full icon */
  dot?: boolean;
}

export const Badge = React.forwardRef<HTMLSpanElement, BadgeProps>(
  (
    {
      className,
      variant = "default",
      icon,
      showDefaultIcon = true,
      dot = false,
      children,
      ...props
    },
    ref
  ) => {
    const defaultIcon = React.useMemo(() => {
      if (dot || !showDefaultIcon) return null;
      switch (variant) {
        case "success":
          return <CheckCircle2 className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />;
        case "warning":
          return <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />;
        case "danger":
          return <AlertCircle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />;
        case "primary":
          return <Info className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />;
        case "highlight":
          return <Sparkles className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />;
        default:
          return null;
      }
    }, [variant, showDefaultIcon, dot]);

    const activeIcon = icon ?? defaultIcon;

    return (
      <span ref={ref} className={cn(badgeVariants({ variant, className }))} {...props}>
        {dot && (
          <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-current" aria-hidden="true" />
        )}
        {!dot && activeIcon && <span className="inline-flex shrink-0">{activeIcon}</span>}
        <span>{children}</span>
      </span>
    );
  }
);

Badge.displayName = "Badge";
