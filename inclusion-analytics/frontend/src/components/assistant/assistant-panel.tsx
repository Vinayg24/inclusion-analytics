"use client";

import * as React from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Bot,
  Check,
  Copy,
  ExternalLink,
  Info,
  Loader2,
  RefreshCw,
  Send,
  ShieldAlert,
  Sparkles,
  User as UserIcon,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import {
  AssistantAskResponse,
  AssistantCitation,
  AssistantMessage,
  AssistantSuggestionsResponse,
} from "@/types/assistant";

export interface AssistantPanelProps {
  className?: string;
  initialQuestion?: string;
  compact?: boolean;
}

export function AssistantPanel({ className = "", initialQuestion = "", compact = false }: AssistantPanelProps) {
  const [messages, setMessages] = React.useState<AssistantMessage[]>([]);
  const [inputQuestion, setInputQuestion] = React.useState(initialQuestion);
  const [isLoading, setIsLoading] = React.useState(false);
  const [copiedId, setCopiedId] = React.useState<string | null>(null);
  const [suggestions, setSuggestions] = React.useState<string[]>([
    "What is our overall representation ratio by ethnicity across the institution?",
    "What is the median gender pay gap, and is the difference statistically distinguishable from parity?",
    "Are there any active critical disparity alerts in any department?",
    "How does our pay gap compare against UK statutory reference benchmarks?",
  ]);
  const [conversationId, setConversationId] = React.useState<string>("");

  const messagesEndRef = React.useRef<HTMLDivElement>(null);
  const inputRef = React.useRef<HTMLTextAreaElement>(null);

  // Load initial suggestions
  React.useEffect(() => {
    async function loadSuggestions() {
      try {
        const res = await fetch("/api/assistant/suggestions");
        if (res.ok) {
          const data: AssistantSuggestionsResponse = await res.json();
          if (data.suggestions && data.suggestions.length > 0) {
            setSuggestions(data.suggestions);
          }
        }
      } catch {
        // Fallback default suggestions are already set
      }
    }
    loadSuggestions();
  }, []);

  // Auto-scroll to bottom on new message
  React.useEffect(() => {
    if (typeof messagesEndRef.current?.scrollIntoView === "function") {
      messagesEndRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, isLoading]);

  const handleCopy = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch {
      // Ignore clipboard write failures
    }
  };

  const submitQuestion = async (query: string) => {
    const q = query.trim();
    if (!q || isLoading) return;

    const userMessage: AssistantMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: q,
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputQuestion("");
    setIsLoading(true);

    try {
      const historyPayload = messages.slice(-4).map((m) => ({
        role: m.role,
        content: m.content,
      }));

      const res = await fetch("/api/assistant/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: q,
          conversation_id: conversationId || undefined,
          history: historyPayload,
        }),
      });

      if (!res.ok) {
        if (res.status === 403) {
          setMessages((prev) => [
            ...prev,
            {
              id: `asst-${Date.now()}`,
              role: "assistant",
              content:
                "The natural-language assistant is disabled for this tenant by default to protect institutional confidentiality. An administrator can enable it in Tenant Settings.",
              status: "disabled",
              timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
            },
          ]);
          return;
        } else if (res.status === 429) {
          setMessages((prev) => [
            ...prev,
            {
              id: `asst-${Date.now()}`,
              role: "assistant",
              content: "Rate limit reached. Please wait a moment before submitting further queries.",
              status: "abstained",
              timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
            },
          ]);
          return;
        }
      }

      const data: AssistantAskResponse = await res.json();
      if (data.conversation_id) {
        setConversationId(data.conversation_id);
      }

      const assistantMsg: AssistantMessage = {
        id: `asst-${Date.now()}`,
        role: "assistant",
        content: data.answer,
        status: data.status,
        grounded: data.grounded,
        tools_called: data.tools_called,
        citations: data.citations,
        disclaimer: data.disclaimer,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      };

      setMessages((prev) => [...prev, assistantMsg]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: `asst-${Date.now()}`,
          role: "assistant",
          content:
            "The automated metric assistant is temporarily unavailable due to external service latency. The rest of your platform analytics and dashboards remain fully operational. Please consult the dashboard views directly.",
          status: "provider_unavailable",
          citations: [{ title: "Overview Dashboard", metric: "overview", url: "/dashboard" }],
          timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submitQuestion(inputQuestion);
    }
  };

  return (
    <div
      className={`flex flex-col rounded-2xl border border-border bg-surface shadow-xs transition-colors ${className}`}
      role="region"
      aria-label="Metrics Assistant Workspace"
    >
      {/* 1. Header with Safety & Transparency Badge */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/80 p-4 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary text-on-primary shadow-xs">
            <Bot className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-base font-bold text-text-main">Metrics Assistant</h2>
              <Badge variant="outline" className="border-primary/30 text-[10px] text-primary">
                Evidence-Constrained
              </Badge>
            </div>
            <p className="text-xs text-text-muted">
              Answers strictly from platform metrics data &bull; Cites sources &bull; Associative only
            </p>
          </div>
        </div>

        {/* AI Disclaimer Badge */}
        <div className="flex items-center gap-1.5 rounded-full border border-border/80 bg-canvas px-3 py-1 text-[11px] font-medium text-text-muted">
          <Info className="h-3.5 w-3.5 text-primary shrink-0" aria-hidden="true" />
          <span>AI-generated &bull; Verify against dashboard</span>
        </div>
      </div>

      {/* 2. Messages & Conversation History Area */}
      <div
        className="flex-1 space-y-4 overflow-y-auto p-4 sm:p-6 min-h-[340px] max-h-[620px]"
        aria-live="polite"
        aria-atomic="false"
      >
        {messages.length === 0 ? (
          /* Empty State with Suggested Queries */
          <div className="my-auto flex flex-col items-center justify-center py-8 text-center space-y-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary-soft text-primary">
              <Sparkles className="h-6 w-6" aria-hidden="true" />
            </div>
            <div className="max-w-md space-y-1">
              <h3 className="text-sm font-bold text-text-main">Ask questions about your metrics</h3>
              <p className="text-xs text-text-muted leading-relaxed">
                The assistant calls the exact same privacy-protected services as your dashboard. It answers only
                from verified platform numbers and abstains when data is hidden.
              </p>
            </div>

            {/* Suggested Question Chips */}
            <div className="w-full max-w-lg pt-2 text-left space-y-2">
              <span className="text-[11px] font-bold uppercase tracking-wider text-text-muted px-1">
                Suggested Questions
              </span>
              <div className="flex flex-col gap-2">
                {suggestions.map((suggestion, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => submitQuestion(suggestion)}
                    className="flex items-center justify-between rounded-xl border border-border bg-canvas/60 px-3.5 py-2.5 text-xs text-text-main transition-all hover:border-primary/40 hover:bg-primary-soft/40 hover:text-primary text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  >
                    <span>{suggestion}</span>
                    <Sparkles className="h-3.5 w-3.5 text-primary/70 shrink-0 ml-2" aria-hidden="true" />
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : (
          /* Conversation Thread */
          messages.map((msg) => {
            const isUser = msg.role === "user";
            const isAbstained = msg.status === "abstained";
            const isUnavailable = msg.status === "provider_unavailable";
            const isDisabled = msg.status === "disabled";

            return (
              <div
                key={msg.id}
                className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}
              >
                {!isUser && (
                  <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-primary-soft text-primary mt-1">
                    <Bot className="h-4 w-4" aria-hidden="true" />
                  </div>
                )}

                <div
                  className={`max-w-[85%] rounded-2xl p-4 text-xs leading-relaxed transition-all shadow-2xs ${
                    isUser
                      ? "bg-primary text-on-primary rounded-br-xs"
                      : isUnavailable || isDisabled
                      ? "border border-warning/40 bg-warning-soft/30 text-text-main rounded-bl-xs"
                      : isAbstained
                      ? "border border-border/80 bg-canvas text-text-main rounded-bl-xs"
                      : "border border-border/80 bg-surface text-text-main rounded-bl-xs"
                  }`}
                >
                  {/* Status Banner for Special States */}
                  {isUnavailable && (
                    <div className="mb-2 flex items-center gap-1.5 text-warning font-semibold">
                      <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
                      <span>Provider Outage Fallback</span>
                    </div>
                  )}

                  {isDisabled && (
                    <div className="mb-2 flex items-center gap-1.5 text-warning font-semibold">
                      <ShieldAlert className="h-4 w-4 shrink-0" aria-hidden="true" />
                      <span>Assistant Feature Disabled</span>
                    </div>
                  )}

                  {isAbstained && !isDisabled && !isUnavailable && (
                    <div className="mb-2 flex items-center gap-1.5 text-text-muted font-semibold">
                      <Info className="h-3.5 w-3.5 text-primary shrink-0" aria-hidden="true" />
                      <span>Data Boundary Notice</span>
                    </div>
                  )}

                  {/* Message Content (Rendered safely without HTML injection) */}
                  <div className="whitespace-pre-wrap">{msg.content}</div>

                  {/* Deep-Link Citation Chips */}
                  {msg.citations && msg.citations.length > 0 && (
                    <div className="mt-3.5 pt-3 border-t border-border/60 space-y-1.5">
                      <span className="text-[10px] font-bold uppercase tracking-wider text-text-muted">
                        Verified Sources & Deep Links:
                      </span>
                      <div className="flex flex-wrap gap-1.5">
                        {msg.citations.map((cite, cIdx) => (
                          <Link
                            key={cIdx}
                            href={cite.url}
                            className="inline-flex items-center gap-1 rounded-md border border-border bg-canvas px-2.5 py-1 text-[11px] font-semibold text-text-main transition-colors hover:border-primary/50 hover:bg-primary-soft hover:text-primary focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
                          >
                            <span>{cite.title}</span>
                            <ExternalLink className="h-3 w-3 text-text-muted shrink-0" aria-hidden="true" />
                          </Link>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Actions & Timestamp Row */}
                  <div className="mt-2.5 flex items-center justify-between text-[10px] text-text-muted pt-1">
                    <span>{msg.timestamp}</span>
                    {!isUser && (
                      <button
                        type="button"
                        onClick={() => handleCopy(msg.id, msg.content)}
                        className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-text-muted hover:text-text-main hover:bg-canvas transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
                        aria-label="Copy answer to clipboard"
                      >
                        {copiedId === msg.id ? (
                          <>
                            <Check className="h-3 w-3 text-success" />
                            <span className="text-success font-semibold">Copied</span>
                          </>
                        ) : (
                          <>
                            <Copy className="h-3 w-3" />
                            <span>Copy answer</span>
                          </>
                        )}
                      </button>
                    )}
                  </div>
                </div>

                {isUser && (
                  <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-primary text-on-primary mt-1">
                    <UserIcon className="h-4 w-4" aria-hidden="true" />
                  </div>
                )}
              </div>
            );
          })
        )}

        {/* Loading Skeleton */}
        {isLoading && (
          <div className="flex gap-3 justify-start">
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-primary-soft text-primary mt-1">
              <Bot className="h-4 w-4" aria-hidden="true" />
            </div>
            <div className="max-w-[75%] rounded-2xl rounded-bl-xs border border-border bg-surface p-4 space-y-2.5 shadow-2xs">
              <div className="flex items-center gap-2 text-xs text-text-muted">
                <Loader2 className="h-3.5 w-3.5 animate-spin text-primary" />
                <span>Retrieving verified metrics & validating grounding...</span>
              </div>
              <Skeleton className="h-3.5 w-64" />
              <Skeleton className="h-3.5 w-48" />
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* 3. Input & Submission Form */}
      <div className="border-t border-border/80 bg-canvas/40 p-3 sm:p-4 rounded-b-2xl">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            submitQuestion(inputQuestion);
          }}
          className="flex flex-col gap-2"
        >
          <div className="relative flex items-center">
            <textarea
              ref={inputRef}
              rows={2}
              value={inputQuestion}
              onChange={(e) => setInputQuestion(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question about platform metrics (e.g. representation, pay gap, alerts)..."
              disabled={isLoading}
              className="w-full resize-none rounded-xl border border-border bg-surface p-3 pr-12 text-xs text-text-main placeholder:text-text-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary disabled:opacity-50"
              aria-label="Ask a question about platform metrics"
            />
            <Button
              type="submit"
              size="sm"
              disabled={!inputQuestion.trim() || isLoading}
              className="absolute right-2.5 bottom-2.5 h-8 w-8 rounded-lg p-0"
              aria-label="Send message"
            >
              <Send className="h-4 w-4" />
            </Button>
          </div>

          <div className="flex flex-wrap items-center justify-between text-[11px] text-text-muted px-1">
            <span>
              Press <kbd className="rounded border border-border bg-canvas px-1 py-0.5 text-[10px] font-mono">Enter</kbd> to send, <kbd className="rounded border border-border bg-canvas px-1 py-0.5 text-[10px] font-mono">Shift+Enter</kbd> for newline
            </span>
            <span>Grounding: 100% platform tools</span>
          </div>
        </form>
      </div>
    </div>
  );
}
