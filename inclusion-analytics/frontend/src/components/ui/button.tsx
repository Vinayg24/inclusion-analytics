import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";
import { Spinner } from "./spinner";

export const buttonVariants = cva(
  "inline-flex items-center justify-center font-medium rounded-lg transition-all duration-150 ease-out active:scale-[0.98] motion-reduce:transform-none motion-reduce:transition-none focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-canvas disabled:pointer-events-none disabled:opacity-50 select-none group",
  {
    variants: {
      variant: {
        primary: "bg-primary text-primary-foreground hover:bg-primary-hover shadow-sm",
        secondary: "border border-primary text-primary bg-transparent hover:bg-primary-soft",
        outline: "border border-border text-text-main bg-surface hover:bg-canvas shadow-xs",
        ghost: "bg-transparent text-primary hover:bg-primary-soft active:bg-primary-soft/80",
        danger: "bg-danger text-danger-foreground hover:opacity-90 shadow-sm",
        highlight:
          "bg-accent text-accent-foreground font-semibold hover:opacity-95 shadow-sm focus-visible:ring-ring-dark",
        pill: "rounded-full bg-accent text-accent-foreground font-bold hover:opacity-95 shadow-sm focus-visible:ring-ring-dark",
        "pill-blue":
          "rounded-full bg-primary text-primary-foreground font-bold hover:bg-primary-hover shadow-sm focus-visible:ring-ring",
        "ghost-cream":
          "bg-transparent text-[#FFF0D5] hover:text-white hover:underline underline-offset-4 active:opacity-90 focus-visible:ring-[#F5E500]",
      },
      size: {
        sm: "min-h-[44px] min-w-[44px] px-3 py-1.5 text-xs gap-1.5",
        md: "min-h-[44px] min-w-[44px] px-4 py-2 text-sm gap-2",
        lg: "min-h-[44px] min-w-[44px] px-6 py-2.5 text-base gap-2.5",
        pill: "min-h-[44px] min-w-[44px] px-6 py-2.5 text-sm md:text-base gap-2 rounded-full",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "md",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>, VariantProps<typeof buttonVariants> {
  isLoading?: boolean;
  loading?: boolean;
  loadingText?: string;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
  icon?: React.ReactNode;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      className,
      variant,
      size,
      isLoading = false,
      loading = false,
      loadingText,
      leftIcon,
      rightIcon,
      icon,
      disabled,
      children,
      ...props
    },
    ref
  ) => {
    const isBusy = Boolean(isLoading || loading);
    const resolvedLeftIcon = leftIcon ?? icon;

    // If highlight variant or pill variant has no explicit rightIcon, provide the trailing arrow
    const resolvedRightIcon =
      rightIcon ??
      (variant === "highlight" || variant === "pill" ? (
        <ArrowRight className="h-4 w-4" aria-hidden="true" />
      ) : null);

    return (
      <button
        ref={ref}
        disabled={disabled || isBusy}
        aria-busy={isBusy}
        className={cn(buttonVariants({ variant, size, className }))}
        {...props}
      >
        {isBusy ? (
          <>
            <Spinner size={size === "lg" ? "md" : "sm"} label={loadingText || "Loading"} />
            <span>{loadingText || children}</span>
          </>
        ) : (
          <>
            {resolvedLeftIcon && <span className="inline-flex shrink-0">{resolvedLeftIcon}</span>}
            <span>{children}</span>
            {resolvedRightIcon && (
              <span className="inline-flex shrink-0 transition-transform duration-150 group-hover:translate-x-1 group-focus-visible:translate-x-1 motion-reduce:transform-none">
                {resolvedRightIcon}
              </span>
            )}
          </>
        )}
      </button>
    );
  }
);

Button.displayName = "Button";
