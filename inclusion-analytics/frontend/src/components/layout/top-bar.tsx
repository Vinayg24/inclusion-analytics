"use client";

import * as React from "react";
import { Eye, LogOut, Menu, ShieldCheck, UserCheck } from "lucide-react";
import { ThemeToggle } from "./theme-toggle";
import { BreadcrumbItem, Breadcrumbs } from "./breadcrumbs";
import { IconButton } from "@/components/ui/icon-button";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/components/auth/auth-provider";
import { PublicDataBadge } from "./public-data-badge";

export interface TopBarProps {
  onOpenMobileNav: () => void;
  title?: string;
  breadcrumbs?: BreadcrumbItem[];
  userEmail?: string;
  tenantName?: string;
}

export function TopBar({
  onOpenMobileNav,
  breadcrumbs,
  userEmail: propEmail,
  tenantName: propTenant,
}: TopBarProps) {
  const { user, logout } = useAuth();
  const [isMenuOpen, setIsMenuOpen] = React.useState(false);
  const menuRef = React.useRef<HTMLDivElement>(null);

  const displayEmail = user?.email || propEmail || "user@demo.com";
  const displayTenant = propTenant || "Demo University";
  const role = user?.role || "viewer";

  // Close user menu on outside click
  React.useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setIsMenuOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleLogout = async () => {
    try {
      await logout();
    } catch {
      if (typeof window !== "undefined") {
        window.location.href = "/login";
      }
    }
  };

  return (
    <header className="shadow-xs sticky top-0 z-20 flex h-14 w-full select-none items-center justify-between border-b border-border bg-surface px-4 md:px-6">
      {/* ── Left Area: Mobile Menu Trigger + Breadcrumbs (No duplicate page title) ── */}
      <div className="flex items-center gap-3 overflow-hidden md:gap-4">
        <IconButton
          variant="ghost"
          size="sm"
          aria-label="Open navigation menu"
          onClick={onOpenMobileNav}
          className="text-text-muted hover:text-text-main lg:hidden"
        >
          <Menu className="h-5 w-5" aria-hidden="true" />
        </IconButton>

        <div className="flex items-center overflow-hidden">
          {breadcrumbs && breadcrumbs.length > 0 && <Breadcrumbs items={breadcrumbs} />}
        </div>
      </div>

      {/* ── Right Area: Public Survey Badge, Role Badge, Theme Toggle & User Menu ── */}
      <div className="flex items-center gap-2 sm:gap-3">
        {/* Public Data Lab Benchmark Badge */}
        {displayTenant.toLowerCase().includes("public") && (
          <div className="hidden lg:inline-flex">
            <PublicDataBadge sourceName="Stack Overflow Developer Survey" sourceVersion="2026" />
          </div>
        )}

        {/* Role Badge with dot style */}
        <div className="hidden sm:inline-flex">
          {role === "admin" ? (
            <Badge variant="primary" showDefaultIcon={false}>
              <ShieldCheck className="mr-1 h-3.5 w-3.5 text-primary" aria-hidden="true" />
              Admin
            </Badge>
          ) : (
            <Badge variant="default" showDefaultIcon={false}>
              <Eye className="mr-1 h-3.5 w-3.5 text-text-muted" aria-hidden="true" />
              Viewer
            </Badge>
          )}
        </div>

        <ThemeToggle />

        {/* User Menu Dropdown */}
        <div ref={menuRef} className="relative">
          <button
            type="button"
            aria-label="User account menu"
            aria-expanded={isMenuOpen}
            aria-haspopup="true"
            onClick={() => setIsMenuOpen((prev) => !prev)}
            className="hover:bg-primary-soft/60 flex min-h-[44px] items-center gap-2 rounded-lg px-2.5 py-1 text-sm font-medium text-text-main transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-canvas"
          >
            <div className="shadow-xs flex h-8 w-8 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">
              <UserCheck className="h-4 w-4" aria-hidden="true" />
            </div>
            <div className="hidden flex-col text-left leading-tight md:flex">
              <span className="max-w-[140px] truncate text-xs font-semibold text-text-main">
                {displayEmail}
              </span>
              <span className="max-w-[140px] truncate text-[11px] text-text-muted">
                {displayTenant}
              </span>
            </div>
          </button>

          {isMenuOpen && (
            <div
              role="menu"
              aria-label="User options"
              className="animate-in fade-in zoom-in-95 absolute right-0 z-30 mt-2 w-56 rounded-xl border border-border bg-surface-elevated p-1.5 shadow-lg duration-150"
            >
              <div className="border-border/50 border-b p-2.5 text-xs">
                <div className="mb-1 flex items-center justify-between">
                  <p className="max-w-[130px] truncate font-semibold text-text-main">
                    {displayEmail}
                  </p>
                  {role === "admin" ? (
                    <Badge
                      variant="primary"
                      showDefaultIcon={false}
                      className="px-1.5 py-0 text-[10px]"
                    >
                      <ShieldCheck className="mr-0.5 h-3 w-3" aria-hidden="true" />
                      Admin
                    </Badge>
                  ) : (
                    <Badge
                      variant="default"
                      showDefaultIcon={false}
                      className="px-1.5 py-0 text-[10px]"
                    >
                      <Eye className="mr-0.5 h-3 w-3" aria-hidden="true" />
                      Viewer
                    </Badge>
                  )}
                </div>
                <p className="truncate text-text-muted">{displayTenant}</p>
              </div>

              <button
                type="button"
                role="menuitem"
                onClick={handleLogout}
                className="hover:bg-danger-soft/60 mt-1 flex min-h-[44px] w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-danger transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger"
              >
                <LogOut className="h-4 w-4" aria-hidden="true" />
                <span>Sign out</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
