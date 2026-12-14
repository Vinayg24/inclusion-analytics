"use client";

import * as React from "react";
import { Database, Info } from "lucide-react";
import { DataSourceDrawer, SourceProfileData } from "./data-source-drawer";

interface PublicDataBadgeProps {
  sourceName?: string;
  sourceVersion?: string;
  isPublicSurvey?: boolean;
  profile?: SourceProfileData | null;
}

export function PublicDataBadge({
  sourceName = "Stack Overflow Annual Developer Survey",
  sourceVersion = "2026",
  isPublicSurvey = true,
  profile,
}: PublicDataBadgeProps) {
  const [isDrawerOpen, setIsDrawerOpen] = React.useState(false);

  if (!isPublicSurvey) return null;

  return (
    <>
      <button
        type="button"
        onClick={() => setIsDrawerOpen(true)}
        className="inline-flex items-center gap-1.5 rounded-full border border-primary/20 bg-primary/10 px-3 py-1 text-xs font-semibold text-primary transition-colors hover:bg-primary/20 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary shadow-xs"
        aria-label="View public survey data provenance and legal terms"
      >
        <Database className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
        <span>Public survey data: {sourceName} {sourceVersion} (ODbL 1.0)</span>
        <Info className="h-3 w-3 opacity-75" aria-hidden="true" />
      </button>

      <DataSourceDrawer
        isOpen={isDrawerOpen}
        onClose={() => setIsDrawerOpen(false)}
        profile={profile}
      />
    </>
  );
}

