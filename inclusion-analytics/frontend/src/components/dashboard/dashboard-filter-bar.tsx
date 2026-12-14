"use client";

import * as React from "react";
import { useRouter, useSearchParams, usePathname } from "next/navigation";
import { Filter, SlidersHorizontal, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export interface DashboardFilterBarProps {
  totalEmployees?: number;
  facultiesCount?: number;
}

const DEPARTMENTS = [
  { value: "all", label: "All Departments" },
  { value: "Engineering", label: "Engineering" },
  { value: "Business", label: "Business" },
  { value: "Natural Sciences", label: "Natural Sciences" },
  { value: "Humanities", label: "Humanities" },
  { value: "Health Sciences", label: "Health Sciences" },
];

const DIMENSIONS = [
  { value: "gender", label: "Gender" },
  { value: "ethnicity", label: "Ethnicity" },
  { value: "intersectional", label: "Intersectional" },
];

const DATE_RANGES = [
  { value: "fy2024", label: "FY 2024 (Latest)" },
  { value: "fy2023", label: "FY 2023" },
  { value: "all", label: "All Snapshots (2 Years)" },
];

export function DashboardFilterBar({
  totalEmployees = 1500,
  facultiesCount = 6,
}: DashboardFilterBarProps) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const currentDepartment = searchParams.get("dept") || "all";
  const currentDimension = searchParams.get("dim") || "gender";
  const currentDateRange = searchParams.get("date") || "fy2024";

  const [mobileDrawerOpen, setMobileDrawerOpen] = React.useState(false);

  // Update URL search parameters
  const updateFilter = React.useCallback(
    (key: string, value: string) => {
      const params = new URLSearchParams(searchParams.toString());
      if (value === "all" && key === "dept") {
        params.delete("dept");
      } else if (value === "gender" && key === "dim") {
        params.delete("dim");
      } else if (value === "fy2024" && key === "date") {
        params.delete("date");
      } else {
        params.set(key, value);
      }

      const queryString = params.toString();
      router.replace(queryString ? `${pathname}?${queryString}` : pathname, {
        scroll: false,
      });
    },
    [router, pathname, searchParams]
  );

  const resetAllFilters = () => {
    router.replace(pathname, { scroll: false });
  };

  const activeChips: { key: string; label: string; onRemove: () => void }[] = [];
  if (currentDepartment !== "all") {
    activeChips.push({
      key: "dept",
      label: `Dept: ${currentDepartment}`,
      onRemove: () => updateFilter("dept", "all"),
    });
  }
  if (currentDimension !== "gender") {
    activeChips.push({
      key: "dim",
      label: `Dimension: ${currentDimension}`,
      onRemove: () => updateFilter("dim", "gender"),
    });
  }
  if (currentDateRange !== "fy2024") {
    activeChips.push({
      key: "date",
      label: `Date: ${currentDateRange}`,
      onRemove: () => updateFilter("date", "fy2024"),
    });
  }

  return (
    <div className="bg-canvas/90 border-border/80 shadow-xs sticky top-0 z-30 -mx-2 border-y px-2 py-2.5 backdrop-blur-md transition-colors">
      <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
        {/* Left: Desktop Filters */}
        <div className="hidden flex-wrap items-center gap-2.5 md:flex">
          <div className="mr-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-text-muted">
            <Filter className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
            <span>Filters:</span>
          </div>

          {/* Department Select */}
          <select
            value={currentDepartment}
            onChange={(e) => updateFilter("dept", e.target.value)}
            className="h-8 rounded-lg border border-border bg-surface px-2.5 py-1 text-xs text-text-main focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
            aria-label="Filter by department"
          >
            {DEPARTMENTS.map((d) => (
              <option key={d.value} value={d.value}>
                {d.label}
              </option>
            ))}
          </select>

          {/* Demographic Dimension Select */}
          <select
            value={currentDimension}
            onChange={(e) => updateFilter("dim", e.target.value)}
            className="h-8 rounded-lg border border-border bg-surface px-2.5 py-1 text-xs text-text-main focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
            aria-label="Filter by demographic dimension"
          >
            {DIMENSIONS.map((d) => (
              <option key={d.value} value={d.value}>
                {d.label}
              </option>
            ))}
          </select>

          {/* Date Range Select */}
          <select
            value={currentDateRange}
            onChange={(e) => updateFilter("date", e.target.value)}
            className="h-8 rounded-lg border border-border bg-surface px-2.5 py-1 text-xs text-text-main focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
            aria-label="Filter by reporting date range"
          >
            {DATE_RANGES.map((d) => (
              <option key={d.value} value={d.value}>
                {d.label}
              </option>
            ))}
          </select>
        </div>

        {/* Mobile Filter Toggle */}
        <div className="flex items-center gap-2 md:hidden">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setMobileDrawerOpen(true)}
            leftIcon={<SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" />}
          >
            Filters {activeChips.length > 0 && `(${activeChips.length})`}
          </Button>
        </div>

        {/* Right: Results Count & Reset */}
        <div className="flex items-center gap-3">
          <span className="text-text-muted">
            Showing <strong className="text-text-main">{totalEmployees.toLocaleString()}</strong>{" "}
            employees across <strong className="text-text-main">{facultiesCount}</strong> faculties
          </span>

          {activeChips.length > 0 && (
            <button
              type="button"
              onClick={resetAllFilters}
              className="rounded px-1 font-semibold text-primary hover:underline focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
            >
              Reset all
            </button>
          )}
        </div>
      </div>

      {/* Active Filter Chips */}
      {activeChips.length > 0 && (
        <div className="border-border/50 mt-2 flex flex-wrap items-center gap-1.5 border-t pt-2 text-xs">
          <span className="mr-1 text-[11px] text-text-muted">Active filters:</span>
          {activeChips.map((chip) => (
            <span
              key={chip.key}
              className="inline-flex items-center gap-1 rounded-full bg-primary-soft px-2.5 py-0.5 text-[11px] font-medium text-primary"
            >
              <span>{chip.label}</span>
              <button
                type="button"
                onClick={chip.onRemove}
                className="rounded-full p-0.5 hover:text-primary-hover focus:outline-none focus:ring-1 focus:ring-primary"
                aria-label={`Remove filter ${chip.label}`}
              >
                <X className="h-3 w-3" aria-hidden="true" />
              </button>
            </span>
          ))}
        </div>
      )}

      {/* Mobile Drawer / Bottom Sheet */}
      {mobileDrawerOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Filter Options"
          className="animate-in fade-in fixed inset-0 z-50 flex items-end justify-center bg-black/60 p-0 sm:items-center sm:p-4"
        >
          <div className="max-h-[90vh] w-full space-y-4 overflow-y-auto rounded-t-2xl border border-border bg-surface p-5 shadow-xl sm:max-w-md sm:rounded-2xl">
            <div className="flex items-center justify-between border-b border-border pb-2">
              <h3 className="text-base font-semibold text-text-main">Filter Analytics</h3>
              <button
                type="button"
                onClick={() => setMobileDrawerOpen(false)}
                className="rounded-md p-1 text-text-muted hover:text-text-main focus:outline-none focus:ring-1 focus:ring-primary"
                aria-label="Close filters"
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label
                  htmlFor="mobile-filter-dept"
                  className="mb-1 block font-semibold text-text-main"
                >
                  Department
                </label>
                <select
                  id="mobile-filter-dept"
                  value={currentDepartment}
                  onChange={(e) => updateFilter("dept", e.target.value)}
                  className="h-9 w-full rounded-lg border border-border bg-surface px-3 text-xs text-text-main"
                >
                  {DEPARTMENTS.map((d) => (
                    <option key={d.value} value={d.value}>
                      {d.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label
                  htmlFor="mobile-filter-dim"
                  className="mb-1 block font-semibold text-text-main"
                >
                  Demographic Dimension
                </label>
                <select
                  id="mobile-filter-dim"
                  value={currentDimension}
                  onChange={(e) => updateFilter("dim", e.target.value)}
                  className="h-9 w-full rounded-lg border border-border bg-surface px-3 text-xs text-text-main"
                >
                  {DIMENSIONS.map((d) => (
                    <option key={d.value} value={d.value}>
                      {d.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label
                  htmlFor="mobile-filter-date"
                  className="mb-1 block font-semibold text-text-main"
                >
                  Date Range
                </label>
                <select
                  id="mobile-filter-date"
                  value={currentDateRange}
                  onChange={(e) => updateFilter("date", e.target.value)}
                  className="h-9 w-full rounded-lg border border-border bg-surface px-3 text-xs text-text-main"
                >
                  {DATE_RANGES.map((d) => (
                    <option key={d.value} value={d.value}>
                      {d.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex items-center justify-between border-t border-border pt-3">
              <Button variant="ghost" size="sm" onClick={resetAllFilters}>
                Reset
              </Button>
              <Button variant="primary" size="sm" onClick={() => setMobileDrawerOpen(false)}>
                Apply Filters
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
