"use client";

import React, { Component, ErrorInfo, ReactNode } from "react";
import { AlertCircle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null,
  };

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error("Uncaught frontend error:", error, errorInfo);
  }

  private handleReset = () => {
    this.setState({ hasError: false, error: null });
  };

  public render() {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback;
      }

      return (
        <div
          role="alert"
          className="flex min-h-[320px] flex-col items-center justify-center rounded-lg border border-border bg-surface p-8 text-center shadow-sm"
        >
          <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-danger-soft text-danger">
            <AlertCircle className="h-6 w-6" aria-hidden="true" />
          </div>
          <h2 className="mb-1 text-lg font-semibold text-text-main">
            An unexpected error occurred
          </h2>
          <p className="mb-6 max-w-md text-sm text-text-muted">
            We encountered a problem while rendering this section. Your data is safe and the issue
            has been recorded.
          </p>
          <Button
            variant="secondary"
            onClick={this.handleReset}
            leftIcon={<RefreshCw className="h-4 w-4" aria-hidden="true" />}
          >
            Try again
          </Button>
        </div>
      );
    }

    return this.props.children;
  }
}
