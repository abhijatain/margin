// A rounded panel on the page background. Most content sits in cards.
import type { HTMLAttributes } from "react";

import { cn } from "@/lib/cn";

export function Card({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={cn("rounded-card border-line bg-surface border p-6", className)} {...props} />
  );
}
