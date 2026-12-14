import * as React from "react";
import Link from "next/link";
import { ShieldCheck } from "lucide-react";
import { ThemeToggle } from "@/components/layout/theme-toggle";

export function LandingFooter() {
  return (
    <footer
      aria-label="Site Footer"
      className="w-full border-t border-[#0A5C9B] bg-[#053459] py-12 text-[#B3D1E8]"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col items-start justify-between gap-8 border-b border-[#0A5C9B]/50 pb-8 md:flex-row md:items-center">
          {/* Brand */}
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded bg-[#F5E500] font-extrabold text-[#07518A] shadow-sm">
              <ShieldCheck className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <span className="block font-display text-lg uppercase leading-none tracking-tight text-[#FFF0D5]">
                Inclusion
              </span>
              <span className="font-sans text-[10px] font-medium uppercase tracking-widest text-[#B3D1E8]">
                Analytics Platform
              </span>
            </div>
          </div>

          {/* Links */}
          <nav aria-label="Footer Navigation" className="flex flex-wrap gap-6 text-sm font-medium">
            <a
              href="#features"
              className="py-1 text-[#FFF0D5] transition-colors hover:text-[#F5E500]"
            >
              Features
            </a>
            <a
              href="#how-it-works"
              className="py-1 text-[#FFF0D5] transition-colors hover:text-[#F5E500]"
            >
              How it works
            </a>
            <Link
              href="/privacy"
              className="py-1 text-[#FFF0D5] transition-colors hover:text-[#F5E500]"
            >
              Privacy Policy
            </Link>
            <Link
              href="/terms"
              className="py-1 text-[#FFF0D5] transition-colors hover:text-[#F5E500]"
            >
              Terms
            </Link>
            <Link
              href="/login"
              className="py-1 text-[#FFF0D5] transition-colors hover:text-[#F5E500]"
            >
              Sign In
            </Link>
            <Link
              href="/register"
              className="py-1 text-[#FFF0D5] transition-colors hover:text-[#F5E500]"
            >
              Register
            </Link>
          </nav>

          {/* Theme Toggle */}
          <div className="flex items-center gap-3">
            <span className="text-xs text-[#B3D1E8]">Theme</span>
            <ThemeToggle />
          </div>
        </div>

        <div className="flex flex-col items-center justify-between gap-4 pt-8 text-xs text-[#B3D1E8] sm:flex-row">
          <p>© {new Date().getFullYear()} Inclusion Analytics Platform. All rights reserved.</p>
          <div className="flex items-center gap-4">
            <span className="font-mono">WCAG 2.1 Level AA</span>
            <span>·</span>
            <span className="font-mono">k=5 Suppression Floor</span>
          </div>
        </div>
      </div>
    </footer>
  );
}
