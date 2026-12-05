// @vitest-environment node
/**
 * Keeps lib/design/tokens.css the single source of the theme.
 *
 * Fails if any other source file hard-codes a colour or loads a font. Fix a failure
 * by adding a token in tokens.css and using its class (e.g. bg-warning), not by
 * adding an exception here.
 */
import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";

const ROOT = path.resolve(import.meta.dirname, "..");
const SCANNED_DIRS = ["app", "components", "features", "lib"];
const THEME_FILE = path.join("lib", "design", "tokens.css");

const FORBIDDEN: Array<[label: string, pattern: RegExp]> = [
  ["hex colour", /#[0-9a-fA-F]{3,8}\b/],
  ["rgb()/hsl()/oklch() colour", /\b(?:rgba?|hsla?|oklch|oklab)\(/],
  ["Tailwind arbitrary colour like bg-[#fff]", /-\[(?:#|rgb|hsl|oklch|var\(--color)/],
  ["font loaded outside the theme", /@fontsource|next\/font|font-family/],
  ["inline style (use classes)", /style=\{\{/],
];

function sourceFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const full = path.join(dir, name);
    if (statSync(full).isDirectory()) return sourceFiles(full);
    return /\.(tsx?|css)$/.test(name) && !/\.test\.tsx?$/.test(name) ? [full] : [];
  });
}

const files = SCANNED_DIRS.flatMap((d) => sourceFiles(path.join(ROOT, d)))
  .map((f) => path.relative(ROOT, f))
  .filter((f) => f !== THEME_FILE);

describe("theme lives only in lib/design/tokens.css", () => {
  it("scans the app's source files", () => {
    expect(files.length).toBeGreaterThan(5);
  });

  it.each(files)("%s hard-codes no colours or fonts", (file) => {
    const problems = readFileSync(path.join(ROOT, file), "utf8")
      .split("\n")
      .flatMap((line, i) =>
        FORBIDDEN.filter(([, re]) => re.test(line)).map(
          ([label]) => `line ${i + 1}: ${label}: ${line.trim()}`,
        ),
      );
    expect(problems).toEqual([]);
  });
});
