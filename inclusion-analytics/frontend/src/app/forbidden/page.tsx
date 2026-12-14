"use client";

import * as React from "react";
import Link from "next/link";
import { ArrowLeft, Lock, ShieldAlert } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export default function ForbiddenPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-canvas p-4 text-text-main">
      <Card className="w-full max-w-md border border-border bg-surface p-6 text-center shadow-lg sm:p-8">
        <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-danger-soft text-danger shadow-sm">
          <Lock className="h-8 w-8" aria-hidden="true" />
        </div>

        <div className="mb-2">
          <Badge variant="danger" showDefaultIcon={false}>
            <ShieldAlert className="mr-1 h-3.5 w-3.5" aria-hidden="true" />
            403 · Access Restricted
          </Badge>
        </div>

        <CardTitle className="mt-2 text-xl font-bold text-text-main md:text-2xl">
          Administrative Privileges Required
        </CardTitle>

        <CardDescription className="mt-2 text-sm text-text-muted">
          You do not have permission to access this resource. This section requires an{" "}
          <strong>Administrator</strong> role for your institution.
        </CardDescription>

        <div className="mt-6 flex flex-col items-center justify-center gap-3 sm:flex-row">
          <Link href="/dashboard" className="w-full sm:w-auto">
            <Button variant="primary" className="w-full">
              <ArrowLeft className="mr-2 h-4 w-4" aria-hidden="true" />
              Return to Dashboard
            </Button>
          </Link>
          <Link href="/settings" className="w-full sm:w-auto">
            <Button variant="secondary" className="w-full">
              View Account Role
            </Button>
          </Link>
        </div>
      </Card>
    </div>
  );
}
