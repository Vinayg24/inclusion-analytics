/**
 * Plain Language Copy Dictionary & Technical Term Definitions
 *
 * Target audience: HR administrators, institutional leaders, and diversity officers (non-technical).
 * Rule: Replace technical jargon with clear, reassuring plain words; keep the technical term
 * accessible inside an interactive tooltip.
 */

export interface TermDefinition {
  /** The plain-language label shown in UI */
  label: string;
  /** Short summary or subtitle */
  subtitle: string;
  /** The technical term or jargon */
  technicalTerm: string;
  /** Educational explanation provided in the tooltip */
  tooltip: string;
}

export const PLAIN_LANGUAGE_COPY = {
  // Representation & Equity Metrics
  underRepresentedGroups: {
    label: "Under-represented groups (%)",
    subtitle: "Share of workforce from historically under-represented demographics",
    technicalTerm: "URM %",
    tooltip:
      "URM % — Proportion of employees identifying as historically under-represented racial, ethnic, or demographic groups within your institution.",
  },
  privacyThreshold: {
    label: "Small groups hidden",
    subtitle: "Fewer than 5 people",
    technicalTerm: "k ≥ 5 Privacy Threshold",
    tooltip:
      "Differential privacy rule (k ≥ 5): Cohorts smaller than 5 individuals are automatically hidden with secondary cell masking to prevent reverse-identifying individuals.",
  },
  genderBalance: {
    label: "Gender balance score",
    subtitle: "1.0 represents balanced female-to-male parity",
    technicalTerm: "Gender Parity Index",
    tooltip:
      "Gender Parity Index — The proportion of female to male employees across departments or pay bands. A score of 1.0 indicates perfect balance; values under 1.0 indicate lower female representation.",
  },
  gapsToReview: {
    label: "Gaps to review",
    subtitle: "Statistically flagged pay or promotion differences",
    technicalTerm: "Active Disparities",
    tooltip:
      "Active Disparities — Measurable gaps in salary, promotion timing, or retention between reference and comparison groups that warrant leadership attention.",
  },
  payRatio: {
    label: "Pay ratio (women vs men)",
    subtitle: "Median compensation comparison within equivalent job levels",
    technicalTerm: "Unadjusted & Adjusted Pay Ratio",
    tooltip:
      "Pay Ratio — Calculated as median salary of women divided by median salary of men. 0.95 means women earn $0.95 for every $1.00 earned by men in equivalent roles.",
  },

  // Operational & Workflow Actions
  uploadData: {
    label: "Upload data",
    subtitle: "Import new employee records via CSV or XLSX",
    technicalTerm: "Ingest dataset",
    tooltip:
      "Dataset Ingestion — Securely parse, validate schema constraints, and compute institutional diversity baselines.",
  },
  institution: {
    label: "Institution",
    subtitle: "Your isolated organizational workspace",
    technicalTerm: "Tenant",
    tooltip:
      "Multi-tenant Partitioning — Every university and enterprise has a strictly isolated database partition. Your records are never visible to other organizations.",
  },
  totalRecords: {
    label: "Active employees",
    subtitle: "Total records currently active in baseline dataset",
    technicalTerm: "Sample Headcount (N)",
    tooltip:
      "Total Headcount (N) — Total unique active employee records analyzed in the latest validated dataset snapshot.",
  },
  promotionGap: {
    label: "Promotion rate gap",
    subtitle: "Difference in advancement speed across cohorts",
    technicalTerm: "Promotion Velocity Disparity",
    tooltip:
      "Promotion Gap — Percentage point difference between the promotion rate of a specific demographic group and the reference baseline.",
  },
  turnoverRate: {
    label: "Annual turnover rate",
    subtitle: "Percentage of cohort leaving within the past 12 months",
    technicalTerm: "Cohort Attrition Rate",
    tooltip:
      "Cohort Attrition Rate — Calculated as leavers divided by beginning headcount for each demographic subgroup.",
  },
} as const;
