/**
 * A small coloured label. The tone carries meaning; colours come from lib/design/tokens.css.
 * Never rely on colour alone: the text must say the same thing.
 */
import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

export type PillTone = "good" | "warning" | "accent" | "info" | "neutral";

const tones: Record<PillTone, string> = {
  good: "bg-good text-good-ink",
  warning: "bg-warning text-warning-ink",
  accent: "bg-primary-soft text-primary-ink",
  info: "bg-info text-info-ink",
  neutral: "bg-neutral text-neutral-ink",
};

export function Pill({ tone, children }: { tone: PillTone; children: ReactNode }) {
  return (
    <span
      className={cn(
        "rounded-pill shadow-jelly inline-flex items-center px-3 py-1 text-sm font-semibold",
        tones[tone],
      )}
    >
      {children}
    </span>
  );
}
