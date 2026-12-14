/**
 * Sentry Server Configuration for Next.js.
 * Configures Node.js SSR error monitoring with strict PII scrubbing.
 */

const SENTRY_DSN = process.env.SENTRY_DSN || process.env.NEXT_PUBLIC_SENTRY_DSN;

export const sentryServerOptions = {
  dsn: SENTRY_DSN,
  environment: process.env.NODE_ENV || "development",
  release: `inclusion-analytics-frontend@${process.env.NEXT_PUBLIC_APP_VERSION || "0.1.0"}`,
  tracesSampleRate: process.env.NODE_ENV === "production" ? 0.1 : 1.0,
  sendDefaultPii: false,

  beforeSend(event: any) {
    if (event.user) {
      event.user = { id: event.user.id || "unauthenticated_caller" };
    }
    if (event.request?.headers) {
      const sensitive = ["authorization", "cookie", "set-cookie", "x-csrf-token"];
      for (const h of Object.keys(event.request.headers)) {
        if (sensitive.includes(h.toLowerCase())) {
          event.request.headers[h] = "[REDACTED]";
        }
      }
    }
    return event;
  },
};
