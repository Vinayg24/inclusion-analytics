"use client";

import * as React from "react";
import { Laptop, Moon, Sun } from "lucide-react";
import { useTheme } from "@/hooks/use-theme";
import { IconButton } from "@/components/ui/icon-button";

export function ThemeToggle() {
  const { theme, setTheme } = useTheme();

  const cycleTheme = () => {
    if (theme === "light") setTheme("dark");
    else if (theme === "dark") setTheme("system");
    else setTheme("light");
  };

  const IconComponent = {
    light: Sun,
    dark: Moon,
    system: Laptop,
  }[theme];

  const label = {
    light: "Theme: Light. Click to switch to Dark theme.",
    dark: "Theme: Dark. Click to switch to System preference.",
    system: "Theme: System. Click to switch to Light theme.",
  }[theme];

  return (
    <IconButton
      variant="ghost"
      size="sm"
      aria-label={label}
      onClick={cycleTheme}
      title={label}
      className="text-text-muted hover:text-text-main"
    >
      <IconComponent className="h-5 w-5" aria-hidden="true" />
    </IconButton>
  );
}
