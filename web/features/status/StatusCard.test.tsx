import { render, screen, within } from "@testing-library/react";

import { StatusCard } from "./StatusCard";

const checkedAt = new Date("2026-12-05T10:00:00Z");

describe("StatusCard", () => {
  it("says everything works when ok", () => {
    render(<StatusCard health={{ state: "ok", version: "abc123" }} checkedAt={checkedAt} />);

    expect(screen.getByText("Working")).toBeInTheDocument();
    expect(screen.getByText("abc123")).toBeInTheDocument();
    expect(screen.queryByRole("list", { name: "Dependency checks" })).not.toBeInTheDocument();
    expect(screen.getByText(/./, { selector: "time" })).toHaveAttribute(
      "datetime",
      "2026-12-05T10:00:00.000Z",
    );
  });

  it("lists each dependency check when degraded", () => {
    render(
      <StatusCard
        health={{ state: "degraded", version: "v1", checks: { database: "failing", gcs: "ok" } }}
        checkedAt={checkedAt}
      />,
    );

    expect(screen.getByText("Partly working")).toBeInTheDocument();
    const checks = within(screen.getByRole("list", { name: "Dependency checks" }));
    expect(checks.getByText("database")).toBeInTheDocument();
    expect(checks.getByText("failing")).toHaveClass("bg-warning");
    expect(checks.getByText("ok")).toHaveClass("bg-good");
  });

  it("hides the checks list when degraded without checks", () => {
    render(
      <StatusCard
        health={{ state: "degraded", version: "v1", checks: {} }}
        checkedAt={checkedAt}
      />,
    );
    expect(screen.queryByRole("list", { name: "Dependency checks" })).not.toBeInTheDocument();
  });

  it("explains why when unreachable and shows no version", () => {
    render(
      <StatusCard
        health={{ state: "unreachable", reason: "Could not connect to the API" }}
        checkedAt={checkedAt}
      />,
    );

    expect(screen.getByText("Not reachable")).toBeInTheDocument();
    expect(
      screen.getByText("Could not connect to the API. Is the backend running?"),
    ).toBeInTheDocument();
    expect(screen.queryByText("Version")).not.toBeInTheDocument();
  });
});
