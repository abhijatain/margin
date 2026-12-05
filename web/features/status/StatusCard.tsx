// Shows the result of getHealth() in plain words. Purely presentational: easy to test.
import { Card } from "@/components/Card";
import { Pill } from "@/components/Pill";

import type { Health } from "./get-health";

type Props = { health: Health; checkedAt: Date };

export function StatusCard({ health, checkedAt }: Props) {
  return (
    <Card>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xl font-semibold">API</h2>
        <StatePill health={health} />
      </div>

      <p className="text-ink-soft mt-3">{summary(health)}</p>

      {health.state === "degraded" && Object.keys(health.checks).length > 0 && (
        <ul className="mt-4 space-y-2" aria-label="Dependency checks">
          {Object.entries(health.checks).map(([name, status]) => (
            <li key={name} className="flex items-center justify-between gap-3">
              <span className="font-medium">{name}</span>
              <Pill tone={status === "ok" ? "good" : "warning"}>{status}</Pill>
            </li>
          ))}
        </ul>
      )}

      <dl className="text-ink-muted mt-6 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
        {health.state !== "unreachable" && (
          <>
            <dt>Version</dt>
            <dd className="font-mono">{health.version}</dd>
          </>
        )}
        <dt>Checked</dt>
        <dd>
          {/* ISO in the attribute for machines, readable time for people */}
          <time dateTime={checkedAt.toISOString()}>{checkedAt.toLocaleString("en-IN")}</time>
        </dd>
      </dl>
    </Card>
  );
}

function StatePill({ health }: { health: Health }) {
  switch (health.state) {
    case "ok":
      return <Pill tone="good">Working</Pill>;
    case "degraded":
      return <Pill tone="warning">Partly working</Pill>;
    case "unreachable":
      return <Pill tone="accent">Not reachable</Pill>;
  }
}

function summary(health: Health): string {
  switch (health.state) {
    case "ok":
      return "The API and everything it depends on are running.";
    case "degraded":
      return "The API is running, but something it depends on isn't. See the checks below.";
    case "unreachable":
      return `${health.reason}. Is the backend running?`;
  }
}
