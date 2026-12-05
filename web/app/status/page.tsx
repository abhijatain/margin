// /status: shows whether the backend API and its dependencies are up.
// Useful after a deploy and when something looks broken.
import type { Metadata } from "next";
import Link from "next/link";
import { connection } from "next/server";

import { getHealth } from "@/features/status/get-health";
import { StatusCard } from "@/features/status/StatusCard";
import { serverConfig } from "@/lib/config";

export const metadata: Metadata = { title: "Status" };

export default async function StatusPage() {
  // Render on every request. Without this, Next would render the page once at build time
  // and show that stale result forever.
  await connection();
  const health = await getHealth(serverConfig().apiUrl);

  return (
    <main className="mx-auto flex min-h-dvh max-w-2xl flex-col justify-center gap-6 px-6 py-16">
      <h1 className="text-4xl font-bold">System status</h1>
      <StatusCard health={health} checkedAt={new Date()} />
      <Link href="/" className="text-ink-soft underline underline-offset-4">
        Back to home
      </Link>
    </main>
  );
}
