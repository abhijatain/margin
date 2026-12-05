/**
 * Asks the backend whether it's healthy (GET /api/health).
 *
 * Hand-written for now because it's the only call. From v0.2 API calls come from a
 * client generated from the backend's OpenAPI schema (lib/api/), and this moves there.
 *
 * Never throws: the status page must render even when the API is down.
 */
import "server-only";

/** Three different situations, each needing a different message on the page. */
export type Health =
  /** API answered 200: the API and everything it depends on is up. */
  | { state: "ok"; version: string }
  /** API answered 503: the API runs but a dependency (e.g. the database) is down. */
  | { state: "degraded"; version: string; checks: Record<string, string> }
  /** No usable answer: API down, wrong URL, timeout or an unexpected reply. */
  | { state: "unreachable"; reason: string };

/** Shape of the backend's HealthResponse (backend/app/core/health.py). */
type HealthBody = { status: string; version: string; checks?: Record<string, string> };

export const HEALTH_TIMEOUT_MS = 3000;

export async function getHealth(
  apiUrl: string,
  // Injected so tests can pass a fake fetch instead of patching the global one.
  fetchImpl: typeof fetch = fetch,
  timeoutMs: number = HEALTH_TIMEOUT_MS,
): Promise<Health> {
  let response: Response;
  try {
    response = await fetchImpl(`${apiUrl}/api/health`, {
      cache: "no-store", // always ask the API; never serve a cached answer
      signal: AbortSignal.timeout(timeoutMs), // don't hang the page if the API hangs
      headers: { accept: "application/json" },
    });
  } catch (error) {
    // Check the name, not the class: DOMException differs between runtimes.
    const timedOut = error instanceof Error && error.name === "TimeoutError";
    return {
      state: "unreachable",
      reason: timedOut ? `No answer within ${timeoutMs / 1000} s` : "Could not connect to the API",
    };
  }

  if (response.status !== 200 && response.status !== 503) {
    return { state: "unreachable", reason: `Unexpected reply: HTTP ${response.status}` };
  }

  const body: unknown = await response.json().catch(() => null);
  if (!isHealthBody(body)) {
    return { state: "unreachable", reason: "The API sent a reply we didn't understand" };
  }

  return response.status === 200
    ? { state: "ok", version: body.version }
    : { state: "degraded", version: body.version, checks: body.checks ?? {} };
}

/** Checks the JSON really has the fields we use, instead of trusting a type cast. */
function isHealthBody(value: unknown): value is HealthBody {
  if (typeof value !== "object" || value === null) return false;
  const v = value as Record<string, unknown>;
  return (
    typeof v.status === "string" &&
    typeof v.version === "string" &&
    (v.checks === undefined || (typeof v.checks === "object" && v.checks !== null))
  );
}
