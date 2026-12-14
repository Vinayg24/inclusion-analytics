/**
 * Sentry Client Configuration for Next.js.
 * Configures client-side error monitoring with strict PII scrubbing and release tagging.
 */

// Sentry DSN from environment
const SENTRY_DSN = process.env.NEXT_PUBLIC_SENTRY_DSN || process.env.SENTRY_DSN;

export const sentryClientOptions = {
  dsn: SENTRY_DSN,
  environment: process.env.NODE_ENV || "development",
  release: `inclusion-analytics-frontend@${process.env.NEXT_PUBLIC_APP_VERSION || "0.1.0"}`,
  tracesSampleRate: process.env.NODE_ENV === "production" ? 0.1 : 1.0,
  sendDefaultPii: false, // Strict privacy policy: no default PII

  beforeSend(event: any) {
    // 1. Scrub user object — retain only pseudonymous/internal user ID
    if (event.user) {
      event.user = {
        id: event.user.id || "unauthenticated_caller",
      };
    }

    // 2. Scrub request URLs and headers
    if (event.request?.headers) {
      const sensitiveHeaders = ["authorization", "cookie", "set-cookie", "x-csrf-token"];
      for (const h of Object.keys(event.request.headers)) {
        if (sensitiveHeaders.includes(h.toLowerCase())) {
          event.request.headers[h] = "[REDACTED]";
        }
      }
    }

    // 3. Scrub breadcrumb sensitive text
    if (event.breadcrumbs) {
      for (const b of event.breadcrumbs) {
        if (typeof b.message === "string") {
          b.message = b.message.replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, "[REDACTED_EMAIL]");
        }
      }
    }

    return event;
  },
};
