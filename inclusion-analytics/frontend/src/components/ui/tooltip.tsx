"use client";

import * as React from "react";
import { HelpCircle } from "lucide-react";
import { cn } from "@/lib/utils";

export interface TooltipProps {
  content: React.ReactNode;
  children: React.ReactElement;
  side?: "top" | "bottom" | "left" | "right";
  className?: string;
}

export function Tooltip({ content, children, side = "top", className }: TooltipProps) {
  const [isVisible, setIsVisible] = React.useState(false);
  const tooltipId = React.useId();
  const containerRef = React.useRef<HTMLDivElement>(null);

  const handleOpen = () => setIsVisible(true);
  const handleClose = () => setIsVisible(false);
  const handleToggle = () => setIsVisible((prev) => !prev);

  // Close on outside tap for touch devices
  React.useEffect(() => {
    if (!isVisible) return;
    function handleOutsideClick(e: MouseEvent | TouchEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setIsVisible(false);
      }
    }
    document.addEventListener("mousedown", handleOutsideClick);
    document.addEventListener("touchend", handleOutsideClick);
    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
      document.removeEventListener("touchend", handleOutsideClick);
    };
  }, [isVisible]);

  // Position classes
  const positionClasses = {
    top: "bottom-full left-1/2 -translate-x-1/2 mb-2",
    bottom: "top-full left-1/2 -translate-x-1/2 mt-2",
    left: "right-full top-1/2 -translate-y-1/2 mr-2",
    right: "left-full top-1/2 -translate-y-1/2 ml-2",
  }[side];

  // Clone child with accessible attributes and hover/focus/tap listeners
  const trigger = React.cloneElement(children, {
    "aria-describedby": isVisible ? tooltipId : undefined,
    onMouseEnter: (e: React.MouseEvent) => {
      children.props.onMouseEnter?.(e);
      handleOpen();
    },
    onMouseLeave: (e: React.MouseEvent) => {
      children.props.onMouseLeave?.(e);
      handleClose();
    },
    onFocus: (e: React.FocusEvent) => {
      children.props.onFocus?.(e);
      handleOpen();
    },
    onBlur: (e: React.FocusEvent) => {
      children.props.onBlur?.(e);
      handleClose();
    },
    onClick: (e: React.MouseEvent) => {
      children.props.onClick?.(e);
      handleToggle();
    },
    onKeyDown: (e: React.KeyboardEvent) => {
      children.props.onKeyDown?.(e);
      if (e.key === "Escape") handleClose();
    },
  });

  return (
    <div ref={containerRef} className="relative inline-flex items-center justify-center">
      {trigger}
      {isVisible && (
        <div
          id={tooltipId}
          role="tooltip"
          className={cn(
            "animate-in fade-in zoom-in-95 pointer-events-none absolute z-50 max-w-xs rounded-lg bg-[#07518A] px-3 py-1.5 text-left text-xs font-normal leading-relaxed text-[#FFF0D5] shadow-lg duration-150 dark:border dark:border-[#234970] dark:bg-[#1A3654] dark:text-[#EAF1F7] sm:max-w-sm",
            positionClasses,
            className
          )}
        >
          {content}
        </div>
      )}
    </div>
  );
}

export interface TermTooltipProps {
  /** The plain language text or label to display */
  term: React.ReactNode;
  /** The educational explanation / technical definition */
  definition: React.ReactNode;
  /** Whether to show a subtle info icon next to the term */
  showIcon?: boolean;
  className?: string;
}

/**
 * Accessible TermTooltip for non-technical users
 * Underlines technical terms with a clean dotted line and enables hover/focus/tap explanations.
 */
export function TermTooltip({ term, definition, showIcon = false, className }: TermTooltipProps) {
  return (
    <Tooltip content={definition} side="top">
      <button
        type="button"
        className={cn(
          "border-text-muted/60 rounded-xs inline-flex cursor-help items-center gap-1 border-b border-dotted text-inherit hover:border-primary focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring",
          className
        )}
      >
        <span>{term}</span>
        {showIcon && (
          <HelpCircle className="h-3.5 w-3.5 shrink-0 text-text-muted" aria-hidden="true" />
        )}
      </button>
    </Tooltip>
  );
}
