# Staging Deployment & Operations Guide

**Application**: Inclusion Analytics Platform  
**Target Environment**: Vercel Staging  
**Backend Host**: FastAPI on Cloud / VPS / Container  

---

## 1. Vercel Configuration (`vercel.json`)

The frontend repository includes `inclusion-analytics/frontend/vercel.json` configured with:
- `framework: "nextjs"`
- Security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`)
- Immutable caching headers for static chunks (`/_next/static/(.*)`: `max-age=31536000, immutable`).

---

## 2. Environment Variables

Configure the following environment variables in the Vercel Project Settings:

| Variable | Staging Value Example | Description |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `https://api-staging.inclusion-analytics.org` | Target FastAPI backend URL |
| `NODE_ENV` | `production` | Enables production cookie security flags |

---

## 3. Backend CORS Configuration

In `inclusion-analytics/backend/app/main.py`, ensure the staging frontend origins are whitelisted:

```python
origins = [
    "http://localhost:3000",
    "https://*.vercel.app",
    "https://staging.inclusion-analytics.org",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## 4. Post-Deployment Smoke Test Checklist

Execute this smoke test sequence following staging deployment:

1. **Authentication**:
   - Navigate to `/login`.
   - Sign in with demo credentials (`viewer@demo.com` / `DemoViewer123!` or `admin@demo.com` / `DemoAdmin123!`).
   - Confirm redirect to `/dashboard`.
2. **Dashboard Overview**:
   - Confirm Hero band renders with high-contrast headline and supporting insight.
   - Confirm 4 KPI Metric cards render with direct values and sparklines.
   - Confirm Trend, Diverging Bar, Heatmap, and Composition charts render without error.
   - Hover and tap on chart elements; verify cross-highlighting across linked widgets.
3. **Metric Drill-Down**:
   - Click "Review gaps" or click any metric KPI card (e.g. `/dashboard/promotion-gap`).
   - Verify summary strip (Widest gap, Most improved, Groups hidden for privacy).
   - Test filter bar (Department, Dimension, Job Level, Date Range).
   - Switch tabs between `Chart`, `Heatmap`, `Trend`, and `Breakdown Table`.
   - Verify that groups with $k < 5$ display `Hidden (< 5)` and lock icon with zero numerical disclosure.
4. **Theme Toggling**:
   - Open user menu in top bar or navigate to `/settings`.
   - Toggle between Cream Light and Deep Dark; verify no unstyled flashes or illegible text.
5. **Accessibility Check**:
   - Tab through the page with keyboard only; confirm focus rings are clearly visible.

