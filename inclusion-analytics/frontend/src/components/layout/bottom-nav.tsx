"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import { useAuth } from "@/components/auth/auth-provider";
import { getNavItemsForRole } from "@/lib/navigation";
import { useAlertsSummary } from "@/hooks/use-alerts";

export function BottomNav() {
  const pathname = usePathname();
  const { user } = useAuth();
  const { summary } = useAlertsSummary();

  // Role-filtered navigation items (maximum 5 on mobile bar)
  const items = React.useMemo(() => {
    return getNavItemsForRole(user?.role || "viewer").slice(0, 5);
  }, [user?.role]);

  return (
    <nav
      aria-label="Mobile Bottom Navigation"
      className="fixed bottom-0 left-0 right-0 z-30 flex h-16 w-full items-center justify-around border-t border-border bg-surface px-1 shadow-[0_-2px_6px_rgba(0,0,0,0.05)] sm:hidden"
    >
      {items.map((item) => {
        const isActive =
          pathname === item.href || (item.href !== "/dashboard" && pathname.startsWith(item.href));
        const Icon = item.icon;

        const isAlertsItem = item.href === "/alerts";
        const openAlertsCount = isAlertsItem ? summary?.total_open : undefined;
        const accessibleLabel =
          openAlertsCount !== undefined && openAlertsCount > 0
            ? `${item.label}, ${openAlertsCount} open`
            : item.label;

        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={isActive ? "page" : undefined}
            aria-label={accessibleLabel}
            className={cn(
              "relative flex h-full flex-1 flex-col items-center justify-center rounded py-1 text-[11px] font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-1",
              isActive ? "font-bold text-primary" : "text-text-muted hover:text-text-main"
            )}
          >
            <div className="relative">
              <Icon
                className={cn(
                  "mb-0.5 h-5 w-5 shrink-0",
                  isActive ? "text-primary" : "text-text-muted"
                )}
                aria-hidden="true"
              />
              {openAlertsCount !== undefined && openAlertsCount > 0 && (
                <span
                  aria-hidden="true"
                  className="shadow-xs absolute -right-2.5 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-accent px-1 text-[9px] font-bold text-accent-foreground"
                >
                  {openAlertsCount > 99 ? "99+" : openAlertsCount}
                </span>
              )}
            </div>
            <span className="max-w-[64px] truncate">{item.label}</span>
          </Link>
        );
      })}
    </nav>
  );
}
