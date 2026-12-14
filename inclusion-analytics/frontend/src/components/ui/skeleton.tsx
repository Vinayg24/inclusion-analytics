import * as React from "react";
import { cn } from "@/lib/utils";

export interface SkeletonProps extends React.HTMLAttributes<HTMLDivElement> {
  shape?: "rectangle" | "circle" | "text";
}

export function Skeleton({ className, shape = "rectangle", ...props }: SkeletonProps) {
  return (
    <div
      aria-hidden="true"
      className={cn(
        "bg-primary-soft/60 dark:bg-border/60 animate-pulse",
        shape === "circle" ? "rounded-full" : "rounded",
        shape === "text" && "h-4 w-full",
        className
      )}
      {...props}
    />
  );
}
