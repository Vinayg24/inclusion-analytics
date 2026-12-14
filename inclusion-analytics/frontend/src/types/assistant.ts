/**
 * TypeScript types for Natural-Language Assistant UI and API responses.
 */

export interface AssistantCitation {
  title: string;
  metric: string;
  dimension?: string;
  url: string;
}

export interface AssistantToolCall {
  tool_name: string;
  arguments: Record<string, any>;
}

export interface AssistantAskResponse {
  answer: string;
  status: "ok" | "abstained" | "provider_unavailable" | "disabled";
  grounded: boolean;
  tools_called: AssistantToolCall[];
  citations: AssistantCitation[];
  disclaimer: string;
  conversation_id: string;
}

export interface AssistantSuggestionsResponse {
  suggestions: string[];
  dataset_id?: string;
  as_of_date?: string;
}

export interface AssistantMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  status?: "ok" | "abstained" | "provider_unavailable" | "disabled" | "loading";
  grounded?: boolean;
  tools_called?: AssistantToolCall[];
  citations?: AssistantCitation[];
  disclaimer?: string;
  timestamp: string;
}
