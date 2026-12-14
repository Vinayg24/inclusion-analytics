import type { Metadata } from "next";
import "./globals.css";
import Providers from "./providers";

const inter = { variable: "font-sans" };
const anton = { variable: "font-display" };

export const metadata: Metadata = {
  title: "Inclusion Analytics Platform",
  description:
    "Institutional diversity, equity, and pay-parity analytics with explainable ML and statistical privacy protection.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${anton.variable}`} suppressHydrationWarning>
      <head>
        {/* Anti-FOUC theme hydration script */}
        <script
          dangerouslySetInnerHTML={{
            __html: `
              try {
                const stored = localStorage.getItem('ia_theme_preference');
                const dark = stored === 'dark' || (stored === 'system' || !stored) && window.matchMedia('(prefers-color-scheme: dark)').matches;
                if (dark) document.documentElement.classList.add('dark');
                else document.documentElement.classList.remove('dark');
              } catch (_) {}
            `,
          }}
        />
      </head>
      <body className="min-h-screen bg-canvas font-sans text-text-main selection:bg-primary-soft selection:text-primary">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
