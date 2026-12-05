// @vitest-environment node
// Server-side code: test it in Node, not in the fake browser.
import { getHealth } from "./get-health";

const API = "http://api.test";

/** A fake fetch that returns one prepared response and records the call. */
function fakeFetch(response: Response | Error) {
  return vi.fn<typeof fetch>(() =>
    response instanceof Error ? Promise.reject(response) : Promise.resolve(response),
  );
}

const json = (body: unknown, status: number) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

describe("getHealth", () => {
  it("is ok when the API answers 200", async () => {
    const fetch = fakeFetch(json({ status: "ok", version: "abc123", checks: {} }, 200));

    await expect(getHealth(API, fetch)).resolves.toEqual({ state: "ok", version: "abc123" });

    // Calls the right URL and never uses a cached answer.
    const [url, init] = fetch.mock.calls[0]!;
    expect(url).toBe("http://api.test/api/health");
    expect(init?.cache).toBe("no-store");
    expect(init?.signal).toBeInstanceOf(AbortSignal);
  });

  it("is degraded with the failing checks when the API answers 503", async () => {
    const body = { status: "unavailable", version: "abc123", checks: { database: "failing" } };

    await expect(getHealth(API, fakeFetch(json(body, 503)))).resolves.toEqual({
      state: "degraded",
      version: "abc123",
      checks: { database: "failing" },
    });
  });

  it("treats a 503 without checks as degraded with no checks", async () => {
    const result = await getHealth(API, fakeFetch(json({ status: "x", version: "v" }, 503)));
    expect(result).toEqual({ state: "degraded", version: "v", checks: {} });
  });

  it("is unreachable when the connection fails", async () => {
    const result = await getHealth(API, fakeFetch(new TypeError("fetch failed")));
    expect(result).toEqual({ state: "unreachable", reason: "Could not connect to the API" });
  });

  it("is unreachable with a clear reason on timeout", async () => {
    const timeout = new DOMException("The operation timed out.", "TimeoutError");
    const result = await getHealth(API, fakeFetch(timeout), 2000);
    expect(result).toEqual({ state: "unreachable", reason: "No answer within 2 s" });
  });

  it("really aborts a request that hangs", async () => {
    // A fetch that never answers unless aborted, like a stuck server.
    const hanging = vi.fn<typeof fetch>(
      (_url, init) =>
        new Promise((_resolve, reject) => {
          init?.signal?.addEventListener("abort", () => reject(init.signal?.reason));
        }),
    );
    const result = await getHealth(API, hanging, 10);
    expect(result).toEqual({ state: "unreachable", reason: "No answer within 0.01 s" });
  });

  it.each([404, 500, 502])("is unreachable on unexpected HTTP %i", async (status) => {
    const result = await getHealth(API, fakeFetch(new Response("nope", { status })));
    expect(result).toEqual({ state: "unreachable", reason: `Unexpected reply: HTTP ${status}` });
  });

  it.each([
    ["not JSON", new Response("<html>proxy error</html>", { status: 200 })],
    ["wrong shape", json({ ok: true }, 200)],
    ["null", json(null, 200)],
    ["checks not an object", json({ status: "ok", version: "v", checks: "x" }, 503)],
  ])("is unreachable when the body is %s", async (_label, response) => {
    const result = await getHealth(API, fakeFetch(response));
    expect(result).toEqual({
      state: "unreachable",
      reason: "The API sent a reply we didn't understand",
    });
  });
});
