import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class"],
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: "var(--canvas)",
        surface: {
          DEFAULT: "var(--surface)",
          elevated: "var(--surface-elevated)",
          raised: "var(--surface-elevated)",
        },
        border: {
          DEFAULT: "var(--border-decorative)",
          decorative: "var(--border-decorative)",
          input: "var(--border-input)",
          raised: "var(--border-raised)",
        },
        text: {
          DEFAULT: "var(--text-main)",
          main: "var(--text-main)",
          muted: "var(--text-muted)",
        },
        primary: {
          DEFAULT: "var(--primary)",
          hover: "var(--primary-hover)",
          soft: "var(--primary-soft)",
          foreground: "var(--on-primary)",
        },
        accent: {
          DEFAULT: "var(--accent)",
          foreground: "var(--on-accent)",
        },
        success: {
          DEFAULT: "var(--success)",
          soft: "var(--success-soft)",
          foreground: "var(--on-success)",
        },
        warning: {
          DEFAULT: "var(--warning)",
          soft: "var(--warning-soft)",
          foreground: "var(--on-warning)",
        },
        danger: {
          DEFAULT: "var(--danger)",
          soft: "var(--danger-soft)",
          foreground: "var(--on-danger)",
        },
        ring: {
          DEFAULT: "var(--focus-ring)",
          dark: "var(--focus-ring-dark)",
        },
        chart: {
          1: "#07518A",
          2: "#E69F00",
          3: "#009E73",
          4: "#CC79A7",
          5: "#56B4E9",
          6: "#D55E00",
          highlight: "#F5E500",
        },
      },
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "-apple-system", "sans-serif"],
        display: ["var(--font-anton)", "Impact", "sans-serif"],
      },
      fontSize: {
        xs: ["12px", { lineHeight: "1.5" }],
        sm: ["14px", { lineHeight: "1.5" }],
        base: ["16px", { lineHeight: "1.5" }],
        lg: ["18px", { lineHeight: "1.5" }],
        xl: ["20px", { lineHeight: "1.4" }],
        "2xl": ["24px", { lineHeight: "1.3" }],
        "3xl": ["30px", { lineHeight: "1.2" }],
        "4xl": ["36px", { lineHeight: "1.15" }],
        // ── Poster Mode Display Scale (Editorial clamps) ──
        "poster-xl": ["clamp(4rem, 10vw, 11rem)", { lineHeight: "0.9", letterSpacing: "-0.04em" }],
        "poster-lg": ["clamp(2.5rem, 5vw, 6rem)", { lineHeight: "0.95", letterSpacing: "-0.03em" }],
        "poster-md": ["clamp(1.75rem, 3.5vw, 3.5rem)", { lineHeight: "1.0", letterSpacing: "-0.02em" }],
      },
      spacing: {
        "1": "4px",
        "2": "8px",
        "3": "12px",
        "4": "16px",
        "6": "24px",
        "8": "32px",
        "12": "48px",
        "16": "64px",
      },
      borderRadius: {
        sm: "6px",
        DEFAULT: "8px",
        md: "8px",
        lg: "12px",
      },
      boxShadow: {
        sm: "0 1px 2px 0 rgba(11, 28, 48, 0.05)",
        DEFAULT: "0 2px 6px -1px rgba(11, 28, 48, 0.08), 0 1px 3px -1px rgba(11, 28, 48, 0.04)",
        md: "0 4px 12px -2px rgba(11, 28, 48, 0.10), 0 2px 4px -2px rgba(11, 28, 48, 0.05)",
        none: "none",
      },
      transitionDuration: {
        150: "150ms",
        200: "200ms",
      },
      transitionTimingFunction: {
        out: "cubic-bezier(0, 0, 0.2, 1)",
      },
      keyframes: {
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(24px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
      },
      animation: {
        "poster-slide-1": "slideUp 350ms cubic-bezier(0, 0, 0.2, 1) 0ms forwards",
        "poster-slide-2": "slideUp 350ms cubic-bezier(0, 0, 0.2, 1) 60ms forwards",
        "poster-slide-3": "slideUp 350ms cubic-bezier(0, 0, 0.2, 1) 120ms forwards",
        "poster-fade": "fadeIn 400ms cubic-bezier(0, 0, 0.2, 1) 150ms forwards",
      },
    },
  },
  plugins: [],
};

export default config;

