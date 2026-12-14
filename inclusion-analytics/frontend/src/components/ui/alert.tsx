import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { AlertCircle, AlertTriangle, CheckCircle2, Info, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { IconButton } from "./icon-button";

export const alertVariants = cva(
  "relative w-full rounded-md border p-4 text-sm flex items-start gap-3 transition-colors",
  {
    variants: {
      variant: {
        info: "bg-primary-soft text-text-main border-primary/30",
        success: "bg-success-soft text-text-main border-success/30",
        warning: "bg-warning-soft text-text-main border-warning/30",
        danger: "bg-danger-soft text-text-main border-danger/30",
      },
    },
    defaultVariants: {
      variant: "info",
    },
  }
);

export interface AlertProps
  extends React.HTMLAttributes<HTMLDivElement>, VariantProps<typeof alertVariants> {
  title?: string;
  description?: React.ReactNode;
  action?: React.ReactNode;
  onDismiss?: () => void;
}

export function Alert({
  variant = "info",
  title,
  description,
  action,
  onDismiss,
  children,
  className,
  ...props
}: AlertProps) {
  const IconComponent = {
    info: Info,
    success: CheckCircle2,
    warning: AlertTriangle,
    danger: AlertCircle,
  }[variant || "info"];

  const iconColor = {
    info: "text-primary",
    success: "text-success",
    warning: "text-warning",
    danger: "text-danger",
  }[variant || "info"];

  return (
    <div role="alert" className={cn(alertVariants({ variant, className }))} {...props}>
      <IconComponent className={cn("mt-0.5 h-5 w-5 shrink-0", iconColor)} aria-hidden="true" />
      <div className="flex flex-1 flex-col gap-1">
        {title && <p className="font-semibold leading-tight text-text-main">{title}</p>}
        {description && <div className="text-text-main/90 leading-normal">{description}</div>}
        {children && <div className="text-text-main/90 leading-normal">{children}</div>}
      </div>
      {action && <div className="shrink-0 self-center">{action}</div>}
      {onDismiss && (
        <IconButton
          variant="ghost"
          size="sm"
          aria-label="Dismiss alert"
          onClick={onDismiss}
          className="-mr-1.5 -mt-1.5 text-text-muted hover:text-text-main"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </IconButton>
      )}
    </div>
  );
}
