"use client";

import * as React from "react";
import Link from "next/link";
import { ArrowRight, Menu, ShieldCheck, X } from "lucide-react";
import { Button } from "@/components/ui/button";

export function LandingNav() {
  const [isMobileOpen, setIsMobileOpen] = React.useState(false);
  const drawerRef = React.useRef<HTMLDivElement>(null);
  const toggleButtonRef = React.useRef<HTMLButtonElement>(null);

  // Close mobile drawer on Escape key and trap focus
  React.useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape" && isMobileOpen) {
        setIsMobileOpen(false);
        toggleButtonRef.current?.focus();
      }
    }

    if (isMobileOpen) {
      document.body.style.overflow = "hidden";
      window.addEventListener("keydown", handleKeyDown);
    } else {
      document.body.style.overflow = "";
    }

    return () => {
      document.body.style.overflow = "";
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [isMobileOpen]);

  // Focus trap for mobile drawer
  React.useEffect(() => {
    if (!isMobileOpen || !drawerRef.current) return;

    const focusableElements = drawerRef.current.querySelectorAll<HTMLElement>(
      'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])'
    );
    if (focusableElements.length > 0) {
      focusableElements[0].focus();
    }
  }, [isMobileOpen]);

  return (
    <header className="sticky top-0 z-40 w-full border-b border-[#0A5C9B]/40 bg-[#07518A]/95 text-[#FFF0D5] backdrop-blur-md transition-colors">
      <div className="mx-auto flex h-20 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        {/* Wordmark / Brand Logo */}
        <Link
          href="/"
          className="flex items-center gap-3 rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500] focus-visible:ring-offset-2 focus-visible:ring-offset-[#07518A]"
          aria-label="Inclusion Analytics Platform Home"
        >
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded bg-[#F5E500] font-extrabold text-[#07518A] shadow-sm">
            <ShieldCheck className="h-6 w-6" aria-hidden="true" />
          </div>
          <div className="flex flex-col">
            <span className="font-display text-xl uppercase leading-none tracking-tight text-[#FFF0D5]">
              Inclusion
            </span>
            <span className="mt-0.5 font-sans text-[11px] font-medium uppercase tracking-widest text-[#B3D1E8]">
              Analytics Platform
            </span>
          </div>
        </Link>

        {/* Desktop Navigation Links */}
        <nav
          aria-label="Primary Navigation"
          className="hidden items-center gap-8 text-sm font-medium md:flex"
        >
          <a
            href="#features"
            className="rounded py-2 text-[#FFF0D5] transition-colors hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]"
          >
            Features
          </a>
          <a
            href="#how-it-works"
            className="rounded py-2 text-[#FFF0D5] transition-colors hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]"
          >
            How it works
          </a>
          <a
            href="#privacy"
            className="rounded py-2 text-[#FFF0D5] transition-colors hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]"
          >
            Privacy
          </a>
          <Link
            href="/login"
            className="rounded py-2 text-[#FFF0D5] transition-colors hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]"
          >
            Sign in
          </Link>
        </nav>

        {/* Desktop Action Button: Yellow Pill with Trailing Arrow */}
        <div className="hidden items-center gap-4 md:flex">
          <Link href="/register" tabIndex={-1}>
            <Button
              variant="pill"
              size="pill"
              rightIcon={<ArrowRight className="h-4 w-4" aria-hidden="true" />}
            >
              Get started
            </Button>
          </Link>
        </div>

        {/* Mobile Hamburger Toggle Button (min 44x44px touch target) */}
        <div className="flex items-center md:hidden">
          <button
            ref={toggleButtonRef}
            type="button"
            onClick={() => setIsMobileOpen(!isMobileOpen)}
            className="flex min-h-[44px] min-w-[44px] items-center justify-center rounded-md text-[#FFF0D5] hover:bg-[#0A5C9B] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]"
            aria-label={isMobileOpen ? "Close navigation menu" : "Open navigation menu"}
            aria-expanded={isMobileOpen}
            aria-controls="mobile-nav-drawer"
          >
            {isMobileOpen ? (
              <X className="h-6 w-6" aria-hidden="true" />
            ) : (
              <Menu className="h-6 w-6" aria-hidden="true" />
            )}
          </button>
        </div>
      </div>

      {/* Full-Screen Mobile Drawer */}
      {isMobileOpen && (
        <div
          id="mobile-nav-drawer"
          ref={drawerRef}
          role="dialog"
          aria-modal="true"
          aria-label="Mobile Navigation"
          className="fixed inset-0 top-20 z-50 flex animate-poster-fade flex-col justify-between overflow-y-auto bg-[#07518A] p-6"
        >
          <nav
            className="flex flex-col gap-6 pt-4 text-lg font-medium"
            aria-label="Mobile Navigation Links"
          >
            <a
              href="#features"
              onClick={() => setIsMobileOpen(false)}
              className="flex min-h-[44px] items-center rounded border-b border-[#0A5C9B] py-3 text-[#FFF0D5] transition-colors hover:text-[#F5E500] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]"
            >
              Features
            </a>
            <a
              href="#how-it-works"
              onClick={() => setIsMobileOpen(false)}
              className="flex min-h-[44px] items-center rounded border-b border-[#0A5C9B] py-3 text-[#FFF0D5] transition-colors hover:text-[#F5E500] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]"
            >
              How it works
            </a>
            <a
              href="#privacy"
              onClick={() => setIsMobileOpen(false)}
              className="flex min-h-[44px] items-center rounded border-b border-[#0A5C9B] py-3 text-[#FFF0D5] transition-colors hover:text-[#F5E500] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]"
            >
              Privacy & Safeguards
            </a>
            <Link
              href="/login"
              onClick={() => setIsMobileOpen(false)}
              className="flex min-h-[44px] items-center rounded border-b border-[#0A5C9B] py-3 text-[#FFF0D5] transition-colors hover:text-[#F5E500] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]"
            >
              Sign in to Institution
            </Link>
          </nav>

          <div className="flex flex-col gap-4 border-t border-[#0A5C9B] pt-6">
            <Link href="/register" onClick={() => setIsMobileOpen(false)} tabIndex={-1}>
              <Button
                variant="pill"
                size="pill"
                className="w-full justify-center"
                rightIcon={<ArrowRight className="h-4 w-4" aria-hidden="true" />}
              >
                Get started free
              </Button>
            </Link>
            <p className="text-center text-xs text-[#B3D1E8]">
              Multi-tenant isolated · k &lt; 5 Suppression Floor
            </p>
          </div>
        </div>
      )}
    </header>
  );
}
