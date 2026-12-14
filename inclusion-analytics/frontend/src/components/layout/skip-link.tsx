import * as React from "react";
import { cn } from "@/lib/utils";

export interface SkipLinkProps {
  targetId?: string;
  children?: React.ReactNode;
  className?: string;
}

export function SkipLink({
  targetId = "main-content",
  children = "Skip to main content",
  className,
}: SkipLinkProps) {
  const cleanId = targetId.replace(/^#/, "");
  return (
    <a
      href={`#${cleanId}`}
      className={cn(
        "focus:text-on-accent sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded focus:bg-accent focus:px-4 focus:py-2 focus:font-semibold focus:shadow-md focus:outline-none focus:ring-2 focus:ring-primary",
        className
      )}
    >
      {children}
    </a>
  );
}
