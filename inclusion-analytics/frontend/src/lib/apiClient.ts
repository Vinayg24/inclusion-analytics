/**
 * Typed API Client with httpOnly cookie-based credentials and session lifecycle management.
 * Note: Tokens are stored exclusively in httpOnly cookies, never in localStorage.
 */
import { ApiError } from "@/types/api";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface RequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  params?: Record<string, string | number | boolean | undefined>;
  timeoutMs?: number;
}

export async function apiClient<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
  const { body, params, timeoutMs = 30000, headers: customHeaders = {}, ...customConfig } = options;

  let url: string;
  if (endpoint.startsWith("http")) {
    url = endpoint;
  } else if (endpoint.startsWith("/api/")) {
    // Next.js Route Handlers (BFF) are served from the frontend application origin
    if (typeof window !== "undefined") {
      url = endpoint;
    } else {
      const frontendOrigin =
        process.env.NEXTAUTH_URL ||
        (process.env.VERCEL_URL ? `https://${process.env.VERCEL_URL}` : "http://localhost:3000");
      url = `${frontendOrigin}${endpoint}`;
    }
  } else {
    url = `${BASE_URL}${endpoint.startsWith("/") ? endpoint : `/${endpoint}`}`;
  }

  if (params) {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined) searchParams.append(key, String(val));
    });
    const qs = searchParams.toString();
    if (qs) url += `${url.includes("?") ? "&" : "?"}${qs}`;
  }

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  const isFormData = typeof FormData !== "undefined" && body instanceof FormData;

  const headers: Record<string, string> = {
    ...(customHeaders as Record<string, string>),
  };

  // Propagate correlation identifier (frontend -> backend -> background jobs)
  if (!headers["X-Request-ID"]) {
    const randomHex = Math.random().toString(16).substring(2, 14);
    headers["X-Request-ID"] = `req_fe_${Date.now()}_${randomHex}`;
  }

  if (!isFormData && body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  try {
    const response = await fetch(url, {
      ...customConfig,
      headers,
      credentials: "include", // Ensures httpOnly cookies are passed automatically
      body: isFormData ? (body as FormData) : body ? JSON.stringify(body) : undefined,
      signal: customConfig.signal || controller.signal,
    });

    clearTimeout(timeoutId);

    // ── Handle Session Expiration (401) ──
    if (
      response.status === 401 &&
      typeof window !== "undefined" &&
      !window.location.pathname.startsWith("/login")
    ) {
      const returnUrl = encodeURIComponent(window.location.pathname + window.location.search);
      window.location.href = `/login?expired=true&next=${returnUrl}`;
      throw new ApiError(401, "SESSION_EXPIRED", "Your session expired, please sign in again");
    }

    const contentType = response.headers.get("content-type");
    const isJson = contentType && contentType.includes("application/json");
    const data = isJson ? await response.json() : await response.text();

    if (!response.ok) {
      const errObj = isJson && data?.error ? data.error : null;
      const code = errObj?.code || `HTTP_${response.status}`;
      const message =
        errObj?.message || (typeof data === "string" ? data : data?.detail || "An error occurred");
      const details = errObj?.details || data?.detail;

      throw new ApiError(response.status, code, message, details);
    }

    return data as T;
  } catch (err: unknown) {
    clearTimeout(timeoutId);

    if (err instanceof ApiError) {
      throw err;
    }

    if (err instanceof Error && err.name === "AbortError") {
      throw new ApiError(408, "TIMEOUT", "Request timed out, please try again");
    }

    const message = err instanceof Error ? err.message : "Network error, please check connection";
    throw new ApiError(0, "NETWORK_ERROR", message);
  }
}
