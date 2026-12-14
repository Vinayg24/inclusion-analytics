"use client";

import * as React from "react";
import { CheckCircle2, Circle } from "lucide-react";
import { cn } from "@/lib/utils";

export interface PasswordRule {
  id: string;
  label: string;
  valid: boolean;
}

export interface PasswordStrengthMeterProps {
  password: string;
  className?: string;
  id?: string;
}

export function evaluatePassword(password: string): {
  rules: PasswordRule[];
  score: number;
  label: string;
  isStrong: boolean;
} {
  const rules: PasswordRule[] = [
    {
      id: "length",
      label: "At least 8 characters",
      valid: password.length >= 8,
    },
    {
      id: "uppercase",
      label: "At least one uppercase letter (A–Z)",
      valid: /[A-Z]/.test(password),
    },
    {
      id: "digit",
      label: "At least one decimal digit (0–9)",
      valid: /[0-9]/.test(password),
    },
    {
      id: "special",
      label: "At least one special character (!@#$%...)",
      valid: /[^A-Za-z0-9]/.test(password),
    },
  ];

  const satisfiedCount = rules.filter((r) => r.valid).length;
  let label = "Too weak";
  if (satisfiedCount === 1) label = "Weak";
  else if (satisfiedCount === 2) label = "Fair";
  else if (satisfiedCount === 3) label = "Good";
  else if (satisfiedCount === 4) label = "Strong";

  return {
    rules,
    score: (satisfiedCount / 4) * 100,
    label,
    isStrong: satisfiedCount === 4,
  };
}

export function PasswordStrengthMeter({ password, className, id }: PasswordStrengthMeterProps) {
  const { rules, score, label } = React.useMemo(() => evaluatePassword(password), [password]);

  // Descriptive text for screen readers
  const statusSummary = `Password strength: ${label}. ${rules.filter((r) => r.valid).length} of 4 criteria met.`;

  return (
    <div id={id} className={cn("mt-2 flex flex-col gap-2", className)} aria-live="polite">
      {/* Strength indicator bar and label */}
      <div className="flex items-center justify-between text-xs">
        <span className="text-text-muted">Password Strength:</span>
        <span
          className={cn(
            "font-semibold",
            score < 50 && "text-danger",
            score >= 50 && score < 100 && "text-warning",
            score === 100 && "text-success"
          )}
        >
          {label}
        </span>
      </div>

      <div
        role="progressbar"
        aria-valuenow={score}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Password strength progress"
        className="bg-border-decorative/40 h-1.5 w-full overflow-hidden rounded-full"
      >
        <div
          className={cn(
            "h-full transition-all duration-200 ease-out",
            score < 50 && "bg-danger",
            score >= 50 && score < 100 && "bg-warning",
            score === 100 && "bg-success"
          )}
          style={{ width: `${score}%` }}
        />
      </div>

      <span className="sr-only">{statusSummary}</span>

      {/* Live accessible checklist */}
      <ul
        className="grid grid-cols-1 gap-1.5 pt-1 text-xs sm:grid-cols-2"
        aria-label="Password requirements"
      >
        {rules.map((rule) => (
          <li
            key={rule.id}
            className={cn(
              "flex items-center gap-1.5 transition-colors",
              rule.valid ? "font-medium text-success" : "text-text-muted"
            )}
          >
            {rule.valid ? (
              <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-success" aria-hidden="true" />
            ) : (
              <Circle className="text-text-muted/60 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            )}
            <span>{rule.label}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
