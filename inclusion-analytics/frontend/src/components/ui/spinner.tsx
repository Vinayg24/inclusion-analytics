import * as React from "react";
import { cn } from "@/lib/utils";

export interface SpinnerProps extends React.HTMLAttributes<HTMLSpanElement> {
  size?: "sm" | "md" | "lg";
  label?: string;
}

export const Spinner = React.forwardRef<HTMLSpanElement, SpinnerProps>(
  ({ className, size = "md", label = "Loading", ...props }, ref) => {
    const sizeClasses = {
      sm: "h-3.5 w-3.5 border-2",
      md: "h-4 w-4 border-2",
      lg: "h-6 w-6 border-[3px]",
    }[size];

    return (
      <span
        ref={ref}
        role="status"
        aria-live="polite"
        className={cn("inline-flex items-center justify-center", className)}
        {...props}
      >
        <span
          className={cn(
            "animate-spin rounded-full border-solid border-current border-t-transparent",
            sizeClasses
          )}
        />
        <span className="sr-only">{label}</span>
      </span>
    );
  }
);

Spinner.displayName = "Spinner";
