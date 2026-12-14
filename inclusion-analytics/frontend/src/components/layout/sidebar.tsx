"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ChevronLeft, ChevronRight, ShieldCheck, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { Tooltip, TermTooltip } from "@/components/ui/tooltip";
import { IconButton } from "@/components/ui/icon-button";
import { useAuth } from "@/components/auth/auth-provider";
import { getNavItemsForRole, NAVIGATION_ITEMS, NavItemConfig } from "@/lib/navigation";
import { PLAIN_LANGUAGE_COPY } from "@/lib/copy";
import { useAlertsSummary } from "@/hooks/use-alerts";

export type NavItem = NavItemConfig;
export const MAIN_NAV_ITEMS = NAVIGATION_ITEMS;

export interface SidebarProps {
  isCollapsed: boolean;
  onToggleCollapse: () => void;
  isOpenMobile: boolean;
  onCloseMobile: () => void;
}

export function Sidebar({
  isCollapsed,
  onToggleCollapse,
  isOpenMobile,
  onCloseMobile,
}: SidebarProps) {
  const pathname = usePathname();
  const { user } = useAuth();
  const { summary } = useAlertsSummary();

  // Role-filtered navigation items (defaults to viewer during loading / fallback)
  const navItems = React.useMemo(() => {
    return getNavItemsForRole(user?.role || "viewer");
  }, [user?.role]);

  const renderNavContent = (isMobile: boolean) => (
    <div className="flex h-full select-none flex-col border-r border-[#054270] bg-[#07518A] text-[#FFF0D5] shadow-md transition-colors dark:border-[#234970] dark:bg-[#1A3654] dark:text-[#EAF1F7]">
      {/* ── Brand Header ── */}
      <div className="flex h-14 items-center justify-between border-b border-[#054270] px-4 dark:border-[#234970]">
        {!isCollapsed || isMobile ? (
          <Link
            href="/dashboard"
            className="flex items-center gap-2.5 rounded px-1 font-bold tracking-tight text-[#FFF0D5] hover:opacity-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500] dark:text-[#EAF1F7]"
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#F5E500] font-extrabold text-[#07518A] shadow-sm">
              <ShieldCheck className="h-5 w-5" aria-hidden="true" />
            </div>
            <div className="flex flex-col">
              <span className="text-base font-extrabold leading-tight tracking-tight">
                Inclusion
              </span>
              <span className="text-[11px] font-normal leading-none text-[#B3D1E8] dark:text-[#9DB3C7]">
                Analytics
              </span>
            </div>
          </Link>
        ) : (
          <Link
            href="/dashboard"
            aria-label="Inclusion Analytics home"
            className="mx-auto flex h-9 w-9 items-center justify-center rounded-lg bg-[#F5E500] font-extrabold text-[#07518A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]"
          >
            <ShieldCheck className="h-6 w-6" aria-hidden="true" />
          </Link>
        )}

        {/* Mobile close button */}
        {isMobile && (
          <div className="lg:hidden">
            <IconButton
              variant="sidebar"
              size="sm"
              aria-label="Close navigation menu"
              onClick={onCloseMobile}
            >
              <X className="h-5 w-5 text-[#FFF0D5] dark:text-[#EAF1F7]" aria-hidden="true" />
            </IconButton>
          </div>
        )}
      </div>

      {/* ── Navigation Links (Unique aria-label for landmarks) ── */}
      <nav
        aria-label={isMobile ? "Mobile Drawer Navigation" : "Main Navigation"}
        className="flex-1 space-y-1 overflow-y-auto px-2 py-4"
      >
        {navItems.map((item) => {
          const isActive =
            pathname === item.href ||
            (item.href !== "/dashboard" && pathname.startsWith(item.href));
          const Icon = item.icon;

          // Alerts badge count integration
          const isAlertsItem = item.href === "/alerts";
          const openAlertsCount = isAlertsItem ? summary?.total_open : undefined;
          const badgeText =
            openAlertsCount !== undefined && openAlertsCount > 0
              ? openAlertsCount > 99
                ? "99+"
                : openAlertsCount.toString()
              : item.badge;
          const accessibleLabel =
            openAlertsCount !== undefined && openAlertsCount > 0
              ? `${item.label}, ${openAlertsCount} open`
              : item.label;

          const linkElement = (
            <Link
              href={item.href}
              aria-current={isActive ? "page" : undefined}
              aria-label={accessibleLabel}
              onClick={onCloseMobile}
              className={cn(
                "group relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F5E500]",
                isActive
                  ? "bg-[#0A5C9B] font-semibold text-[#FFF0D5] dark:bg-[#234970] dark:text-[#EAF1F7]"
                  : "text-[#B3D1E8] hover:bg-[#054270] hover:text-[#FFF0D5] dark:text-[#9DB3C7] dark:hover:bg-[#1E3E5B] dark:hover:text-[#FFFFFF]"
              )}
            >
              {/* Active Indicator: 4px electric yellow bar on deep blue / dark raised */}
              {isActive && (
                <span
                  className="absolute bottom-1.5 left-0 top-1.5 w-1 rounded-r bg-[#F5E500]"
                  aria-hidden="true"
                />
              )}
              <div className="relative shrink-0">
                <Icon
                  className={cn(
                    "h-5 w-5 transition-colors",
                    isActive
                      ? "text-[#F5E500]"
                      : "text-[#B3D1E8] group-hover:text-[#FFF0D5] dark:text-[#9DB3C7] dark:group-hover:text-[#FFFFFF]"
                  )}
                  aria-hidden="true"
                />
                {isCollapsed && !isMobile && badgeText && (
                  <span
                    aria-hidden="true"
                    className="absolute -right-2 -top-1.5 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-[#F5E500] px-1 text-[9px] font-bold text-[#07518A]"
                  >
                    {badgeText}
                  </span>
                )}
              </div>
              {(!isCollapsed || isMobile) && <span className="flex-1 truncate">{item.label}</span>}
              {(!isCollapsed || isMobile) && badgeText && (
                <span
                  className="ml-auto rounded-full bg-[#F5E500] px-2 py-0.5 text-[10px] font-bold text-[#07518A]"
                  aria-hidden="true"
                >
                  {badgeText}
                </span>
              )}
              <span className="sr-only">
                {openAlertsCount && openAlertsCount > 0 ? ` (${openAlertsCount} open alerts)` : ""}
              </span>
            </Link>
          );

          if (isCollapsed && !isMobile) {
            return (
              <Tooltip key={item.href} content={accessibleLabel} side="right">
                {linkElement}
              </Tooltip>
            );
          }

          return <div key={item.href}>{linkElement}</div>;
        })}
      </nav>

      {/* ── Footer / Collapse Trigger (Desktop Only) ── */}
      {!isMobile && (
        <div className="hidden items-center justify-between border-t border-[#054270] p-3 dark:border-[#234970] lg:flex">
          {!isCollapsed && (
            <div className="select-none pl-2 text-xs leading-tight text-[#B3D1E8] dark:text-[#9DB3C7]">
              <TermTooltip
                term="Small groups hidden"
                definition={PLAIN_LANGUAGE_COPY.privacyThreshold.tooltip}
                className="text-[#B3D1E8] hover:text-[#FFF0D5] dark:text-[#9DB3C7]"
              />
              <span className="mt-0.5 block font-mono text-[11px] font-semibold text-[#FFF0D5] dark:text-[#EAF1F7]">
                &lt; 5 people
              </span>
            </div>
          )}
          <IconButton
            variant="sidebar"
            size="sm"
            aria-label={isCollapsed ? "Expand sidebar navigation" : "Collapse sidebar navigation"}
            onClick={onToggleCollapse}
            className={cn(
              "text-[#B3D1E8] hover:text-[#FFF0D5] dark:text-[#9DB3C7] dark:hover:text-[#FFFFFF]",
              isCollapsed && "mx-auto"
            )}
          >
            {isCollapsed ? (
              <ChevronRight className="h-5 w-5" aria-hidden="true" />
            ) : (
              <ChevronLeft className="h-5 w-5" aria-hidden="true" />
            )}
          </IconButton>
        </div>
      )}
    </div>
  );

  return (
    <>
      {/* Desktop Persistent Sidebar */}
      <aside
        aria-label="Desktop Sidebar"
        className={cn(
          "sticky top-0 z-30 hidden h-screen shrink-0 transition-all duration-200 ease-out lg:block",
          isCollapsed ? "w-[72px]" : "w-[240px]"
        )}
      >
        {renderNavContent(false)}
      </aside>

      {/* Mobile Drawer Navigation (<1024px) */}
      {isOpenMobile && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Navigation drawer"
          className="fixed inset-0 z-50 flex lg:hidden"
        >
          {/* Backdrop */}
          <div
            className="backdrop-blur-xs fixed inset-0 bg-black/60 transition-opacity"
            onClick={onCloseMobile}
            aria-hidden="true"
          />

          {/* Drawer Content */}
          <div className="animate-in slide-in-from-left relative z-10 flex h-full w-[280px] max-w-[85vw] flex-col shadow-2xl duration-200">
            {renderNavContent(true)}
          </div>
        </div>
      )}
    </>
  );
}
