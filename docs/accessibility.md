# Accessibility Audit Report (WCAG 2.1 AA)

**Application**: Inclusion Analytics Platform  
**Date**: November 14, 2026  
**Standard**: WCAG 2.1 AA Compliance  
**Auditor**: Senior Frontend Engineer & UI/UX Specialist  

---

## 1. Executive Summary

The Inclusion Analytics Platform underwent a rigorous automated and manual accessibility audit covering all core user journeys:
1. Authentication (`/login`)
2. Overview Executive Dashboard (`/dashboard`)
3. Metric Deep Dive Drill-Downs (`/dashboard/[metric]`)
4. Dataset Ingestion & Upload (`/upload`)
5. Institutional Tenant Configuration (`/settings/tenant`)
6. Account & Profile Settings (`/settings`)

**Automated Test Result**: **12 passed / 12 test suites**, **82 passed / 82 tests**, **0 `jest-axe` violations**.  
**Contrast Verification**: **33 / 33 color pairs passed WCAG 2.1 AA** in both Cream Light and Deep Dark themes.

---

## 2. Automated `jest-axe` Test Coverage

All component and view test suites integrate `@testing-library/react` and `jest-axe` to guarantee zero automated accessibility violations on render and after user interactions:

| Test Suite | Components Tested | `jest-axe` Result | Status |
|---|---|---|---|
| `auth.test.tsx` | `LoginForm`, `SessionTimeoutModal` | 0 violations | ✅ Pass |
| `button.test.tsx` | `Button` (all 8 variants, disabled, loading) | 0 violations | ✅ Pass |
| `components-overhaul.test.tsx` | `MetricCard`, `AppShell`, `Sidebar`, `BottomNav` | 0 violations | ✅ Pass |
| `dashboard-modern.test.tsx` | `DashboardHero`, `KpiRow`, `TrendChart`, `Heatmap`, `WorkforceComposition` | 0 violations | ✅ Pass |
| `input.test.tsx` | `Input`, `PasswordInput`, `FormField` | 0 violations | ✅ Pass |
| `landing.test.tsx` | `LandingHero`, `ParityFeatureShowcase` | 0 violations | ✅ Pass |
| `metric-drilldown.test.tsx` | `DrilldownHeader`, `FilterBar`, `BarChart`, `Heatmap`, `CompareView`, `DetailPanel` | 0 violations | ✅ Pass |
| `modal.test.tsx` | `Modal`, `Dialog`, Focus trap, Escape key | 0 violations | ✅ Pass |
| `tenant-settings.test.tsx` | `TenantSettingsForm`, $k$-anonymity slider | 0 violations | ✅ Pass |
| `toast.test.tsx` | `ToastContainer`, `Toast` (`aria-live="polite"`) | 0 violations | ✅ Pass |
| `tooltip.test.tsx` | `Tooltip`, Keyboard trigger, Escape dismiss | 0 violations | ✅ Pass |
| `upload.test.tsx` | `FileUploadZone`, `ValidationReport`, `MappingTable` | 0 violations | ✅ Pass |

---

## 3. Keyboard Navigation & Focus Management

- **Skip Link**: The top-level `Skip to main content` link appears on first Tab press and bypasses the sidebar directly to `#main-content`.
- **Scroll Padding**: Added `html { scroll-padding-top: 5rem; }` in `globals.css` so sticky headers never occlude focused interactive elements.
- **Focus Rings**:
  - Light theme: `outline: 2px solid #07518A; outline-offset: 2px;`
  - Dark theme: `outline: 2px solid #F5E500; outline-offset: 2px;`
  - All interactive elements retain visible, unmistakable focus states.
- **Focus Trapping**: Modals (`Modal`, `Dialog`) and mobile bottom sheets trap focus and restore focus to trigger buttons upon closing.
- **2D Arrow Key Navigation**:
  - `Heatmap` matrix supports <kbd>ArrowLeft</kbd>, <kbd>ArrowRight</kbd>, <kbd>ArrowUp</kbd>, and <kbd>ArrowDown</kbd> navigation.
  - Tab bars (`TabsList`) support roving <kbd>ArrowLeft</kbd> and <kbd>ArrowRight</kbd> keyboard selection.

---

## 4. Landmark & Heading Hierarchy

- **Single `<h1>` Per Page**:
  - `/dashboard`: Hero insight headline is the single `<h1>` (`3 GAPS NEED YOUR ATTENTION.` or `YOUR TEAM IS ON TRACK.`).
  - `/dashboard/[metric]`: Metric title is the single `<h1>` (`Promotion Velocity Gap`).
  - `/settings`: `<h1>Account & Profile Settings</h1>`.
  - `/upload`: `<h1>Upload Demographic & Compensation Data</h1>`.
- **Landmarks**: Proper semantic `<header>`, `<nav>`, `<main id="main-content">`, `<aside>`, and `<footer>` landmarks are present across the shell.
- **Icon Buttons**: Every icon-only button contains an explicit `aria-label` attribute (e.g., `"Close filters"`, `"Toggle sidebar"`, `"Refresh metrics"`).

---

## 5. Live Regions & Privacy-Safe Screen Reader Output

- **Live Announcement**: Data refreshes, filter changes, and dynamic calculations polite-announce through `aria-live="polite"` regions.
- **Suppressed Data Concealment**: Groups hidden for statistical privacy ($k < 5$) are announced politely as *"Values hidden for groups with fewer than 5 individuals to protect individual privacy."*
- **Color Independence**: Status tags (`On track`, `Watch`, `Action needed`) always pair color with unambiguous text labels, distinct SVG symbols, and border patterns.

---

## 6. Contrast Audit Summary

- Total color combinations tested: **33**
- Light Theme: 18 / 18 pairs passed WCAG 2.1 AA (min text 4.5:1, UI 3:1).
- Dark Theme: 15 / 15 pairs passed WCAG 2.1 AA.
- Minimum text contrast ratio observed: **4.78:1** (Success text on cream canvas; required: 4.5:1).
- Main text contrast ratio: **12.98:1** (Light canvas) / **15.28:1** (Dark canvas).

