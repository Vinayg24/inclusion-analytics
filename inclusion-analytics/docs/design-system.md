# Inclusion Analytics Platform — Design System & Visual Specification

> **Target Audience**: HR administrators, diversity & inclusion officers, and university leadership (non-technical).  
> **Brand Persona**: Trustworthy, warm, institutional, and clear. Never flashy or alarming.  
> **Default Theme**: **LIGHT** (Warm Cream `#FFF0D5` identity with deep institutional blue `#07518A`).  
> **Accessibility Target**: WCAG 2.1 Level AA (Strict compliance across both light and dark themes).  
> **Dashboard Density**: Compact but readable (8px spacing grid, tabular numbers, subtle 1px borders, soft shadows, no decorative gradients, no glassmorphism).

---

## 1. Brand & Semantic Color Tokens

### Primary Brand Palette
- **Deep Blue**: `#07518A` (Institutional anchor, light mode desktop sidebar, primary buttons)
- **Warm Cream**: `#FFF0D5` (Base canvas in light mode, primary button text)
- **Electric Yellow**: `#F5E500` (High-contrast accent fill; strictly governed by Yellow Rules)

---

### Three Elevation Levels (Light & Dark)

To ensure dark mode is **never a flat navy slab**, three distinct elevation levels separate content:

| Elevation Level | Light Theme | Dark Theme | Usage |
|---|---|---|---|
| **Level 1: Canvas** | `#FFF0D5` | `#0A1B2C` | Deepest root background behind all layout elements |
| **Level 2: Surface** | `#FFFBF2` | `#12293F` | Content cards, data tables, analytical panels |
| **Level 3: Raised** | `#FFFFFF` | `#1A3654` | Dark mode sidebar, modals, dropdown menus, popovers |

---

### Semantic Tokens Mapping

| Token Name | Light Theme Hex | Dark Theme Hex | Semantic Usage |
|---|---|---|---|
| `canvas` | `#FFF0D5` | `#0A1B2C` | Level 1 application background |
| `surface` | `#FFFBF2` | `#12293F` | Level 2 content cards, tables, panels |
| `surface-elevated` | `#FFFFFF` | `#1A3654` | Level 3 raised sidebar, modals, dropdowns |
| `border-decorative` | `#E3D3B5` | `#1E3E5B` | 1px subtle cards & panel frames |
| `border-input` | `#6B87A0` | `#5E85A8` | Accessible 3:1+ form field boundaries |
| `border-raised` | `#D8C3A0` | `#234970` | Elevated boundaries for raised dark surfaces |
| `text-main` | `#1B2A3A` | `#EAF1F7` | Primary body and heading copy |
| `text-muted` | `#4A5A6A` | `#9DB3C7` | Secondary labels, timestamps, helpers |
| `primary` | `#07518A` | `#7FB8E6` | Primary buttons, active tabs, brand icons |
| `primary-hover` | `#054270` | `#A5CEEE` | Hover state for primary buttons |
| `on-primary` | `#FFF0D5` | `#0A1B2C` | Text inside primary interactive buttons |
| `primary-soft` | `#E3EEF6` | `#173754` | Selected rows, info alert backgrounds |
| `accent` | `#F5E500` | `#F5E500` | Accent highlights & active nav indicator |
| `on-accent` | `#07518A` | `#0A1B2C` | Navy text on yellow fill |
| `success` | `#1E7A3C` | `#6FD08C` | Positive statuses & metrics |
| `success-soft` | `#E3F2E7` | `#143822` | Success badge & alert background |
| `warning` | `#A14607` | `#F2B35E` | Privacy suppression & attention alerts |
| `warning-soft` | `#FCEBD3` | `#382813` | Warning badge & alert background |
| `danger` | `#A32018` | `#FF8A80` | Validation errors & destructive actions |
| `danger-soft` | `#FBE3E0` | `#3A1A18` | Error badge & alert background |
| `focus-ring` | `#07518A` | `#F5E500` | 2px solid focus ring (switches on blue/dark) |

---

## 2. WCAG 2.1 Contrast Verification Table

Verified via `npm run check-contrast` (All color pairs pass WCAG 2.1 AA):

| Theme | Pair Name | Foreground | Background | Type | Ratio | Target | Status |
|---|---|---|---|---|---|---|---|
| light | Main text on canvas | `#1B2A3A` | `#FFF0D5` | text | **12.98:1** | 4.5:1 | Pass (AAA) |
| light | Main text on surface | `#1B2A3A` | `#FFFBF2` | text | **14.13:1** | 4.5:1 | Pass (AAA) |
| light | Muted text on canvas | `#4A5A6A` | `#FFF0D5` | text | **6.31:1** | 4.5:1 | Pass (AA) |
| light | Muted text on surface | `#4A5A6A` | `#FFFBF2` | text | **6.87:1** | 4.5:1 | Pass (AA) |
| light | Input border on surface | `#6B87A0` | `#FFFBF2` | ui | **3.63:1** | 3.0:1 | Pass (AA) |
| light | Decorative border on canvas | `#E3D3B5` | `#FFF0D5` | ui | **1.31:1** | 3.0:1 | Exempt (1px Decorative) |
| light | Primary button (cream on blue) | `#FFF0D5` | `#07518A` | text | **7.32:1** | 4.5:1 | Pass (AAA) |
| light | Highlight CTA (blue text on yellow) | `#07518A` | `#F5E500` | text | **6.30:1** | 4.5:1 | Pass (AA) |
| light | Success text on canvas | `#1E7A3C` | `#FFF0D5` | text | **4.78:1** | 4.5:1 | Pass (AA) |
| light | Warning text on canvas | `#A14607` | `#FFF0D5` | text | **5.50:1** | 4.5:1 | Pass (AA) |
| light | Warning text on surface | `#A14607` | `#FFFBF2` | text | **5.99:1** | 4.5:1 | Pass (AA) |
| light | Danger text on canvas | `#A32018` | `#FFF0D5` | text | **6.73:1** | 4.5:1 | Pass (AAA) |
| light | Primary sidebar text on blue | `#FFF0D5` | `#07518A` | text | **7.32:1** | 4.5:1 | Pass (AAA) |
| light | Sidebar muted icon on blue | `#B3D1E8` | `#07518A` | ui | **5.17:1** | 3.0:1 | Pass (AA) |
| light | Pill CTA (deep blue on yellow) | `#07518A` | `#F5E500` | text | **6.30:1** | 4.5:1 | Pass (AA) |
| light | Cream surface pill CTA (cream on deep blue) | `#FFF0D5` | `#07518A` | text | **7.32:1** | 4.5:1 | Pass (AAA) |
| light | Text over hero image with deep blue overlay | `#FFF0D5` | `#07518A` | text | **7.32:1** | 4.5:1 | Pass (AAA) |
| light | Supporting text on hero deep blue | `#B3D1E8` | `#07518A` | text | **5.17:1** | 4.5:1 | Pass (AA) |
| dark | Dark main text on canvas (Level 1) | `#EAF1F7` | `#0A1B2C` | text | **15.28:1** | 4.5:1 | Pass (AAA) |
| dark | Dark main text on surface (Level 2) | `#EAF1F7` | `#12293F` | text | **13.02:1** | 4.5:1 | Pass (AAA) |
| dark | Dark main text on raised surface (Level 3) | `#EAF1F7` | `#1A3654` | text | **10.84:1** | 4.5:1 | Pass (AAA) |
| dark | Dark muted text on canvas | `#9DB3C7` | `#0A1B2C` | text | **8.05:1** | 4.5:1 | Pass (AAA) |
| dark | Dark muted text on surface | `#9DB3C7` | `#12293F` | text | **6.86:1** | 4.5:1 | Pass (AA) |
| dark | Dark muted text on raised surface | `#9DB3C7` | `#1A3654` | text | **5.71:1** | 4.5:1 | Pass (AA) |
| dark | Dark input border on surface | `#5E85A8` | `#12293F` | ui | **3.81:1** | 3.0:1 | Pass (AA) |
| dark | Dark primary button text | `#0A1B2C` | `#7FB8E6` | text | **8.21:1** | 4.5:1 | Pass (AAA) |
| dark | Dark accent text (navy on yellow) | `#0A1B2C` | `#F5E500` | text | **13.34:1** | 4.5:1 | Pass (AAA) |
| dark | Dark pill CTA on dark/blue surface | `#0A1B2C` | `#F5E500` | text | **13.34:1** | 4.5:1 | Pass (AAA) |
| dark | Dark text over image with navy overlay | `#EAF1F7` | `#07518A` | text | **7.22:1** | 4.5:1 | Pass (AA) |
| dark | Dark success text on canvas | `#6FD08C` | `#0A1B2C` | text | **9.18:1** | 4.5:1 | Pass (AAA) |
| dark | Dark warning text on canvas | `#F2B35E` | `#0A1B2C` | text | **9.44:1** | 4.5:1 | Pass (AAA) |
| dark | Dark danger text on canvas | `#FF8A80` | `#0A1B2C` | text | **7.63:1** | 4.5:1 | Pass (AAA) |
| dark | Dark focus ring on canvas | `#F5E500` | `#0A1B2C` | ui | **13.34:1** | 3.0:1 | Pass (AAA) |

---

## 3. Yellow Rules (Strict Enforcement)

Electric yellow (`#F5E500`) has a relative luminance of ~0.78.
- On light cream (`#FFF0D5`), contrast is **1.2:1**, failing all WCAG standards.
- On deep blue (`#07518A`), contrast is **7.1:1**, exceeding WCAG AAA.

### The 4 Rules:
1. **NEVER USE YELLOW AS BODY OR HEADING TEXT** on light or white backgrounds.
2. **NEVER USE YELLOW FOR ICONS OR THIN LINES** on light backgrounds.
3. **YELLOW IS ONLY PERMITTED AS:**
   - A **solid fill** with deep blue text on it (`#07518A` text on `#F5E500` fill, 6.3:1 contrast) — used for pill CTA buttons and status badges.
   - An **active indicator bar** (4px wide) on the desktop sidebar.
   - A **focus ring** (`2px solid #F5E500`) on dark surfaces and deep blue panels.
   - A **decorative accent bar** (aria-hidden) on deep blue hero panels.
4. **Yellow never carries status alone**: Badges always combine text + SVG icon or a 6px status dot.

---

## 4. Typography Scale & Hierarchy

| Role | Font Family | Size / Line-Height | Weight / Style | Usage |
|---|---|---|---|---|
| **Hero Display** | Anton | clamp(2.5rem, 5vw, 5rem) / 0.95 | Normal, Uppercase, Tracking-Tight | Landing hero, Dashboard hero band, Auth statements |
| **Big KPI Numeral** | Anton | clamp(2rem, 4vw, 3rem) / 1.0 | Normal, Tabular-Nums | StatTile primary numbers, Stat strip |
| **Page Title** | Inter | 30px (1.875rem) / 1.2 | Bold | Single source of truth page title on canvas |
| **Section Title** | Inter | 20px (1.25rem) / 1.4 | SemiBold | SectionHeader, major group breaks |
| **Card Title** | Inter | 16px (1.0rem) / 1.4 | SemiBold | CardHeader titles, modal titles |
| **Body Reading** | Inter | 16px (1.0rem) / 1.5 | Regular | Descriptive text, educational copy |
| **Body Dense UI** | Inter | 14px (0.875rem) / 1.5 | Regular / Medium | Data tables, form inputs, button labels |
| **Caption & Tag** | Inter | 12px (0.75rem) / 1.5 | Medium / SemiBold | Micro-labels, badge text, tooltips (min 4.5:1) |

---

## 5. Surfaces, Depth & Component Rules

### Surfaces & Depth
- **Single Card Level on Canvas**: Avoid "boxes inside boxes". Use spacing and thin 1px dividers (`border-b border-border/40`), never nested bordered cards.
- **Card Styling**: Surface background, 1px border (`border-border`), radius 12 (`rounded-xl`), `shadow-sm`.
- **Interactive Hover Lift**: Cards supporting interaction lift 2px (`hover:-translate-y-0.5`), gain `shadow-md`, and shift border toward primary (`hover:border-primary/60`) over a 150ms ease-out curve.
- **No Duplicate Page Titles**: The top bar is a slim utility bar with breadcrumbs and user controls. The page's own header is the ONLY place the page title appears.

### Component Upgrades
1. **StatTile**: Integrates big Anton numerals, plain-language title with `<TermTooltip>`, status pill-dot badge, and accessible `<Sparkline>`.
2. **Sparkline**: Tiny accessible SVG trend lines (80–120px) without cluttering axes; features smooth stroke, gradient fill, and end dot.
3. **SectionHeader**: Standardized section title + one-line description + optional action.
4. **InsightBanner**: Institutional takeaway callouts with soft background, SVG icon, and direct action.
5. **ChartCard**: Combines takeaway sentence, expand modal, and accessible "View as table" toggle button.
6. **Badge**: Supports `dot` prop rendering a 6px status indicator circle alongside text.
7. **Tooltip**: Works seamlessly on hover, focus, AND tap (mobile touch friendly).

---

## 6. Plain Language Governance Dictionary

| Plain Language Term (UI Display) | Technical Jargon | Plain Meaning & Educational Tooltip |
|---|---|---|
| **Under-represented groups (%)** | URM % | Proportion of employees identifying as historically under-represented racial, ethnic, or demographic groups. |
| **Small groups hidden (fewer than 5 people)** | k ≥ 5 Privacy Threshold | Cohorts smaller than 5 individuals are automatically hidden with secondary masking to prevent reverse-identifying individuals. |
| **Gender balance score** | Gender Parity Index | Ratio of female to male representation. 1.0 indicates balanced parity; < 1.0 indicates female under-representation. |
| **Gaps to review** | Active Disparities | Statistically flagged gaps in pay, promotion timing, or retention requiring institutional audit. |
| **Pay ratio (women vs men)** | Unadjusted / Adjusted Pay Ratio | Median salary of female cohort divided by median salary of reference male cohort. |
| **Upload data** | Ingest dataset | Securely import and validate employee CSV or Excel records. |
| **Institution** | Tenant | Isolated organizational partition ensuring datasets never mix between organizations. |
