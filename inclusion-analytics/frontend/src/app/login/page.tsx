"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertCircle, ArrowRight, Info, LogIn } from "lucide-react";
import { AuthLayout } from "@/components/auth/auth-layout";
import { useAuth } from "@/components/auth/auth-provider";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PasswordInput } from "@/components/ui/password-input";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { login } = useAuth();

  const nextUrl = searchParams.get("next") || "/dashboard";
  const wasSessionExpired = searchParams.get("expired") === "true";

  const [email, setEmail] = React.useState("admin@demo.com");
  const [password, setPassword] = React.useState("DemoAdmin123!");
  const [rememberMe, setRememberMe] = React.useState(true);

  const [touched, setTouched] = React.useState({ email: false, password: false });
  const [errors, setErrors] = React.useState<{ email?: string; password?: string }>({});
  const [generalError, setGeneralError] = React.useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = React.useState(false);

  const errorSummaryRef = React.useRef<HTMLDivElement>(null);
  const emailInputRef = React.useRef<HTMLInputElement>(null);
  const passwordInputRef = React.useRef<HTMLInputElement>(null);

  // Validate on blur
  const validateField = (field: "email" | "password", value: string) => {
    let err: string | undefined;
    if (field === "email") {
      if (!value.trim()) {
        err = "Email address is required.";
      } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
        err = "Please enter a valid email address.";
      }
    } else if (field === "password") {
      if (!value) {
        err = "Password is required.";
      }
    }
    setErrors((prev) => ({ ...prev, [field]: err }));
    return !err;
  };

  const handleBlur = (field: "email" | "password") => {
    setTouched((prev) => ({ ...prev, [field]: true }));
    if (field === "email") validateField("email", email);
    if (field === "password") validateField("password", password);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isSubmitting) return; // Prevent double submit

    setGeneralError(null);
    setTouched({ email: true, password: true });

    const isEmailValid = validateField("email", email);
    const isPasswordValid = validateField("password", password);

    if (!isEmailValid || !isPasswordValid) {
      // Focus moves to the first invalid field
      if (!isEmailValid) emailInputRef.current?.focus();
      else if (!isPasswordValid) passwordInputRef.current?.focus();
      return;
    }

    setIsSubmitting(true);
    try {
      await login(email, password);
      router.push(nextUrl);
    } catch (err: any) {
      // Security: Generic error message, never reveal whether email or password failed
      const msg = "Email or password is incorrect. Please verify and try again.";
      setGeneralError(msg);

      // Focus error summary for screen reader announcement
      setTimeout(() => {
        errorSummaryRef.current?.focus();
      }, 50);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthLayout>
      <Card className="border border-border bg-surface shadow-sm">
        <CardHeader className="p-6 pb-4 md:p-8">
          <CardTitle className="text-xl font-bold text-text-main md:text-2xl">
            Sign In to Your Account
          </CardTitle>
          <CardDescription className="text-sm text-text-muted">
            Access your institution&apos;s inclusion metrics, equity datasets, and explainable
            models.
          </CardDescription>
        </CardHeader>

        <CardContent className="p-6 pt-0 md:p-8">
          {/* Session Expiry Banner */}
          {wasSessionExpired && (
            <div className="mb-4">
              <Alert variant="warning" title="Session Expired">
                Your session has expired for your security. Please sign in again to continue where
                you left off.
              </Alert>
            </div>
          )}

          {/* Error Summary receiving focus on failed submit */}
          {generalError && (
            <div
              ref={errorSummaryRef}
              tabIndex={-1}
              role="alert"
              aria-labelledby="login-error-heading"
              className="border-danger/40 mb-4 rounded-md border bg-danger-soft p-4 focus:outline-none focus:ring-2 focus:ring-danger"
            >
              <div className="flex items-start gap-2.5">
                <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-danger" aria-hidden="true" />
                <div className="space-y-1">
                  <h4 id="login-error-heading" className="text-sm font-semibold text-danger">
                    Unable to sign in
                  </h4>
                  <p className="text-xs text-text-main">{generalError}</p>
                  {email.trim().toLowerCase() === "viewer@demo.com" && (
                    <p className="pt-1 text-xs text-text-muted">
                      Tip: For <strong className="text-text-main">viewer@demo.com</strong>, the demo
                      password is{" "}
                      <code className="font-mono font-semibold text-primary">DemoViewer123!</code>.{" "}
                      <button
                        type="button"
                        onClick={() => {
                          setPassword("DemoViewer123!");
                          setGeneralError(null);
                        }}
                        className="ml-1 font-semibold text-primary underline hover:text-primary-hover"
                      >
                        Fill correct password
                      </button>
                    </p>
                  )}
                  {email.trim().toLowerCase() === "admin@demo.com" && (
                    <p className="pt-1 text-xs text-text-muted">
                      Tip: For <strong className="text-text-main">admin@demo.com</strong>, the demo
                      password is{" "}
                      <code className="font-mono font-semibold text-primary">DemoAdmin123!</code>.{" "}
                      <button
                        type="button"
                        onClick={() => {
                          setPassword("DemoAdmin123!");
                          setGeneralError(null);
                        }}
                        className="ml-1 font-semibold text-primary underline hover:text-primary-hover"
                      >
                        Fill correct password
                      </button>
                    </p>
                  )}
                </div>
              </div>
            </div>
          )}

          <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-4">
            <Input
              ref={emailInputRef}
              label="Institutional Email"
              type="email"
              autoComplete="email"
              inputMode="email"
              placeholder="e.g. admin@demo.com"
              value={email}
              onChange={(e) => {
                const val = e.target.value;
                setEmail(val);
                // Smart sync for demo accounts
                if (
                  val.trim().toLowerCase() === "viewer@demo.com" &&
                  password === "DemoAdmin123!"
                ) {
                  setPassword("DemoViewer123!");
                } else if (
                  val.trim().toLowerCase() === "admin@demo.com" &&
                  password === "DemoViewer123!"
                ) {
                  setPassword("DemoAdmin123!");
                }
              }}
              onBlur={() => handleBlur("email")}
              error={touched.email ? errors.email : undefined}
              helperText="Use your institution's email domain."
              required
            />

            <PasswordInput
              ref={passwordInputRef}
              label="Password"
              autoComplete="current-password"
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onBlur={() => handleBlur("password")}
              error={touched.password ? errors.password : undefined}
              required
            />

            <div className="flex items-center justify-between pt-1">
              <Checkbox
                label="Remember me"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
              />
              <Link
                href="/forgot-password"
                className="-mx-1 rounded px-1 text-xs font-medium text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              >
                Forgot password?
              </Link>
            </div>

            <Button
              type="submit"
              variant="primary"
              className="mt-2 w-full"
              isLoading={isSubmitting}
              loadingText="Signing in..."
              leftIcon={<LogIn className="h-4 w-4" aria-hidden="true" />}
            >
              Sign In
            </Button>
          </form>

          {/* Quick Demo Credentials Helper */}
          <div className="border-border/80 bg-surface-elevated/40 mt-6 space-y-2.5 rounded-lg border p-3.5 text-xs text-text-muted">
            <div className="flex items-center gap-1.5 font-semibold text-text-main">
              <Info className="h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
              <span>Demo Quick Access (One-Click)</span>
            </div>
            <div className="grid grid-cols-1 gap-2 pt-0.5 sm:grid-cols-2">
              <button
                type="button"
                onClick={() => {
                  setEmail("admin@demo.com");
                  setPassword("DemoAdmin123!");
                  setGeneralError(null);
                  setErrors({});
                }}
                className={`flex items-center justify-between rounded-md border p-2.5 text-left transition-all ${
                  email === "admin@demo.com"
                    ? "bg-primary/10 border-primary shadow-sm"
                    : "border-border/60 hover:border-primary/40 bg-surface"
                }`}
              >
                <div>
                  <div className="flex items-center gap-1 font-semibold text-text-main">
                    <span>Admin</span>
                    <span className="text-[10px] font-normal text-text-muted">(full access)</span>
                  </div>
                  <div className="font-mono text-[10px] text-text-muted">admin@demo.com</div>
                </div>
                <span className="text-[11px] font-semibold text-primary">Load</span>
              </button>

              <button
                type="button"
                onClick={() => {
                  setEmail("viewer@demo.com");
                  setPassword("DemoViewer123!");
                  setGeneralError(null);
                  setErrors({});
                }}
                className={`flex items-center justify-between rounded-md border p-2.5 text-left transition-all ${
                  email === "viewer@demo.com"
                    ? "bg-primary/10 border-primary shadow-sm"
                    : "border-border/60 hover:border-primary/40 bg-surface"
                }`}
              >
                <div>
                  <div className="flex items-center gap-1 font-semibold text-text-main">
                    <span>Viewer</span>
                    <span className="text-[10px] font-normal text-text-muted">(read only)</span>
                  </div>
                  <div className="font-mono text-[10px] text-text-muted">viewer@demo.com</div>
                </div>
                <span className="text-[11px] font-semibold text-primary">Load</span>
              </button>
            </div>
          </div>
        </CardContent>

        <CardFooter className="border-border/40 flex flex-col items-center gap-3 border-t p-6 pt-0 text-xs text-text-muted md:p-8">
          <div>
            <span>New institution? </span>
            <Link
              href="/register"
              className="ml-1 inline-flex items-center gap-0.5 rounded font-semibold text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              Register your institution <ArrowRight className="h-3 w-3" aria-hidden="true" />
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

export default function LoginPage() {
  return (
    <React.Suspense fallback={<div className="min-h-screen bg-canvas" />}>
      <LoginForm />
    </React.Suspense>
  );
}
