"use client";

import * as React from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Info, X } from "lucide-react";
import { useToast, ToastItem, toast, addToast } from "@/hooks/use-toast";
export { toast, addToast };
import { cn } from "@/lib/utils";
import { IconButton } from "@/components/ui/icon-button";

export function ToastContainer() {
  const { toasts, dismiss } = useToast();

  return (
    <div
      role="region"
      aria-label="Notifications"
      aria-live="polite"
      className="pointer-events-none fixed bottom-4 right-4 z-50 flex w-full max-w-sm flex-col gap-2 p-4"
    >
      {toasts.map((toast) => (
        <ToastCard key={toast.id} toast={toast} onDismiss={() => dismiss(toast.id)} />
      ))}
    </div>
  );
}

interface ToastCardProps {
  toast: ToastItem;
  onDismiss: () => void;
}

function ToastCard({ toast, onDismiss }: ToastCardProps) {
  const [isPaused, setIsPaused] = React.useState(false);
  const duration = toast.duration ?? 5000;

  React.useEffect(() => {
    if (isPaused) return;

    const timer = setTimeout(() => {
      onDismiss();
    }, duration);

    return () => clearTimeout(timer);
  }, [duration, isPaused, onDismiss]);

  const IconComponent = {
    info: Info,
    success: CheckCircle2,
    warning: AlertTriangle,
    danger: AlertCircle,
  }[toast.type || "info"];

  const borderVariant = {
    info: "border-primary/30",
    success: "border-success/40",
    warning: "border-warning/40",
    danger: "border-danger/40",
  }[toast.type || "info"];

  const iconColor = {
    info: "text-primary",
    success: "text-success",
    warning: "text-warning",
    danger: "text-danger",
  }[toast.type || "info"];

  return (
    <div
      onMouseEnter={() => setIsPaused(true)}
      onMouseLeave={() => setIsPaused(false)}
      role="status"
      className={cn(
        "animate-in slide-in-from-bottom-2 pointer-events-auto flex w-full items-start gap-3 rounded-md border bg-surface p-4 text-text-main shadow-md transition-all duration-200",
        borderVariant
      )}
    >
      <IconComponent className={cn("mt-0.5 h-5 w-5 shrink-0", iconColor)} aria-hidden="true" />
      <div className="flex flex-1 flex-col gap-0.5 text-sm">
        {toast.title && <h5 className="font-semibold text-text-main">{toast.title}</h5>}
        <p className="text-xs leading-relaxed text-text-muted">{toast.message}</p>
      </div>
      <IconButton
        variant="ghost"
        size="sm"
        aria-label="Dismiss notification"
        onClick={onDismiss}
        className="-mr-1.5 -mt-1.5 text-text-muted hover:text-text-main"
      >
        <X className="h-4 w-4" aria-hidden="true" />
      </IconButton>
    </div>
  );
}
