import { cn } from "./cn";

it("joins classes and skips empty values", () => {
  expect(cn("a", false, "b", undefined, null, "")).toBe("a b");
});
