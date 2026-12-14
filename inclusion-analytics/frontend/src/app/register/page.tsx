"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Building2,
  Check,
  CheckCircle2,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { AuthLayout } from "@/components/auth/auth-layout";
import { PasswordStrengthMeter, evaluatePassword } from "@/components/auth/password-strength-meter";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PasswordInput } from "@/components/ui/password-input";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useAuth } from "@/components/auth/auth-provider";

export default function RegisterPage() {
  const router = useRouter();
  const { refreshUser } = useAuth();

  const [step, setStep] = React.useState<1 | 2>(1);

  // Form State (Preserved across steps)
  const [formData, setFormData] = React.useState({
    institutionName: "",
    domain: "",
    fullName: "",
    email: "",
    password: "",
    confirmPassword: "",
  });

  const [touched, setTouched] = React.useState<Record<string, boolean>>({});
  const [fieldErrors, setFieldErrors] = React.useState<Record<string, string>>({});
  const [submitError, setSubmitError] = React.useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [isSuccess, setIsSuccess] = React.useState(false);

  const errorSummaryRef = React.useRef<HTMLDivElement>(null);
  const stepHeadingRef = React.useRef<HTMLHeadingElement>(null);

  // Field element refs for focus management
  const instNameRef = React.useRef<HTMLInputElement>(null);
  const domainRef = React.useRef<HTMLInputElement>(null);
  const fullNameRef = React.useRef<HTMLInputElement>(null);
  const emailRef = React.useRef<HTMLInputElement>(null);
  const passwordRef = React.useRef<HTMLInputElement>(null);
  const confirmPasswordRef = React.useRef<HTMLInputElement>(null);

  const validateStep1 = () => {
    const errs: Record<string, string> = {};
    if (!formData.institutionName.trim()) {
      errs.institutionName = "Institution name is required.";
    }
    if (!formData.domain.trim()) {
      errs.domain = "Domain identifier is required.";
    } else if (!/^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/.test(formData.domain.trim())) {
      errs.domain = "Please enter a valid domain (e.g. university.edu).";
    }
    setFieldErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const validateStep2 = () => {
    const errs: Record<string, string> = {};
    if (!formData.fullName.trim()) {
      errs.fullName = "Administrator full name is required.";
    }
    if (!formData.email.trim()) {
      errs.email = "Administrator email is required.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email.trim())) {
      errs.email = "Please enter a valid email address.";
    }

    const { isStrong } = evaluatePassword(formData.password);
    if (!formData.password) {
      errs.password = "Password is required.";
    } else if (!isStrong) {
      errs.password = "Password must meet all 4 complexity requirements.";
    }

    if (formData.confirmPassword !== formData.password) {
      errs.confirmPassword = "Passwords do not match.";
    }

    setFieldErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleNext = (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitError(null);
    setTouched((prev) => ({ ...prev, institutionName: true, domain: true }));

    if (validateStep1()) {
      setStep(2);
      setTimeout(() => stepHeadingRef.current?.focus(), 50);
    } else {
      // Focus first invalid field
      if (!formData.institutionName.trim()) instNameRef.current?.focus();
      else if (!formData.domain.trim()) domainRef.current?.focus();
    }
  };

  const handleBack = () => {
    setSubmitError(null);
    setStep(1);
    setTimeout(() => stepHeadingRef.current?.focus(), 50);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isSubmitting) return;

    setSubmitError(null);
    setTouched((prev) => ({
      ...prev,
      fullName: true,
      email: true,
      password: true,
      confirmPassword: true,
    }));

    if (!validateStep2()) {
      if (!formData.fullName.trim()) fullNameRef.current?.focus();
      else if (!formData.email.trim()) emailRef.current?.focus();
      else if (!formData.password) passwordRef.current?.focus();
      else if (formData.confirmPassword !== formData.password) confirmPasswordRef.current?.focus();
      return;
    }

    setIsSubmitting(true);
    try {
      const res = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: formData.institutionName.trim(),
          domain: formData.domain.trim().toLowerCase(),
          admin_email: formData.email.trim().toLowerCase(),
          admin_password: formData.password,
        }),
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(
          data?.error?.message || "Registration failed. Domain or email may already be in use."
        );
      }

      await refreshUser();
      setIsSuccess(true);
    } catch (err: any) {
      setSubmitError(err.message || "Failed to complete institutional onboarding.");
      setTimeout(() => {
        errorSummaryRef.current?.focus();
      }, 50);
    } finally {
      setIsSubmitting(false);
    }
  };

  // ── Success Welcome Screen ──
  if (isSuccess) {
    return (
      <AuthLayout>
        <Card className="border border-border bg-surface p-6 text-center shadow-sm md:p-10">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-success-soft text-success shadow-sm">
            <CheckCircle2 className="h-8 w-8" aria-hidden="true" />
          </div>
          <CardTitle className="text-2xl font-bold text-text-main">
            Welcome to Inclusion Analytics!
          </CardTitle>
          <CardDescription className="mx-auto mt-2 max-w-md text-sm text-text-muted">
            Your institutional tenant{" "}
            <strong className="text-text-main">{formData.institutionName}</strong> has been
            provisioned with full administrative access.
          </CardDescription>

          <div className="bg-canvas/60 mx-auto my-6 max-w-sm space-y-1.5 rounded-md border border-border p-4 text-left text-xs">
            <div className="flex justify-between">
              <span className="text-text-muted">Tenant Domain:</span>
              <strong className="text-text-main">{formData.domain}</strong>
            </div>
            <div className="flex justify-between">
              <span className="text-text-muted">Admin Account:</span>
              <strong className="text-text-main">{formData.email}</strong>
            </div>
            <div className="flex justify-between">
              <span className="text-text-muted">Privacy Protection:</span>
              <span className="font-semibold text-success">Active (k ≥ 5)</span>
            </div>
          </div>

          <Button
            variant="primary"
            size="lg"
            className="mx-auto w-full max-w-sm"
            onClick={() => router.push("/dashboard")}
            rightIcon={<ArrowRight className="h-4 w-4" aria-hidden="true" />}
          >
            Go to Your Dashboard
          </Button>
        </Card>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout>
      <Card className="border border-border bg-surface shadow-sm">
        {/* Stepper Header */}
        <CardHeader className="p-6 pb-4 md:p-8">
          <div className="mb-3 flex items-center justify-between text-xs font-medium text-text-muted">
            <span>Step {step} of 2</span>
            <span>{step === 1 ? "Institution Details" : "Primary Administrator"}</span>
          </div>

          {/* Accessible Step Progress Indicator */}
          <div
            role="progressbar"
            aria-valuenow={step}
            aria-valuemin={1}
            aria-valuemax={2}
            aria-label="Registration step progress"
            className="bg-border-decorative/40 mb-4 h-1.5 w-full overflow-hidden rounded-full"
          >
            <div
              className="h-full bg-primary transition-all duration-300 ease-out"
              style={{ width: step === 1 ? "50%" : "100%" }}
            />
          </div>

          <h2
            ref={stepHeadingRef}
            tabIndex={-1}
            className="text-xl font-bold text-text-main focus:outline-none md:text-2xl"
          >
            {step === 1 ? "Register Your Institution" : "Create Primary Administrator"}
          </h2>
          <CardDescription className="text-sm text-text-muted">
            {step === 1
              ? "Set up your tenant partition with institutional boundary isolation."
              : "Provision your first administrative account with full dataset access."}
          </CardDescription>
        </CardHeader>

        <CardContent className="p-6 pt-0 md:p-8">
          {/* Error Summary Alert */}
          {submitError && (
            <div
              ref={errorSummaryRef}
              tabIndex={-1}
              role="alert"
              aria-labelledby="reg-error-heading"
              className="border-danger/40 mb-4 rounded-md border bg-danger-soft p-4 focus:outline-none focus:ring-2 focus:ring-danger"
            >
              <div className="flex items-start gap-2.5">
                <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-danger" aria-hidden="true" />
                <div>
                  <h4 id="reg-error-heading" className="text-sm font-semibold text-danger">
                    Registration Error
                  </h4>
                  <p className="mt-0.5 text-xs text-text-main">{submitError}</p>
                </div>
              </div>
            </div>
          )}

          {step === 1 ? (
            /* ── STEP 1: Institution Details ── */
            <form onSubmit={handleNext} noValidate className="flex flex-col gap-4">
              <Input
                ref={instNameRef}
                label="Institution Name"
                placeholder="e.g. State University or Acme Corp"
                value={formData.institutionName}
                onChange={(e) => setFormData({ ...formData, institutionName: e.target.value })}
                error={touched.institutionName ? fieldErrors.institutionName : undefined}
                helperText="Official legal or institutional name."
                required
              />

              <Input
                ref={domainRef}
                label="Tenant Domain Identifier"
                placeholder="e.g. stateuni.edu"
                value={formData.domain}
                onChange={(e) => setFormData({ ...formData, domain: e.target.value })}
                error={touched.domain ? fieldErrors.domain : undefined}
                helperText="Unique domain partition (e.g. your academic or corporate domain)."
                required
              />

              <Button
                type="submit"
                variant="primary"
                className="mt-2 w-full"
                rightIcon={<ArrowRight className="h-4 w-4" aria-hidden="true" />}
              >
                Continue to Admin Account
              </Button>
            </form>
          ) : (
            /* ── STEP 2: Administrator Credentials ── */
            <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-4">
              <Input
                ref={fullNameRef}
                label="Full Name"
                autoComplete="name"
                placeholder="Dr. Eleanor Vance"
                value={formData.fullName}
                onChange={(e) => setFormData({ ...formData, fullName: e.target.value })}
                error={touched.fullName ? fieldErrors.fullName : undefined}
                required
              />

              <Input
                ref={emailRef}
                label="Admin Institutional Email"
                type="email"
                autoComplete="email"
                inputMode="email"
                placeholder={`admin@${formData.domain || "institution.edu"}`}
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                error={touched.email ? fieldErrors.email : undefined}
                required
              />

              <div>
                <PasswordInput
                  ref={passwordRef}
                  label="Password"
                  autoComplete="new-password"
                  placeholder="Create secure password"
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                  error={touched.password ? fieldErrors.password : undefined}
                  required
                />
                {/* Live Password Strength Meter */}
                <PasswordStrengthMeter password={formData.password} />
              </div>

              <PasswordInput
                ref={confirmPasswordRef}
                label="Confirm Password"
                autoComplete="new-password"
                placeholder="Re-enter password"
                value={formData.confirmPassword}
                onChange={(e) => setFormData({ ...formData, confirmPassword: e.target.value })}
                error={touched.confirmPassword ? fieldErrors.confirmPassword : undefined}
                required
              />

              <div className="flex items-center gap-3 pt-2">
                <Button
                  type="button"
                  variant="secondary"
                  onClick={handleBack}
                  leftIcon={<ArrowLeft className="h-4 w-4" aria-hidden="true" />}
                  className="w-1/3"
                >
                  Back
                </Button>
                <Button
                  type="submit"
                  variant="primary"
                  className="w-2/3"
                  isLoading={isSubmitting}
                  loadingText="Creating tenant..."
                >
                  Complete Registration
                </Button>
              </div>
            </form>
          )}
        </CardContent>

        <CardFooter className="border-border/40 flex flex-col items-center gap-3 border-t p-6 pt-0 text-xs text-text-muted md:p-8">
          <div>
            <span>Already registered? </span>
            <Link
              href="/login"
              className="ml-1 rounded font-semibold text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              Sign in to existing tenant
            </Link>
          </div>
          <div className="flex items-center gap-3 text-[11px] text-text-muted pt-1">
            <Link href="/privacy" className="hover:underline text-text-muted hover:text-foreground">
              Privacy Policy
            </Link>
            <span>·</span>
            <Link href="/terms" className="hover:underline text-text-muted hover:text-foreground">
              Terms of Service
            </Link>
          </div>
        </CardFooter>
      </Card>
    </AuthLayout>
  );
}
