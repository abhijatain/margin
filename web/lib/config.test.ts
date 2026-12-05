// @vitest-environment node
// Server-side code: test it in Node, not in the fake browser.
import { serverConfig } from "./config";

describe("serverConfig", () => {
  it("defaults to the local API", () => {
    expect(serverConfig({}).apiUrl).toBe("http://localhost:8000");
  });

  it("reads MARGIN_API_URL and drops a trailing slash", () => {
    expect(serverConfig({ MARGIN_API_URL: "http://api:8000/" }).apiUrl).toBe("http://api:8000");
  });

  it("rejects something that isn't a URL", () => {
    expect(() => serverConfig({ MARGIN_API_URL: "not a url" })).toThrow(/not a valid URL/);
  });

  it("rejects non-http URLs", () => {
    expect(() => serverConfig({ MARGIN_API_URL: "ftp://api" })).toThrow(/http:\/\/ or https:\/\//);
  });
});
