import * as React from "react";
import { Button } from "@/components/ui/button";
import { AlertTriangle, CheckCircle2, X } from "lucide-react";
import { cn } from "@/lib/utils";

export interface ConfirmationModalProps {
  isOpen: boolean;
  actionType: "acknowledge" | "resolve";
  alertTitle: string;
  onConfirm: (note: string) => Promise<void>;
  onClose: () => void;
  isLoading?: boolean;
}

export function ConfirmationModal({
  isOpen,
  actionType,
  alertTitle,
  onConfirm,
  onClose,
  isLoading = false,
}: ConfirmationModalProps) {
  const [note, setNote] = React.useState("");
  const modalRef = React.useRef<HTMLDivElement>(null);
  const textareaRef = React.useRef<HTMLTextAreaElement>(null);
  const previouslyFocusedElement = React.useRef<HTMLElement | null>(null);

  React.useEffect(() => {
    if (isOpen) {
      previouslyFocusedElement.current = document.activeElement as HTMLElement;
      // Focus textarea on open
      setTimeout(() => textareaRef.current?.focus(), 50);

      // Handle ESC key
      const handleKeyDown = (e: KeyboardEvent) => {
        if (e.key === "Escape") {
          onClose();
        }
      };
      window.addEventListener("keydown", handleKeyDown);
      return () => {
        window.removeEventListener("keydown", handleKeyDown);
      };
    } else if (previouslyFocusedElement.current) {
      previouslyFocusedElement.current.focus();
    }
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const isAcknowledge = actionType === "acknowledge";
  const titleText = isAcknowledge ? "Acknowledge Alert" : "Resolve Alert";
  const consequenceText = isAcknowledge
    ? "Acknowledging this alert records that institutional leadership is actively investigating the disparity and planning appropriate remediation."
    : "Resolving this alert records that corrective intervention has concluded or the disparity has been cleared in recent reporting.";

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await onConfirm(note);
    setNote("");
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-modal-title"
      className="backdrop-blur-xs animate-in fade-in fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 transition-opacity duration-150"
    >
      <div
        ref={modalRef}
        className="animate-in zoom-in-95 relative w-full max-w-lg space-y-5 rounded-2xl border border-border bg-surface p-6 shadow-xl duration-150 motion-reduce:animate-none"
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div
              className={cn(
                "flex h-10 w-10 shrink-0 items-center justify-center rounded-xl",
                isAcknowledge
                  ? "bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300"
                  : "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300"
              )}
            >
              {isAcknowledge ? (
                <AlertTriangle className="h-5 w-5" aria-hidden="true" />
              ) : (
                <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
              )}
            </div>
            <div>
              <h3 id="confirm-modal-title" className="text-lg font-bold text-text-main">
                {titleText}
              </h3>
              <p className="mt-0.5 max-w-sm truncate text-xs text-text-muted">{alertTitle}</p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close confirmation dialog"
            className="focus-visible:ring-focus-ring flex h-9 w-9 items-center justify-center rounded-lg text-text-muted hover:bg-canvas hover:text-text-main focus-visible:outline-none focus-visible:ring-2"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        {/* Consequence Description */}
        <div className="rounded-xl border border-border bg-canvas p-3.5 text-xs leading-relaxed text-text-muted">
          <strong className="font-semibold text-text-main">Administrative Consequence: </strong>
          {consequenceText}
        </div>

        {/* Optional Note Form */}
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label
              htmlFor="modal-note-input"
              className="block text-xs font-semibold text-text-main"
            >
              Administrative Note <span className="font-normal text-text-muted">(Optional)</span>
            </label>
            <textarea
              id="modal-note-input"
              ref={textareaRef}
              rows={3}
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder={
                isAcknowledge
                  ? "e.g. Discussed with Department Dean; salary review committee convening next week."
                  : "e.g. Structural pay realignment applied across level band in Q4."
              }
              className="focus-visible:ring-focus-ring w-full rounded-lg border border-border bg-surface px-3 py-2 text-sm text-text-main placeholder:text-text-muted focus-visible:outline-none focus-visible:ring-2"
            />
          </div>

          {/* Action Buttons */}
          <div className="flex items-center justify-end gap-3 pt-2">
            <Button
              type="button"
              variant="outline"
              onClick={onClose}
              disabled={isLoading}
              className="min-h-[44px]"
            >
              Cancel
            </Button>
            <Button
              type="submit"
              variant={isAcknowledge ? "primary" : "pill-blue"}
              isLoading={isLoading}
              className="min-h-[44px]"
            >
              {isAcknowledge ? "Confirm Acknowledgment" : "Confirm Resolution"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
