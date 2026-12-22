import { networkInterfaces } from "node:os";
import type { NextConfig } from "next";

/** This machine's own addresses, so a phone on the same Wi-Fi can open the dev server. */
const ownAddresses = Object.values(networkInterfaces())
  .flatMap((list) => list ?? [])
  .filter((address) => !address.internal && address.family === "IPv4")
  .map((address) => address.address);

const nextConfig: NextConfig = {
  agentRules: false,
  allowedDevOrigins: ownAddresses,
  // The badge would sit on top of the photo and delete buttons
  devIndicators: false,
  experimental: { agentUpgrade: false },
  // Models carry a fingerprint in their address, so a phone fetches each one only once
  headers: async () => [
    { source: "/models/:file*", headers: [{ key: "Cache-Control", value: "public, max-age=31536000, immutable" }] },
  ],
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
