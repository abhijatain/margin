// ESLint flat config. Next's presets include React, hooks, accessibility (jsx-a11y),
// import rules and typescript-eslint.
import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

export default defineConfig([
  ...nextVitals,
  ...nextTs,
  {
    rules: {
      // Type-only imports are erased at build time; keeps bundles and import cycles clean.
      "@typescript-eslint/consistent-type-imports": "error",
      // Leftover console.log calls leak data into the browser console. Use console.warn/error on purpose.
      "no-console": ["error", { allow: ["warn", "error"] }],
    },
  },
  {
    // Architecture rule (docs/architecture.md section 10): shared code never reaches into features.
    // A rule that stops features importing each other is added once there are two features.
    files: ["components/**", "lib/**"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            {
              group: ["@/features/*", "**/features/*"],
              message: "components/ and lib/ must not import from features/.",
            },
          ],
        },
      ],
    },
  },
  globalIgnores([".next/**", "out/**", "coverage/**", "next-env.d.ts"]),
]);
