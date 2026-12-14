import * as React from "react";
import { Check } from "lucide-react";
import { cn } from "@/lib/utils";

export const Checkbox = React.forwardRef<
  HTMLInputElement,
  Omit<React.InputHTMLAttributes<HTMLInputElement>, "type"> & {
    label?: React.ReactNode;
    description?: string;
  }
>(({ className, id: explicitId, label, description, checked, disabled, ...props }, ref) => {
  const generatedId = React.useId();
  const id = explicitId || generatedId;
  const descId = `${id}-desc`;
  const internalInputRef = React.useRef<HTMLInputElement | null>(null);

  React.useImperativeHandle(ref, () => internalInputRef.current as HTMLInputElement);

  return (
    <div className="flex items-start gap-3">
      <div className="relative flex items-center justify-center pt-0.5">
        <input
          ref={internalInputRef}
          id={id}
          type="checkbox"
          checked={checked}
          disabled={disabled}
          aria-describedby={description ? descId : undefined}
          className="peer sr-only"
          {...props}
        />
        <span
          aria-hidden="true"
          onClick={() => {
            if (!disabled && internalInputRef.current) {
              internalInputRef.current.click();
            }
          }}
          className={cn(
            "flex h-5 w-5 shrink-0 cursor-pointer items-center justify-center rounded border border-border-input bg-surface transition-all duration-150 peer-checked:border-primary peer-checked:bg-primary peer-checked:text-primary-foreground peer-focus-visible:ring-2 peer-focus-visible:ring-ring peer-focus-visible:ring-offset-2 peer-focus-visible:ring-offset-canvas peer-disabled:cursor-not-allowed peer-disabled:opacity-50",
            className
          )}
        >
          <Check className="h-3.5 w-3.5 stroke-[3] opacity-0 transition-opacity peer-checked:opacity-100" />
        </span>
      </div>
      {(label || description) && (
        <div className="flex flex-col text-sm">
          {label && (
            <label
              htmlFor={id}
              className={cn(
                "cursor-pointer select-none font-medium text-text-main",
                disabled && "cursor-not-allowed opacity-50"
              )}
            >
              {label}
            </label>
          )}
          {description && (
            <p id={descId} className="mt-0.5 text-xs text-text-muted">
              {description}
            </p>
          )}
        </div>
      )}
    </div>
  );
});

Checkbox.displayName = "Checkbox";
