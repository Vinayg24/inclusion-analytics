"use client";

import * as React from "react";
import { Filter, RotateCcw, SlidersHorizontal, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export const AVAILABLE_DEPARTMENTS = [
  "Engineering",
  "Sales",
  "Marketing",
  "Human Resources",
  "Finance",
  "Legal & Compliance",
];

export const AVAILABLE_JOB_LEVELS = [
  "All Levels",
  "Entry",
  "Associate",
  "Senior",
  "Lead",
  "Director",
  "Executive",
];

export const AVAILABLE_DATE_RANGES = [
  "All Snapshots",
  "Last 12 Months",
  "Last 6 Months",
  "Last Quarter",
];

export interface DrilldownFilterBarProps {
  selectedDepartments: string[];
  onDepartmentChange: (depts: string[]) => void;
  selectedDimension: "gender" | "ethnicity" | "intersectional";
  onDimensionChange: (dim: "gender" | "ethnicity" | "intersectional") => void;
  selectedJobLevel: string;
  onJobLevelChange: (level: string) => void;
  selectedDateRange: string;
  onDateRangeChange: (range: string) => void;
  onClearFilters: () => void;
  resultCount: number;
  totalCount: number;
}

export function DrilldownFilterBar({
  selectedDepartments,
  onDepartmentChange,
  selectedDimension,
  onDimensionChange,
  selectedJobLevel,
  onJobLevelChange,
  selectedDateRange,
  onDateRangeChange,
  onClearFilters,
  resultCount,
  totalCount,
}: DrilldownFilterBarProps) {
  const [isMobileSheetOpen, setIsMobileSheetOpen] = React.useState(false);

  // Temporary local state for mobile sheet
  const [tempDepts, setTempDepts] = React.useState<string[]>(selectedDepartments);
  const [tempDim, setTempDim] = React.useState<"gender" | "ethnicity" | "intersectional">(
    selectedDimension
  );
  const [tempLevel, setTempLevel] = React.useState<string>(selectedJobLevel);
  const [tempRange, setTempRange] = React.useState<string>(selectedDateRange);

  React.useEffect(() => {
    setTempDepts(selectedDepartments);
    setTempDim(selectedDimension);
    setTempLevel(selectedJobLevel);
    setTempRange(selectedDateRange);
  }, [selectedDepartments, selectedDimension, selectedJobLevel, selectedDateRange]);

  const activeFiltersCount =
    selectedDepartments.length +
    (selectedDimension !== "gender" ? 1 : 0) +
    (selectedJobLevel !== "All Levels" ? 1 : 0) +
    (selectedDateRange !== "All Snapshots" ? 1 : 0);

  const toggleDept = (dept: string) => {
    if (selectedDepartments.includes(dept)) {
      onDepartmentChange(selectedDepartments.filter((d) => d !== dept));
    } else {
      onDepartmentChange([...selectedDepartments, dept]);
    }
  };

  const handleApplyMobile = () => {
    onDepartmentChange(tempDepts);
    onDimensionChange(tempDim);
    onJobLevelChange(tempLevel);
    onDateRangeChange(tempRange);
    setIsMobileSheetOpen(false);
  };

  return (
    <section
      aria-label="Filter Metrics"
      className="shadow-xs space-y-3 rounded-xl border border-border bg-surface p-4"
    >
      {/* Desktop / Tablet Filters Row */}
      <div className="hidden flex-wrap items-center justify-between gap-3 md:flex">
        <div className="flex flex-wrap items-center gap-3">
          {/* Dimension Selector */}
          <div className="flex items-center gap-1.5 rounded-lg border border-border bg-canvas p-1">
            <span className="px-2 text-xs font-semibold text-text-muted">Dimension:</span>
            {(["gender", "ethnicity", "intersectional"] as const).map((dim) => (
              <button
                key={dim}
                type="button"
                onClick={() => onDimensionChange(dim)}
                className={`min-h-[36px] rounded-md px-3 py-1.5 text-xs font-semibold capitalize transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
                  selectedDimension === dim
                    ? "text-on-primary shadow-xs bg-primary"
                    : "text-text-muted hover:text-text-main"
                }`}
              >
                {dim}
              </button>
            ))}
          </div>

          {/* Department Multi-Select Dropdown or Buttons */}
          <div className="flex items-center gap-1.5">
            <label htmlFor="dept-filter-select" className="sr-only">
              Filter by Department
            </label>
            <select
              id="dept-filter-select"
              value=""
              onChange={(e) => {
                const val = e.target.value;
                if (val && !selectedDepartments.includes(val)) {
                  onDepartmentChange([...selectedDepartments, val]);
                }
              }}
              className="min-h-[44px] rounded-lg border border-border-input bg-canvas px-3 py-2 text-xs font-medium text-text-main focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            >
              <option value="">+ Add Department Filter</option>
              {AVAILABLE_DEPARTMENTS.map((d) => (
                <option key={d} value={d} disabled={selectedDepartments.includes(d)}>
                  {d} {selectedDepartments.includes(d) ? "(selected)" : ""}
                </option>
              ))}
            </select>
          </div>

          {/* Job Level Select */}
          <div>
            <label htmlFor="level-filter-select" className="sr-only">
              Filter by Job Level
            </label>
            <select
              id="level-filter-select"
              value={selectedJobLevel}
              onChange={(e) => onJobLevelChange(e.target.value)}
              className="min-h-[44px] rounded-lg border border-border-input bg-canvas px-3 py-2 text-xs font-medium text-text-main focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            >
              {AVAILABLE_JOB_LEVELS.map((lvl) => (
                <option key={lvl} value={lvl}>
                  {lvl}
                </option>
              ))}
            </select>
          </div>

          {/* Date Range Select */}
          <div>
            <label htmlFor="range-filter-select" className="sr-only">
              Filter by Date Range
            </label>
            <select
              id="range-filter-select"
              value={selectedDateRange}
              onChange={(e) => onDateRangeChange(e.target.value)}
              className="min-h-[44px] rounded-lg border border-border-input bg-canvas px-3 py-2 text-xs font-medium text-text-main focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            >
              {AVAILABLE_DATE_RANGES.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Counter and Clear */}
        <div className="ml-auto flex items-center gap-3">
          <span className="font-mono text-xs font-medium tabular-nums text-text-muted">
            Showing <strong className="text-text-main">{resultCount}</strong> of {totalCount}{" "}
            cohorts
          </span>
          {activeFiltersCount > 0 && (
            <button
              type="button"
              onClick={onClearFilters}
              className="inline-flex min-h-[36px] items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-semibold text-danger transition-colors hover:bg-danger-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger"
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Clear filters</span>
            </button>
          )}
        </div>
      </div>

      {/* Mobile Trigger Button */}
      <div className="flex items-center justify-between gap-3 md:hidden">
        <Button
          variant="outline"
          size="sm"
          onClick={() => setIsMobileSheetOpen(true)}
          leftIcon={<SlidersHorizontal className="h-4 w-4" />}
          className="min-h-[44px]"
        >
          Filters {activeFiltersCount > 0 && `(${activeFiltersCount})`}
        </Button>
        <span className="font-mono text-xs font-medium tabular-nums text-text-muted">
          Showing <strong className="text-text-main">{resultCount}</strong> of {totalCount}
        </span>
      </div>

      {/* Removable Chips */}
      {selectedDepartments.length > 0 && (
        <div className="border-border/40 flex flex-wrap items-center gap-2 border-t pt-1">
          <span className="text-xs font-medium text-text-muted">Departments:</span>
          {selectedDepartments.map((dept) => (
            <span
              key={dept}
              className="border-primary/20 inline-flex items-center gap-1 rounded-full border bg-primary-soft px-2.5 py-1 text-xs font-semibold text-primary"
            >
              <span>{dept}</span>
              <button
                type="button"
                aria-label={`Remove filter for ${dept}`}
                onClick={() => toggleDept(dept)}
                className="rounded-full p-0.5 hover:text-primary-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
              >
                <X className="h-3 w-3" aria-hidden="true" />
              </button>
            </span>
          ))}
          <button
            type="button"
            onClick={() => onDepartmentChange([])}
            className="ml-1 text-xs font-medium text-danger hover:underline"
          >
            Clear all
          </button>
        </div>
      )}

      {/* Mobile Bottom Sheet Modal */}
      {isMobileSheetOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="mobile-filter-title"
          className="backdrop-blur-xs animate-in fade-in fixed inset-0 z-50 flex items-end justify-center bg-black/60 md:hidden"
        >
          <div className="animate-in slide-in-from-bottom max-h-[85vh] w-full space-y-5 overflow-y-auto rounded-t-2xl border-t border-border bg-surface p-6 shadow-xl duration-200">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <h3
                id="mobile-filter-title"
                className="flex items-center gap-2 text-base font-bold text-text-main"
              >
                <Filter className="h-4 w-4 text-primary" aria-hidden="true" />
                <span>Filter Metrics</span>
              </h3>
              <button
                type="button"
                aria-label="Close filter sheet"
                onClick={() => setIsMobileSheetOpen(false)}
                className="min-h-[44px] min-w-[44px] rounded-md p-2 text-text-muted hover:text-text-main"
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </div>

            {/* Dimension Selection */}
            <div className="space-y-2">
              <span className="block text-xs font-bold text-text-main">Demographic Dimension</span>
              <div className="grid grid-cols-3 gap-2">
                {(["gender", "ethnicity", "intersectional"] as const).map((dim) => (
                  <button
                    key={dim}
                    type="button"
                    onClick={() => setTempDim(dim)}
                    className={`min-h-[44px] rounded-lg border px-3 py-2 text-xs font-semibold capitalize ${
                      tempDim === dim
                        ? "text-on-primary border-primary bg-primary"
                        : "border-border bg-canvas text-text-muted"
                    }`}
                  >
                    {dim}
                  </button>
                ))}
              </div>
            </div>

            {/* Department Multi-Select */}
            <div className="space-y-2">
              <span className="block text-xs font-bold text-text-main">Departments</span>
              <div className="grid grid-cols-2 gap-2">
                {AVAILABLE_DEPARTMENTS.map((dept) => {
                  const isChecked = tempDepts.includes(dept);
                  return (
                    <button
                      key={dept}
                      type="button"
                      onClick={() => {
                        setTempDepts(
                          isChecked ? tempDepts.filter((d) => d !== dept) : [...tempDepts, dept]
                        );
                      }}
                      className={`min-h-[44px] rounded-lg border p-2.5 text-left text-xs font-semibold transition-all ${
                        isChecked
                          ? "border-primary bg-primary-soft text-primary"
                          : "border-border bg-canvas text-text-muted"
                      }`}
                    >
                      {dept}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Job Level Selection */}
            <div className="space-y-2">
              <label htmlFor="mobile-level-select" className="text-xs font-bold text-text-main">
                Job Level
              </label>
              <select
                id="mobile-level-select"
                value={tempLevel}
                onChange={(e) => setTempLevel(e.target.value)}
                className="min-h-[44px] w-full rounded-lg border border-border-input bg-canvas p-2.5 text-xs font-medium text-text-main"
              >
                {AVAILABLE_JOB_LEVELS.map((lvl) => (
                  <option key={lvl} value={lvl}>
                    {lvl}
                  </option>
                ))}
              </select>
            </div>

            {/* Date Range Selection */}
            <div className="space-y-2">
              <label htmlFor="mobile-range-select" className="text-xs font-bold text-text-main">
                Date Range
              </label>
              <select
                id="mobile-range-select"
                value={tempRange}
                onChange={(e) => setTempRange(e.target.value)}
                className="min-h-[44px] w-full rounded-lg border border-border-input bg-canvas p-2.5 text-xs font-medium text-text-main"
              >
                {AVAILABLE_DATE_RANGES.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>

            {/* Actions */}
            <div className="flex items-center justify-between gap-3 border-t border-border pt-3">
              <Button
                variant="ghost"
                onClick={() => {
                  setTempDepts([]);
                  setTempDim("gender");
                  setTempLevel("All Levels");
                  setTempRange("All Snapshots");
                }}
              >
                Reset All
              </Button>
              <Button variant="primary" onClick={handleApplyMobile} className="flex-1">
                Apply Filters
              </Button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
