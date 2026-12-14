"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter, usePathname } from "next/navigation";
import { Lock, ShieldAlert } from "lucide-react";
import { useAuth } from "./auth-provider";
import { RoleName } from "@/types/models";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";

export interface ProtectedRouteProps {
  children: React.ReactNode;
  requiredRole?: RoleName;
}

export function ProtectedRoute({ children, requiredRole }: ProtectedRouteProps) {
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  // Redirect unauthenticated users safely in an effect
  React.useEffect(() => {
    if (!isLoading && !user) {
      const returnUrl = encodeURIComponent(pathname);
      router.push(`/login?next=${returnUrl}`);
    }
  }, [isLoading, user, pathname, router]);

  // If still loading session from /api/auth/me
  if (isLoading) {
    return (
      <div
        role="status"
        aria-live="polite"
        className="flex min-h-[50vh] w-full flex-col items-center justify-center gap-3 p-8"
      >
        <Spinner size="lg" label="Checking authorization..." />
        <p className="text-sm text-text-muted">Verifying your institutional access...</p>
      </div>
    );
  }

  // If unauthenticated, hold render until redirect completes
  if (!user) {
    return null;
  }

  // If user role does not satisfy requiredRole -> Render friendly 403 page
  if (requiredRole && user.role !== requiredRole) {
    return (
      <div className="flex min-h-[60vh] w-full items-center justify-center p-4">
        <Card className="w-full max-w-md border border-border bg-surface p-6 text-center shadow-md sm:p-8">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-danger-soft text-danger shadow-sm">
            <Lock className="h-7 w-7" aria-hidden="true" />
          </div>
          <CardTitle className="text-xl font-bold text-text-main md:text-2xl">
            You don&apos;t have access to this page
          </CardTitle>
          <CardDescription className="mt-2 text-sm text-text-muted">
            This section is restricted to <strong>{requiredRole}</strong> accounts. Your current
            account is registered with the <strong className="capitalize">{user.role}</strong> role.
          </CardDescription>

          <div className="mt-6 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <Link href="/dashboard" className="w-full sm:w-auto">
              <Button variant="primary" className="w-full">
                Back to Dashboard
              </Button>
            </Link>
            <Link href="/settings" className="w-full sm:w-auto">
              <Button variant="secondary" className="w-full">
                View Account
              </Button>
            </Link>
          </div>
        </Card>
      </div>
    );
  }

  return <>{children}</>;
}
