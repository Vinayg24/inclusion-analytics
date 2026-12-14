"use client";

import * as React from "react";
import Link from "next/link";
import { ShieldAlert, ShieldCheck, ExternalLink, Lock } from "lucide-react";
import { Modal } from "@/components/ui/modal";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Alert } from "@/components/ui/alert";
import { addToast } from "@/components/feedback/toast";
import { PRIVACY_PLACEHOLDERS, CONSENT_TEXT_VERSION } from "@/lib/privacy-constants";

export interface ConsentModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConsentGranted: () => void;
}

export function ConsentModal({ isOpen, onClose, onConsentGranted }: ConsentModalProps) {
  const [authorityChecked, setAuthorityChecked] = React.useState(false);
  const [deidChecked, setDeidChecked] = React.useState(false);
  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);

  const canSubmit = authorityChecked && deidChecked && !isSubmitting;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!canSubmit) return;

    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      const res = await fetch("/api/privacy/consent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          version: CONSENT_TEXT_VERSION,
          authority_confirmed: authorityChecked,
          deidentification_confirmed: deidChecked,
        }),
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(
          errorData?.detail?.message ||
            errorData?.message ||
            "Failed to record consent. Please try again."
        );
      }

      addToast({
        type: "success",
        title: "Consent Recorded",
        message: "Institutional authority and pseudonymisation notice acknowledged.",
      });

      onConsentGranted();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "An unexpected error occurred.";
      setErrorMessage(msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Institutional Data Authority & Notice"
      description="Verification is required prior to uploading workforce demographic and performance records."
      className="max-w-xl"
    >
      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="flex items-start gap-3 rounded-lg border border-border bg-canvas-subtle p-4">
          <Lock className="h-5 w-5 text-primary shrink-0 mt-0.5" />
          <div className="text-sm text-foreground-muted space-y-1">
            <p className="font-semibold text-foreground">
              Organization Data Governance Notice (Version {CONSENT_TEXT_VERSION})
            </p>
            <p>
              In accordance with institutional privacy governance, uploading workforce records requires
              verified operational authority. All demographic cohorts smaller than 5 individuals are
              systematically suppressed to protect individual confidentiality.
            </p>
          </div>
        </div>

        {errorMessage && (
          <Alert variant="danger" title="Consent Verification Failed">
            {errorMessage}
          </Alert>
        )}

        <div className="space-y-4 rounded-lg border border-border-input bg-surface p-4">
          <Checkbox
            id="consent-authority"
            checked={authorityChecked}
            onChange={(e) => setAuthorityChecked(e.target.checked)}
            label={
              <span className="font-medium text-foreground">
                Authority & Lawful Purpose{" "}
                <span className="text-danger" aria-hidden="true">
                  *
                </span>
              </span>
            }
            description={`I confirm I have the documented institutional authority and lawful basis to upload this workforce data on behalf of ${PRIVACY_PLACEHOLDERS.INSTITUTION_NAME}.`}
          />

          <div className="border-t border-border pt-4">
            <Checkbox
              id="consent-deidentification"
              checked={deidChecked}
              onChange={(e) => setDeidChecked(e.target.checked)}
              label={
                <span className="font-medium text-foreground">
                  Pseudonymisation & De-identification{" "}
                  <span className="text-danger" aria-hidden="true">
                    *
                  </span>
                </span>
              }
              description="I confirm that this dataset has been prepared in accordance with institutional data policies and contains only pseudonymised identifiers. (Note: pseudonymised data is NOT anonymous and remains subject to organizational access controls)."
            />
          </div>
        </div>

        <div className="text-xs text-foreground-muted flex items-center justify-between">
          <span>Both statements are strictly required before ingestion.</span>
          <div className="flex gap-3">
            <Link
              href="/privacy"
              target="_blank"
              className="inline-flex items-center gap-1 text-primary hover:underline font-medium"
            >
              Privacy Policy <ExternalLink className="h-3 w-3" />
            </Link>
            <Link
              href="/terms"
              target="_blank"
              className="inline-flex items-center gap-1 text-primary hover:underline font-medium"
            >
              Terms of Use <ExternalLink className="h-3 w-3" />
            </Link>
          </div>
        </div>

        <div className="flex justify-end gap-3 pt-2">
          <Button type="button" variant="ghost" onClick={onClose} disabled={isSubmitting}>
            Cancel
          </Button>
          <Button
            type="submit"
            variant="primary"
            disabled={!canSubmit}
            loading={isSubmitting}
            icon={<ShieldCheck className="h-4 w-4" />}
          >
            Confirm & Proceed to Upload
          </Button>
        </div>
      </form>
    </Modal>
  );
}

