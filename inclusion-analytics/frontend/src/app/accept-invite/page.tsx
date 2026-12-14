"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertCircle, ArrowRight, CheckCircle2, KeyRound } from "lucide-react";
import { AuthLayout } from "@/components/auth/auth-layout";
import { PasswordStrengthMeter, evaluatePassword } from "@/components/auth/password-strength-meter";
import { Button } from "@/components/ui/button";
import { PasswordInput } from "@/components/ui/password-input";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

function AcceptInviteForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const token = searchParams.get("token") || "";

  const [password, setPassword] = React.useState("");
  const [confirmPassword, setConfirmPassword] = React.useState("");
  const [touched, setTouched] = React.useState({ password: false, confirmPassword: false });
  const [errors, setErrors] = React.useState<{ password?: string; confirmPassword?: string }>({});
  const [generalError, setGeneralError] = React.useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [isSuccess, setIsSuccess] = React.useState(false);

  const errorSummaryRef = React.useRef<HTMLDivElement>(null);
  const passwordRef = React.useRef<HTMLInputElement>(null);
  const confirmPasswordRef = React.useRef<HTMLInputElement>(null);

  const validate = () => {
    const errs: { password?: string; confirmPassword?: string } = {};
    const { isStrong } = evaluatePassword(password);

    if (!password) {
      errs.password = "Password is required.";
    } else if (!isStrong) {
      errs.password = "Password must meet all 4 complexity requirements.";
    }

    if (confirmPassword !== password) {
      errs.confirmPassword = "Passwords do not match.";
    }

    setErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isSubmitting) return;

    setGeneralError(null);
    setTouched({ password: true, confirmPassword: true });

    if (!validate()) {
      if (!password) passwordRef.current?.focus();
      else if (confirmPassword !== password) confirmPasswordRef.current?.focus();
      return;
    }

    setIsSubmitting(true);
    try {
      // Simulate invite token verification and password setting
      await new Promise((r) => setTimeout(r, 600));
      setIsSuccess(true);
    } catch (err: any) {
      setGeneralError(err.message || "Failed to set password. Invitation link may be expired.");
      setTimeout(() => errorSummaryRef.current?.focus(), 50);
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isSuccess) {
    return (
      <AuthLayout>
        <Card className="border border-border bg-surface p-6 text-center shadow-sm md:p-10">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-success-soft text-success shadow-sm">
            <CheckCircle2 className="h-7 w-7" aria-hidden="true" />
          </div>
          <CardTitle className="text-xl font-bold text-text-main md:text-2xl">
            Account Activated Successfully
          </CardTitle>
          <CardDescription className="mx-auto mt-2 max-w-sm text-sm text-text-muted">
            Your credentials have been securely stored. You can now sign in to view your team&apos;s
            inclusion analytics.
          </CardDescription>
          <Button
            variant="primary"
            className="mx-auto mt-6 w-full max-w-sm"
            onClick={() => router.push("/login")}
            rightIcon={<ArrowRight className="h-4 w-4" aria-hidden="true" />}
          >
            Continue to Sign In
          </Button>
        </Card>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout>
      <Card className="border border-border bg-surface shadow-sm">
        <CardHeader className="p-6 pb-4 md:p-8">
          <div className="mb-1 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-primary">
            <KeyRound className="h-4 w-4" aria-hidden="true" />
            <span>Team Invitation</span>
          </div>
          <CardTitle className="text-xl font-bold text-text-main md:text-2xl">
            Activate Your Institutional Account
          </CardTitle>
          <CardDescription className="text-sm text-text-muted">
            You have been invited to join your team on the Inclusion Analytics Platform. Please set
            your password to get started.
          </CardDescription>
        </CardHeader>

        <CardContent className="p-6 pt-0 md:p-8">
          {generalError && (
            <div
              ref={errorSummaryRef}
              tabIndex={-1}
              role="alert"
              className="border-danger/40 mb-4 rounded-md border bg-danger-soft p-4 focus:outline-none focus:ring-2 focus:ring-danger"
            >
              <div className="flex items-start gap-2.5">
                <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-danger" aria-hidden="true" />
                <p className="text-xs text-text-main">{generalError}</p>
              </div>
            </div>
          )}

          <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-4">
            <div>
              <PasswordInput
                ref={passwordRef}
                label="Create Password"
                autoComplete="new-password"
                placeholder="Enter secure password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                error={touched.password ? errors.password : undefined}
                required
              />
              <PasswordStrengthMeter password={password} />
            </div>

            <PasswordInput
              ref={confirmPasswordRef}
              label="Confirm Password"
              autoComplete="new-password"
              placeholder="Re-enter password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              error={touched.confirmPassword ? errors.confirmPassword : undefined}
              required
            />

            <Button
              type="submit"
              variant="primary"
              className="mt-2 w-full"
              isLoading={isSubmitting}
              loadingText="Activating account..."
            >
              Set Password & Activate
            </Button>
          </form>
        </CardContent>

        <CardFooter className="border-border/40 flex justify-center border-t p-6 pt-0 text-xs text-text-muted md:p-8">
          <span>Already have an account? </span>
          <Link
            href="/login"
            className="ml-1 rounded font-semibold text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            Sign in
          </Link>
        </CardFooter>
      </Card>
    </AuthLayout>
  );
}

export default function AcceptInvitePage() {
  return (
    <React.Suspense fallback={<div className="min-h-screen bg-canvas" />}>
      <AcceptInviteForm />
    </React.Suspense>
  );
}
