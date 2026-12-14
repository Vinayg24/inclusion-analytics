import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";
import { Spinner } from "./spinner";

export const iconButtonVariants = cva(
  "inline-flex items-center justify-center rounded transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-canvas disabled:pointer-events-none disabled:opacity-50 select-none min-h-[44px] min-w-[44px]",
  {
    variants: {
      variant: {
        primary: "bg-primary text-primary-foreground hover:bg-primary-hover shadow-sm",
        secondary: "border border-primary text-primary bg-transparent hover:bg-primary-soft",
        ghost: "bg-transparent text-text-muted hover:text-text-main hover:bg-primary-soft",
        danger: "bg-danger text-danger-foreground hover:opacity-90 shadow-sm",
        sidebar:
          "text-[#B3D1E8] hover:text-[#FFF0D5] hover:bg-[#054270] focus-visible:ring-ring-dark",
      },
      size: {
        sm: "h-11 w-11 p-2",
        md: "h-11 w-11 p-2.5",
        lg: "h-12 w-12 p-3",
      },
    },
    defaultVariants: {
      variant: "ghost",
      size: "md",
    },
  }
);

export interface IconButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>, VariantProps<typeof iconButtonVariants> {
  /**
   * Accessible name is STRICTLY required for icon-only buttons to satisfy WCAG 2.1.
   */
  "aria-label": string;
  isLoading?: boolean;
}

export const IconButton = React.forwardRef<HTMLButtonElement, IconButtonProps>(
  (
    {
      className,
      variant,
      size,
      isLoading = false,
      "aria-label": ariaLabel,
      disabled,
      children,
      ...props
    },
    ref
  ) => {
    return (
      <button
        ref={ref}
        aria-label={ariaLabel}
        disabled={disabled || isLoading}
        aria-busy={isLoading}
        className={cn(iconButtonVariants({ variant, size, className }))}
        {...props}
      >
        {isLoading ? <Spinner size="sm" label={ariaLabel} /> : children}
      </button>
    );
  }
);

IconButton.displayName = "IconButton";
