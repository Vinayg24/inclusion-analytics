"use client";

import * as React from "react";
import Link from "next/link";
import {
  Building2,
  Check,
  CheckCircle2,
  Computer,
  Eye,
  KeyRound,
  Laptop,
  Lock,
  Mail,
  Moon,
  ShieldCheck,
  Smartphone,
  Sun,
  User,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { useAuth } from "@/components/auth/auth-provider";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PasswordInput } from "@/components/ui/password-input";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Alert } from "@/components/ui/alert";
import { PasswordStrengthMeter } from "@/components/auth/password-strength-meter";
import { addToast } from "@/components/feedback/toast";

export default function SettingsPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";

  // Name Update State
  const [displayName, setDisplayName] = React.useState(
    user?.email ? user.email.split("@")[0].replace(".", " ") : "Demo User"
  );
  const [isUpdatingName, setIsUpdatingName] = React.useState(false);

  // Password State
  const [currentPassword, setCurrentPassword] = React.useState("");
  const [newPassword, setNewPassword] = React.useState("");
  const [confirmPassword, setConfirmPassword] = React.useState("");
  const [isUpdatingPassword, setIsUpdatingPassword] = React.useState(false);
  const [passwordError, setPasswordError] = React.useState("");

  // Theme Preference State
  const [themePreference, setThemePreference] = React.useState<"light" | "dark" | "system">(
    "light"
  );

  React.useEffect(() => {
    const stored =
      (localStorage.getItem("ia_theme_preference") as "light" | "dark" | "system") || "light";
    setThemePreference(stored);
  }, []);

  const handleThemeChange = (pref: "light" | "dark" | "system") => {
    setThemePreference(pref);
    localStorage.setItem("ia_theme_preference", pref);

    const isDark =
      pref === "dark" ||
      (pref === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);

    if (isDark) {
      document.documentElement.classList.add("dark");
    } else {
      document.documentElement.classList.remove("dark");
    }

    addToast({
      type: "success",
      title: "Theme Updated",
      message: `Appearance preference set to ${pref.charAt(0).toUpperCase() + pref.slice(1)}.`,
    });
  };

  const handleNameSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!displayName.trim()) return;

    setIsUpdatingName(true);
    setTimeout(() => {
      setIsUpdatingName(false);
      addToast({
        type: "success",
        title: "Profile Updated",
        message: "Your display name has been saved.",
      });
    }, 600);
  };

  const handlePasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setPasswordError("");

    if (!currentPassword) {
      setPasswordError("Please enter your current password.");
      return;
    }
    if (newPassword.length < 8) {
      setPasswordError("New password must be at least 8 characters.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setPasswordError("New passwords do not match.");
      return;
    }

    setIsUpdatingPassword(true);
    setTimeout(() => {
      setIsUpdatingPassword(false);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      addToast({
        type: "success",
        title: "Password Updated",
        message: "Your password has been changed successfully.",
      });
    }, 800);
  };

  return (
    <ProtectedRoute>
      <AppShell
        title="Account Settings"
        breadcrumbs={[{ label: "Home", href: "/dashboard" }, { label: "Settings" }]}
      >
        <div className="mx-auto flex max-w-4xl flex-col gap-6">
          {/* Header */}
          <div className="flex flex-col gap-1 rounded-lg border border-border bg-surface p-6 shadow-sm">
            <h1 className="text-xl font-bold tracking-tight text-text-main md:text-2xl">
              Account & Profile Settings
            </h1>
            <p className="text-sm text-text-muted">
              Manage your personal credentials, appearance preference, institutional role, and
              active sessions.
            </p>
          </div>

          {/* Profile Overview Card */}
          <Card className="border-border bg-surface shadow-sm">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-lg font-bold text-text-main">
                <User className="h-5 w-5 text-primary" aria-hidden="true" />
                Profile Information
              </CardTitle>
              <CardDescription className="text-sm text-text-muted">
                Your institutional identity and permission scope.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <form onSubmit={handleNameSubmit} className="space-y-4">
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div>
                    <label
                      htmlFor="display-name"
                      className="mb-1 block text-xs font-semibold uppercase tracking-wider text-text-main"
                    >
                      Display Name
                    </label>
                    <Input
                      id="display-name"
                      value={displayName}
                      onChange={(e) => setDisplayName(e.target.value)}
                      placeholder="Your full name"
                      required
                    />
                  </div>

                  <div>
                    <label
                      htmlFor="email-address"
                      className="mb-1 block text-xs font-semibold uppercase tracking-wider text-text-muted"
                    >
                      Email Address
                    </label>
                    <Input
                      id="email-address"
                      value={user?.email || "viewer@demo.com"}
                      readOnly
                      className="bg-canvas/50 cursor-not-allowed text-text-muted"
                    />
                  </div>
                </div>

                <div className="flex items-center justify-between pt-1">
                  <span className="text-[11px] text-text-muted">
                    Assigned domain: <strong>{user?.tenant?.domain || "demo.com"}</strong>
                  </span>
                  <Button variant="outline" size="sm" type="submit" loading={isUpdatingName}>
                    Save Profile
                  </Button>
                </div>
              </form>

              <div className="border-t border-border pt-2">
                <label className="mb-1 block text-xs font-semibold uppercase tracking-wider text-text-muted">
                  Assigned Institutional Role
                </label>
                <div className="bg-canvas/40 flex items-center justify-between rounded-lg border border-border p-3">
                  <div className="flex items-center gap-2">
                    {isAdmin ? (
                      <Badge variant="primary" showDefaultIcon={false}>
                        <ShieldCheck className="mr-1 h-3.5 w-3.5" aria-hidden="true" />
                        Administrator (Full Access)
                      </Badge>
                    ) : (
                      <Badge variant="default" showDefaultIcon={false}>
                        <Eye className="mr-1 h-3.5 w-3.5" aria-hidden="true" />
                        Viewer (Read Only)
                      </Badge>
                    )}
                    <span className="text-xs text-text-muted">
                      {isAdmin
                        ? "Can upload datasets, view compensation data, and configure tenant thresholds."
                        : "Can inspect institutional summaries and privacy-suppressed disparity reports."}
                    </span>
                  </div>
                </div>
              </div>

              {/* Institution link card for Admins */}
              {isAdmin && (
                <div className="border-primary/20 bg-primary-soft/40 mt-2 flex flex-col justify-between gap-3 rounded-lg border p-4 sm:flex-row sm:items-center">
                  <div className="flex items-start gap-3">
                    <Building2 className="mt-0.5 h-5 w-5 shrink-0 text-primary" />
                    <div>
                      <p className="text-sm font-semibold text-text-main">
                        Institutional Configuration
                      </p>
                      <p className="text-xs text-text-muted">
                        Configure institutional domain, $k \ge 5$ differential privacy thresholds,
                        and audit logging.
                      </p>
                    </div>
                  </div>
                  <Link href="/settings/tenant">
                    <Button variant="primary" size="sm">
                      Manage Institution
                    </Button>
                  </Link>
                </div>
              )}

              {/* Privacy and Data Controls for Admins */}
              {isAdmin && (
                <div className="border-border bg-surface mt-2 flex flex-col justify-between gap-3 rounded-lg border p-4 sm:flex-row sm:items-center">
                  <div className="flex items-start gap-3">
                    <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-primary" />
                    <div>
                      <p className="text-sm font-semibold text-text-main">
                        Privacy & Data Controls
                      </p>
                      <p className="text-xs text-text-muted">
                        Manage retention limits, explanation toggles, data bundle exports, and erasure controls.
                      </p>
                    </div>
                  </div>
                  <Link href="/settings/privacy">
                    <Button variant="primary" size="sm">
                      Privacy Controls
                    </Button>
                  </Link>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Theme Preference Card */}
          <Card className="border-border bg-surface shadow-sm">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-lg font-bold text-text-main">
                <Sun className="h-5 w-5 text-primary" aria-hidden="true" />
                Appearance & Theme
              </CardTitle>
              <CardDescription className="text-sm text-text-muted">
                Choose how Inclusion Analytics looks to you. Cream Light is our default brand
                identity.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <button
                  type="button"
                  onClick={() => handleThemeChange("light")}
                  className={`flex min-h-[44px] flex-col gap-2 rounded-xl border p-4 text-left transition-all ${
                    themePreference === "light"
                      ? "bg-primary-soft/50 border-primary ring-2 ring-primary"
                      : "hover:border-primary/50 border-border bg-surface"
                  }`}
                  aria-pressed={themePreference === "light"}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 text-sm font-semibold text-text-main">
                      <Sun className="h-4 w-4 text-amber-600" aria-hidden="true" />
                      Cream Light
                    </div>
                    {themePreference === "light" && <Check className="h-4 w-4 text-primary" />}
                  </div>
                  <p className="text-xs text-text-muted">
                    Warm cream canvas (#FFF0D5) with deep navy typography.
                  </p>
                </button>

                <button
                  type="button"
                  onClick={() => handleThemeChange("dark")}
                  className={`flex min-h-[44px] flex-col gap-2 rounded-xl border p-4 text-left transition-all ${
                    themePreference === "dark"
                      ? "bg-primary-soft/50 border-primary ring-2 ring-primary"
                      : "hover:border-primary/50 border-border bg-surface"
                  }`}
                  aria-pressed={themePreference === "dark"}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 text-sm font-semibold text-text-main">
                      <Moon className="h-4 w-4 text-primary" aria-hidden="true" />
                      Deep Dark
                    </div>
                    {themePreference === "dark" && <Check className="h-4 w-4 text-primary" />}
                  </div>
                  <p className="text-xs text-text-muted">
                    Three-level dark elevation with electric yellow accents.
                  </p>
                </button>

                <button
                  type="button"
                  onClick={() => handleThemeChange("system")}
                  className={`flex min-h-[44px] flex-col gap-2 rounded-xl border p-4 text-left transition-all ${
                    themePreference === "system"
                      ? "bg-primary-soft/50 border-primary ring-2 ring-primary"
                      : "hover:border-primary/50 border-border bg-surface"
                  }`}
                  aria-pressed={themePreference === "system"}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 text-sm font-semibold text-text-main">
                      <Computer className="h-4 w-4 text-text-muted" aria-hidden="true" />
                      System Sync
                    </div>
                    {themePreference === "system" && <Check className="h-4 w-4 text-primary" />}
                  </div>
                  <p className="text-xs text-text-muted">
                    Automatically adapts to your operating system preference.
                  </p>
                </button>
              </div>
            </CardContent>
          </Card>

          {/* Change Password Form */}
          <Card className="border-border bg-surface shadow-sm">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-lg font-bold text-text-main">
                <KeyRound className="h-5 w-5 text-primary" aria-hidden="true" />
                Change Password
              </CardTitle>
              <CardDescription className="text-sm text-text-muted">
                Ensure your account uses a strong, unique password.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handlePasswordSubmit} className="max-w-lg space-y-4">
                {passwordError && (
                  <Alert variant="danger" title="Validation Error" description={passwordError} />
                )}

                <div>
                  <label
                    htmlFor="current-password"
                    className="mb-1 block text-xs font-semibold uppercase tracking-wider text-text-main"
                  >
                    Current Password
                  </label>
                  <PasswordInput
                    id="current-password"
                    value={currentPassword}
                    onChange={(e) => setCurrentPassword(e.target.value)}
                    required
                  />
                </div>

                <div>
                  <label
                    htmlFor="new-password"
                    className="mb-1 block text-xs font-semibold uppercase tracking-wider text-text-main"
                  >
                    New Password
                  </label>
                  <PasswordInput
                    id="new-password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    required
                  />
                  {newPassword && (
                    <div className="mt-2">
                      <PasswordStrengthMeter password={newPassword} />
                    </div>
                  )}
                </div>

                <div>
                  <label
                    htmlFor="confirm-password"
                    className="mb-1 block text-xs font-semibold uppercase tracking-wider text-text-main"
                  >
                    Confirm New Password
                  </label>
                  <PasswordInput
                    id="confirm-password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    required
                  />
                </div>

                <div className="pt-2">
                  <Button variant="primary" type="submit" loading={isUpdatingPassword}>
                    Update Password
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          {/* Active Sessions List */}
          <Card className="border-border bg-surface shadow-sm">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-lg font-bold text-text-main">
                <Laptop className="h-5 w-5 text-primary" aria-hidden="true" />
                Active Sessions
              </CardTitle>
              <CardDescription className="text-sm text-text-muted">
                Devices currently signed into your account.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="divide-y divide-border overflow-hidden rounded-lg border border-border">
                <div className="bg-canvas/40 flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary-soft text-primary">
                      <Laptop className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-text-main">
                          Current Browser Session
                        </span>
                        <Badge variant="success" size="sm" showDefaultIcon={false}>
                          Active Now
                        </Badge>
                      </div>
                      <p className="text-xs text-text-muted">
                        Windows · Chrome · IP 127.0.0.1 (Localhost)
                      </p>
                    </div>
                  </div>
                  <span className="text-xs font-medium text-text-muted">This device</span>
                </div>

                <div className="flex flex-col justify-between gap-3 bg-surface p-4 sm:flex-row sm:items-center">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-border bg-surface-elevated text-text-muted">
                      <Smartphone className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <div>
                      <span className="text-sm font-medium text-text-main">
                        Mobile Safari (iOS)
                      </span>
                      <p className="text-xs text-text-muted">
                        Last active 3 days ago · Institutional VPN
                      </p>
                    </div>
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      addToast({
                        type: "info",
                        title: "Session Revoked",
                        message: "The mobile session has been logged out.",
                      });
                    }}
                  >
                    Revoke
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
