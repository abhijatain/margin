// Unit and component tests. Run: pnpm test (once) or pnpm test:watch.
import path from "node:path";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(import.meta.dirname),
      // "server-only" throws if imported outside a React Server Component build.
      // Tests run outside Next, so swap it for an empty module.
      "server-only": path.resolve(import.meta.dirname, "test/empty.ts"),
    },
  },
  test: {
    environment: "jsdom", // a fake browser DOM for component tests
    globals: true, // describe/it/expect without importing them
    setupFiles: ["./test/setup.ts"],
    include: ["**/*.test.{ts,tsx}"],
    exclude: ["node_modules/**", ".next/**"],
    coverage: {
      provider: "v8",
      // Pages in app/ are thin and covered by `next build`; logic lives in lib/, features/, components/.
      include: ["lib/**/*.{ts,tsx}", "features/**/*.{ts,tsx}", "components/**/*.{ts,tsx}"],
      exclude: ["**/*.test.{ts,tsx}"],
      thresholds: { lines: 80, branches: 80, functions: 80, statements: 80 },
    },
  },
});
