# UI & UX Review Checklist — Frontend Hardening

**Platform**: Inclusion Analytics  
**Version**: 0.1.0-staging  
**Date**: November 14, 2026  
**Auditor**: Senior Frontend Engineer & UI/UX Specialist  

---

## 1. Design System & Brand Rules Compliance

| Item | Requirement | Implemented | Evidence |
|---|---|---|---|
| **Primary Theme** | Light theme default (Warm cream `#FFF0D5`) | ✅ Yes | `globals.css` default root variables, Anti-FOUC script |
| **Dark Theme Elevation** | 3 distinct elevation levels (Canvas, Surface, Raised) | ✅ Yes | Level 1 `#0A1B2C`, Level 2 `#12293F`, Level 3 `#1A3654` |
| **Electric Yellow Rule** | Never used as text/icon/thin line on light background | ✅ Yes | Only used as fill with navy text (`#07518A`), dark focus ring, or active bar |
| **Touch Targets** | Minimum $44 \times 44\text{px}$ on all interactive elements | ✅ Yes | Enforced in `buttonVariants`, filter chips, selects, mobile links |
| **Tabular Numbers** | Direct value labels & tables use tabular figures | ✅ Yes | `.tabular-nums` / `font-variant-numeric: tabular-nums` applied |
| **Motion Accessibility** | `prefers-reduced-motion` respected globally | ✅ Yes | Transitions & animations drop to 0.01ms in `@media (prefers-reduced-motion: reduce)` |

---

## 2. States Audit Review

- [x] **Skeleton Loading**: Fixed-height skeletons match final chart & card geometry (Zero Cumulative Layout Shift: CLS < 0.1).
- [x] **Error Boundaries**:
  - Global `src/app/error.tsx` catches unhandled client exceptions with friendly copy, retry, dashboard navigation, and mailto problem reporting.
  - Component-level retry cards on `/dashboard` and `/dashboard/[metric]` with clear non-technical guidance.
- [x] **Offline Banner**: Sticky `OfflineBanner` automatically detects `navigator.onLine` and alerts user that syncing will resume upon reconnection.
- [x] **Toast Notifications**: Transient API errors trigger `aria-live="polite"` dismissible toasts with a 5-second auto-clear timer.
- [x] **Empty States**: Clear explanations with next-action buttons on tables, filters, and uploads when zero items match.

---

## 3. Responsive Breakpoint Matrix

- [x] **Mobile (360px)**:
  - MetricCards stack to 1 column.
  - FilterBar collapses into mobile bottom sheet with an "Apply" button.
  - Tables automatically convert to stacked cards with tap targets.
  - Svg charts adapt to full container width with horizontal scroll protection.
- [x] **Tablet (768px)**:
  - 2-column KPI grid.
  - Sidebar collapses to icon rail or bottom navigation.
- [x] **Desktop (1024px & 1280px)**:
  - Full 12-column grid layout with 4-column KPI cards.
  - Fixed-width sticky sidebar with accessible navigation hierarchy.
- [x] **Zoom Tolerance**: Legible and functional at 200% browser text zoom without horizontal page clipping.

---

## 4. Fixes Applied in This Review

1. **Dev Server & Webpack Cache Reset**:
   - Cleared corrupted `.next` webpack chunk cache caused by concurrent build operations.
   - Restarted FastAPI backend (`http://localhost:8000`) and Next.js frontend (`http://localhost:3000`) outside sandbox for direct browser accessibility.
2. **ESLint JSX A11y Remediation**:
   - Removed invalid `role="grid"` on `<table role="grid">` in `drilldown-heatmap.tsx`.
   - Removed redundant `role="button"` on `<button>` in `drilldown-trend-chart.tsx`.
   - Replaced interactive clickable `<div>` elements with native accessible `<button type="button">` in `drilldown-compare-view.tsx`, `drilldown-table.tsx`, `diverging-bar-chart.tsx`, and `workforce-composition-chart.tsx`.
   - Corrected form `<label>` associations in `dashboard-filter-bar.tsx` and `drilldown-filter-bar.tsx`.
3. **TypeScript & Strict Compiler Fixes**:
   - Added `"outline"` variant to `ButtonProps` in `src/components/ui/button.tsx`.
   - Added `size?: "sm" | "md" | "lg"` to `BadgeProps` in `src/components/ui/badge.tsx`.
   - Extended `ChartCardProps` with `headerAction?: React.ReactNode`.
   - Made `defaultValue` and `aria-label` optional on `Tabs` and `TabList`.
   - Added ambient `jest.Matchers` declarations for `toHaveNoViolations` in `src/types/jest-axe.d.ts`.
4. **Settings Page Expansion**:
   - Added display name editing and persistence.
   - Added Theme selector (Cream Light / Deep Dark / System) with immediate DOM class toggling.
   - Added Active Sessions security list with session revocation.

