import type { NextConfig } from "next";

// Security headers sent with every page. A strict Content-Security-Policy
// is added later with Caddy (PR 9), once we know every origin the app loads from.
const securityHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Permissions-Policy", value: "camera=(self), microphone=(), geolocation=()" },
];

const nextConfig: NextConfig = {
  // Builds a small self-contained server in .next/standalone for the Docker image (PR 9).
  output: "standalone",
  // Don't advertise the framework in an "X-Powered-By" header.
  poweredByHeader: false,
  reactStrictMode: true,
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
};

export default nextConfig;
