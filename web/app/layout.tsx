// Root layout: wraps every page. Loads global styles (and with them the theme and fonts),
// sets the language and page metadata.
import "./globals.css";

import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: { default: "Margin", template: "%s · Margin" },
  description: "An open-source AI business consultant for small businesses.",
  // Nothing is public yet; keep search engines out until v1.0.
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    // lang matters for screen readers; Hindi pages will set their own later (i18n).
    <html lang="en">
      <body className="min-h-dvh">{children}</body>
    </html>
  );
}
