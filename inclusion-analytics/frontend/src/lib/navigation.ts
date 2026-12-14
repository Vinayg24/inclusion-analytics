import React from "react";
import {
  Activity,
  BarChart3,
  Bot,
  Database,
  FileSpreadsheet,
  FileText,
  LayoutDashboard,
  Palette,
  Settings,
  ShieldAlert,
  Sparkles,
  TrendingUp,
  Upload,
  Users,
} from "lucide-react";
import { RoleName } from "@/types/models";

export interface NavItemConfig {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string; "aria-hidden"?: boolean | "true" | "false" }>;
  requiredRole?: RoleName;
  badge?: string;
  description?: string;
}

/**
 * ONE shared navigation configuration utilized across:
 * - Desktop Left Sidebar
 * - Mobile Navigation Drawer
 * - Mobile Bottom Navigation Bar (<640px)
 */
export const NAVIGATION_ITEMS: NavItemConfig[] = [
  {
    label: "Dashboard",
    href: "/dashboard",
    icon: LayoutDashboard,
    description: "Overview and diversity snapshot",
  },
  {
    label: "Upload Data",
    href: "/upload",
    icon: Upload,
    requiredRole: "admin", // Admin only
    description: "Ingest CSV/Excel HR datasets",
  },
  {
    label: "Alerts",
    href: "/alerts",
    icon: ShieldAlert,
    description: "Disparity & suppression monitoring",
  },
  {
    label: "Benchmarks",
    href: "/benchmarks",
    icon: BarChart3,
    description: "UK Gender Pay Gap reference comparison",
  },
  {
    label: "Scenarios",
    href: "/scenarios",
    icon: TrendingUp,
    description: "Workforce representation scenario simulator",
  },
  {
    label: "Assistant",
    href: "/assistant",
    icon: Bot,
    description: "Evidence-constrained metrics assistant",
  },
  {
    label: "Risk insights",
    href: "/insights/attrition-risk",
    icon: Sparkles,
    description: "Decision-support retention & equity insights",
  },
  {
    label: "Inclusion Reports",
    href: "/reports",
    icon: FileSpreadsheet,
    requiredRole: "admin", // Admin only
    description: "Generate & download PDF/DOCX executive briefings",
  },
  {
    label: "Audit Log",
    href: "/audit-log",
    icon: FileText,
    requiredRole: "admin", // Admin only
    description: "Compliance and access history",
  },
  {
    label: "Settings",
    href: "/settings",
    icon: Settings,
    description: "Profile and institutional settings",
  },
];

/**
 * Returns navigation items filtered by user role.
 */
export function getNavItemsForRole(role?: RoleName | null): NavItemConfig[] {
  if (!role) return [];
  return NAVIGATION_ITEMS.filter((item) => {
    if (!item.requiredRole) return true;
    return item.requiredRole === role;
  });
}
