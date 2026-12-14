/**
 * Privacy and Terms constants.
 *
 * NOTE: Unknown institutional or legal details are explicitly retained as visible
 * placeholders per system policy. Do not replace them with unverified entity names.
 */

export const PRIVACY_PLACEHOLDERS = {
  INSTITUTION_NAME: "[INSTITUTION NAME - to be completed]",
  CONTACT_EMAIL: "[CONTACT EMAIL - to be completed]",
  JURISDICTION: "[JURISDICTION / APPLICABLE LAW - to be completed]",
  LAST_UPDATED_DATE: "[LAST UPDATED DATE - to be completed]",
  PLATFORM_NAME: "Inclusion Analytics Platform",
  DPO_CONTACT: "[DATA PROTECTION OFFICER / PRIVACY LEAD - to be completed]",
  MAILING_ADDRESS: "[PHYSICAL MAILING ADDRESS - to be completed]",
} as const;

export const PRIVACY_POLICY_SECTIONS = [
  { id: "overview", title: "1. Platform Purpose & Scope" },
  { id: "collection", title: "2. Data We Collect & Process" },
  { id: "access-roles", title: "3. Access Controls (Admin vs Viewer)" },
  { id: "suppression", title: "4. Small Group Privacy Floor (k < 5)" },
  { id: "explainability", title: "5. Machine Learning & Individual Explanations" },
  { id: "retention", title: "6. Data Retention & Automatic Purge" },
  { id: "controls", title: "7. Your Data Controls (Export, Erase, Delete)" },
  { id: "security", title: "8. Storage & Cryptographic Protection" },
  { id: "contact", title: "9. Contact Information" },
] as const;

export const TERMS_SECTIONS = [
  { id: "acceptance", title: "1. Acceptance & Authority" },
  { id: "authorized-use", title: "2. Authorized Workforce Data Usage" },
  { id: "decision-support", title: "3. Decision Support Disclaimer" },
  { id: "tenant-responsibilities", title: "4. Institutional Responsibilities" },
  { id: "privacy-suppression", title: "5. Suppression & Anti-Reidentification" },
  { id: "account-termination", title: "6. Deletion, Retention & Cooling-Off" },
  { id: "jurisdiction", title: "7. Applicable Law & Dispute Resolution" },
] as const;

export const CONSENT_TEXT_VERSION = "1.0";

export const CONSENT_STATEMENTS = {
  AUTHORITY: "I confirm I have the authority to upload this workforce data on behalf of " + PRIVACY_PLACEHOLDERS.INSTITUTION_NAME + ".",
  DEIDENTIFICATION: "I confirm this data contains only work-related attributes and has been pseudonymised/anonymised as appropriate.",
} as const;

