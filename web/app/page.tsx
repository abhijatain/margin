// Home page placeholder until sign-in and the Today page exist (v0.2).
import Link from "next/link";

import { buttonClasses } from "@/components/Button";
import { Card } from "@/components/Card";

export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-2xl flex-col justify-center gap-6 px-6 py-16">
      <p className="text-ink-muted text-sm font-medium tracking-widest uppercase">
        Early development
      </p>
      <h1 className="text-5xl font-bold sm:text-6xl">Margin</h1>
      <p className="text-ink-soft text-lg">
        An open-source AI business consultant for small businesses. Describe a problem, add your
        data, and get a diagnosis, a plan you can afford, and proof of what worked.
      </p>
      <Card>
        <p className="text-ink-soft">
          The app is being built in the open, one feature at a time. Check that the server is
          running:
        </p>
        <Link href="/status" className={buttonClasses({ className: "mt-4" })}>
          System status
        </Link>
      </Card>
    </main>
  );
}
