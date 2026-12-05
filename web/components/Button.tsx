/**
 * Jelly buttons. Two forms share one look:
 *   <Button onClick={…}>Save</Button>             for actions
 *   <Link className={buttonClasses()}>Open</Link> for navigation (a link must stay a link)
 */
import type { ButtonHTMLAttributes } from "react";

import { cn } from "@/lib/cn";

export type ButtonVariant = "primary" | "secondary";

const base =
  "inline-flex items-center justify-center gap-2 rounded-pill px-5 py-2.5 font-semibold " +
  "shadow-jelly transition active:translate-y-px active:shadow-none " +
  "disabled:cursor-not-allowed disabled:opacity-50";

const variants: Record<ButtonVariant, string> = {
  primary: "bg-primary text-ink hover:brightness-95",
  secondary: "bg-surface text-ink border border-line hover:bg-neutral",
};

export function buttonClasses({
  variant = "primary",
  className,
}: { variant?: ButtonVariant; className?: string | undefined } = {}): string {
  return cn(base, variants[variant], className);
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant };

export function Button({ variant = "primary", className, type = "button", ...props }: ButtonProps) {
  // type="button" by default: a plain <button> inside a form would submit it by accident.
  return <button type={type} className={buttonClasses({ variant, className })} {...props} />;
}
