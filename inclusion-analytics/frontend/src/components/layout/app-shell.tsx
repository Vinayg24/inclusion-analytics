"use client";

import * as React from "react";
import { Sidebar } from "./sidebar";
import { TopBar } from "./top-bar";
import { BottomNav } from "./bottom-nav";
import { SkipLink } from "./skip-link";
import { ToastContainer } from "@/components/feedback/toast";
import { ErrorBoundary } from "@/components/feedback/error-boundary";
import { BreadcrumbItem } from "./breadcrumbs";

export interface AppShellProps {
  children: React.ReactNode;
  title?: string;
  breadcrumbs?: BreadcrumbItem[];
}

export function AppShell({ children, title, breadcrumbs }: AppShellProps) {
  const [isCollapsed, setIsCollapsed] = React.useState(false);
  const [isOpenMobile, setIsOpenMobile] = React.useState(false);

  return (
    <div className="flex min-h-screen flex-col bg-canvas text-text-main antialiased">
      <SkipLink />
      <ToastContainer />

      <div className="flex w-full flex-1">
        {/* Responsive Sidebar */}
        <Sidebar
          isCollapsed={isCollapsed}
          onToggleCollapse={() => setIsCollapsed((prev) => !prev)}
          isOpenMobile={isOpenMobile}
          onCloseMobile={() => setIsOpenMobile(false)}
        />

        {/* Main Content Area */}
        <div className="flex min-w-0 flex-1 flex-col pb-16 sm:pb-0">
          <TopBar
            title={title}
            breadcrumbs={breadcrumbs}
            onOpenMobileNav={() => setIsOpenMobile(true)}
          />

          <main
            id="main-content"
            tabIndex={-1}
            className="flex-1 p-4 focus:outline-none md:p-6 lg:p-8"
          >
            <ErrorBoundary>{children}</ErrorBoundary>
          </main>

          {/* Statutory Footer with License & Attribution */}
          <footer className="border-t border-border/80 bg-surface/50 px-4 py-3 text-[11px] text-text-muted text-center sm:px-6">
            <p className="space-y-1">
              <span>
                Inclusion Analytics Platform &bull; Public survey benchmark data under{" "}
                <a
                  href="https://opendatacommons.org/licenses/odbl/1-0/"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-medium text-primary hover:underline"
                >
                  ODbL v1.0
                </a>{" "}
                (Stack Exchange Inc.).
              </span>{" "}
              <span className="block sm:inline sm:before:content-['•_']">
                Contains public sector information licensed under the{" "}
                <a
                  href="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-medium text-primary hover:underline"
                >
                  Open Government Licence v3.0
                </a>
                .
              </span>
            </p>
          </footer>
        </div>
      </div>

      {/* Mobile Bottom Navigation (<640px) */}
      <BottomNav />
    </div>
  );
}
