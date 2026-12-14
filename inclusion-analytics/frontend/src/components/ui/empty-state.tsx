import * as React from "react";
import { FolderArchive } from "lucide-react";
import { cn } from "@/lib/utils";

export interface EmptyStateProps extends React.HTMLAttributes<HTMLDivElement> {
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
  className,
  ...props
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        "border-border/70 bg-surface/50 flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-8 text-center md:p-12",
        className
      )}
      {...props}
    >
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-primary-soft text-primary">
        {icon || <FolderArchive className="h-7 w-7" aria-hidden="true" />}
      </div>
      <h3 className="mb-1 text-base font-semibold text-text-main md:text-lg">{title}</h3>
      <p className="mb-6 max-w-sm text-sm text-text-muted">{description}</p>
      {action && <div className="flex items-center gap-3">{action}</div>}
    </div>
  );
}
