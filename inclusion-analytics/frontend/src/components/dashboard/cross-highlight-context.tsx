"use client";

import * as React from "react";

export interface CrossHighlightContextType {
  highlightedDepartment: string | null;
  setHighlightedDepartment: (dept: string | null) => void;
  highlightedSeries: string | null;
  setHighlightedSeries: (series: string | null) => void;
  selectedMetric: string;
  setSelectedMetric: (metric: string) => void;
}

const CrossHighlightContext = React.createContext<CrossHighlightContextType | null>(null);

export function CrossHighlightProvider({ children }: { children: React.ReactNode }) {
  const [highlightedDepartment, setHighlightedDepartment] = React.useState<string | null>(null);
  const [highlightedSeries, setHighlightedSeries] = React.useState<string | null>(null);
  const [selectedMetric, setSelectedMetric] = React.useState<string>("representation");

  return (
    <CrossHighlightContext.Provider
      value={{
        highlightedDepartment,
        setHighlightedDepartment,
        highlightedSeries,
        setHighlightedSeries,
        selectedMetric,
        setSelectedMetric,
      }}
    >
      {children}
    </CrossHighlightContext.Provider>
  );
}

export function useCrossHighlight() {
  const context = React.useContext(CrossHighlightContext);
  if (!context) {
    throw new Error("useCrossHighlight must be used within a CrossHighlightProvider");
  }
  return context;
}
