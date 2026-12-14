/**
 * Design tokens and semantic brand constants.
 * Note: Raw hex values should NEVER be used directly in application components;
 * reference semantic Tailwind utility classes (e.g., `bg-primary`, `text-text-main`).
 */

export const BRAND_COLORS = {
  deepBlue: "#07518A",
  warmCream: "#FFF0D5",
  electricYellow: "#F5E500",
} as const;

export const SEMANTIC_LIGHT = {
  canvas: "#FFF0D5",
  surface: "#FFFBF2",
  surfaceElevated: "#FFFFFF",
  borderDecorative: "#E3D3B5",
  borderInput: "#6B87A0",
  textMain: "#1B2A3A",
  textMuted: "#4A5A6A",
  primary: "#07518A",
  primaryHover: "#054270",
  onPrimary: "#FFF0D5",
  primarySoft: "#E3EEF6",
  accent: "#F5E500",
  onAccent: "#07518A",
  success: "#1E7A3C",
  successSoft: "#E3F2E7",
  warning: "#A14607",
  warningSoft: "#FCEBD3",
  danger: "#A32018",
  dangerSoft: "#FBE3E0",
} as const;

export const SEMANTIC_DARK = {
  canvas: "#0A1B2C",
  surface: "#12293F",
  surfaceElevated: "#1A3654",
  borderDecorative: "#1E3E5B",
  borderInput: "#5E85A8",
  textMain: "#EAF1F7",
  textMuted: "#9DB3C7",
  primary: "#7FB8E6",
  primaryHover: "#A5CEEE",
  onPrimary: "#0A1B2C",
  primarySoft: "#173754",
  accent: "#F5E500",
  onAccent: "#0A1B2C",
  success: "#6FD08C",
  successSoft: "#143822",
  warning: "#F2B35E",
  warningSoft: "#382813",
  danger: "#FF8A80",
  dangerSoft: "#3A1A18",
} as const;

/**
 * Color-blind safe qualitative palette for analytics and data visualization (Okabe-Ito).
 */
export const CHART_PALETTE = [
  "#07518A", // Deep blue
  "#E69F00", // Orange
  "#009E73", // Bluish green
  "#CC79A7", // Reddish purple
  "#56B4E9", // Sky blue
  "#D55E00", // Vermilion
] as const;

export const OKABE_ITO_PALETTE = CHART_PALETTE;

export const YELLOW_USAGE_RULES = [
  "Electric yellow is an ACCENT ONLY (<= 5% of viewport area).",
  "NEVER use electric yellow as body text or heading text on light backgrounds (1.1:1 fails WCAG AA).",
  "NEVER use electric yellow as thin lines (< 3px) or standalone icons on light backgrounds.",
  "ELECTRIC YELLOW AS FILL is permitted with Deep Blue text (#07518A on #F5E500 = 6.3:1 - passes WCAG AAA for large text and AA for normal text).",
  "In dark mode, electric yellow (#F5E500) against dark canvas (#0A1B2C) achieves 13.8:1 contrast.",
  "Never use electric yellow as the sole carrier of semantic meaning (e.g., must be paired with icon or text).",
] as const;

/**
 * Privacy suppression threshold constant across the entire platform.
 */
export const PRIVACY_SUPPRESSION_THRESHOLD = 5;

/**
 * Typography system specifications:
 * - DATA MODE (default): Inter font for all body copy, inputs, tables, cards, charts, and drill-down analytics.
 * - POSTER MODE (high-impact only): Anton font via next/font/google, used ONLY for large hero titles and big stat numerals.
 */
export const TYPOGRAPHY_MODES = {
  data: {
    fontFamily: "Inter, system-ui, sans-serif",
    targetScreens: ["tables", "forms", "modals", "charts", "drill-down", "body text"],
  },
  poster: {
    fontFamily: "Anton, Impact, sans-serif",
    targetScreens: [
      "public landing hero",
      "auth left panel headline",
      "dashboard hero band banner",
    ],
    restrictions:
      "NEVER use giant display type in data tables, form fields, chart labels, or drill-downs.",
  },
} as const;

export const POSTER_FONT_TOKENS = {
  display: "var(--font-anton)",
  posterXl: "clamp(4rem, 10vw, 11rem)",
  posterLg: "clamp(2.5rem, 5vw, 6rem)",
  posterMd: "clamp(1.75rem, 3.5vw, 3.5rem)",
  tracking: "-0.04em",
} as const;
