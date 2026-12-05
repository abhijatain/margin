import { render, screen } from "@testing-library/react";

import { Button, buttonClasses } from "./Button";
import { Card } from "./Card";
import { Pill } from "./Pill";

describe("Button", () => {
  it("is type=button by default so it never submits a form by accident", () => {
    render(<Button>Save</Button>);
    expect(screen.getByRole("button", { name: "Save" })).toHaveAttribute("type", "button");
  });

  it("can still be a submit button", () => {
    render(<Button type="submit">Send</Button>);
    expect(screen.getByRole("button", { name: "Send" })).toHaveAttribute("type", "submit");
  });

  it("uses the primary colour for primary and a border for secondary", () => {
    expect(buttonClasses()).toContain("bg-primary");
    expect(buttonClasses({ variant: "secondary", className: "mt-4" })).toMatch(/border.*mt-4/);
  });
});

describe("Card", () => {
  it("renders its children and extra classes", () => {
    render(<Card className="extra">Hello</Card>);
    expect(screen.getByText("Hello")).toHaveClass("bg-surface", "extra");
  });
});

describe("Pill", () => {
  it.each([
    ["good", "bg-good"],
    ["warning", "bg-warning"],
    ["accent", "bg-primary-soft"],
    ["info", "bg-info"],
    ["neutral", "bg-neutral"],
  ] as const)("tone %s uses %s", (tone, cls) => {
    render(<Pill tone={tone}>Label</Pill>);
    expect(screen.getByText("Label")).toHaveClass(cls);
  });
});
