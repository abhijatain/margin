/**
 * Settings for code that runs on the server (pages, server actions).
 *
 * Read from environment variables at request time, not build time, so one Docker
 * image works in every environment. Never put secrets in NEXT_PUBLIC_* variables:
 * those are copied into the JavaScript sent to browsers.
 */
import "server-only"; // build fails if a browser component imports this file

export type ServerConfig = {
  /** Base URL of the backend API as seen from the web server, e.g. http://api:8000 in Docker. */
  apiUrl: string;
};

const DEFAULT_API_URL = "http://localhost:8000";

type Env = Record<string, string | undefined>;

export function serverConfig(env: Env = process.env): ServerConfig {
  const raw = env.MARGIN_API_URL ?? DEFAULT_API_URL;
  return { apiUrl: parseHttpUrl("MARGIN_API_URL", raw) };
}

/** Fails fast with a clear message instead of a confusing fetch error later. */
function parseHttpUrl(name: string, value: string): string {
  let url: URL;
  try {
    url = new URL(value);
  } catch {
    throw new Error(`${name} is not a valid URL: "${value}"`);
  }
  if (url.protocol !== "http:" && url.protocol !== "https:") {
    throw new Error(`${name} must start with http:// or https://, got "${value}"`);
  }
  // Drop a trailing slash so callers can always write `${apiUrl}/api/...`.
  return url.toString().replace(/\/$/, "");
}
