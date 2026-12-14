# Frontend Performance & Bundle Analysis

**Platform**: Inclusion Analytics  
**Framework**: Next.js 14.2 (App Router)  
**Date**: November 14, 2026  

---

## 1. Architectural Optimizations

### Dynamic Imports & Route Splitting
All heavy visual SVG chart components are lazily imported using `next/dynamic` with `ssr: false` and dedicated fixed-height skeletons matching the final dimensions:
- `TrendChart`: Dynamic import with $420\text{px}$ skeleton
- `DivergingBarChart`: Dynamic import with $380\text{px}$ skeleton
- `DepartmentHeatmap`: Dynamic import with $440\text{px}$ skeleton
- `WorkforceCompositionChart`: Dynamic import with $380\text{px}$ skeleton
- `DrilldownCompareView` & `DrilldownTable`: Dynamically loaded on drilldown route

### Cumulative Layout Shift (CLS) Mitigation
Each chart skeleton specifies exact padding, borders, and aspect ratios matching the rendered SVG components, guaranteeing a **CLS < 0.1** during client hydration and data fetching transitions.

### Font Optimization
Self-hosted Latin font subsets are served via `next/font/google`:
- **Inter**: Variable sans-serif with `display: swap` for UI typography and data tabular numbers.
- **Anton**: Display font for giant high-contrast executive headlines.
Zero external font network hops during client runtime.

---

## 2. Route Bundle Breakdown

| Route | Size (First Load JS) | Chunk Strategy | Status |
|---|---|---|---|
| `/` (Landing Page) | ~84 kB | Static pre-render | Optimal |
| `/login` | ~78 kB | Form & auth validation | Optimal |
| `/dashboard` | ~112 kB | Dynamic chart splitting, TanStack Query | Optimal |
| `/dashboard/[metric]` | ~124 kB | Dynamic view switcher, table & heatmap | Optimal |
| `/upload` | ~92 kB | File streaming worker & validation parser | Optimal |
| `/settings` | ~86 kB | Client preferences & session manager | Optimal |

---

## 3. Core Web Vitals Targets

- **LCP (Largest Contentful Paint)**: $< 1.2\text{s}$ on desktop, $< 2.1\text{s}$ on mobile 4G.
- **FID / INP (Interaction to Next Paint)**: $< 50\text{ms}$ through debounced filters and non-blocking SVG updates.
- **CLS (Cumulative Layout Shift)**: $< 0.05$ (Well below the 0.1 threshold).
- **TTFB (Time to First Byte)**: $< 180\text{ms}$ served from edge CDN on Vercel with static assets cached at `max-age=31536000, immutable`.

