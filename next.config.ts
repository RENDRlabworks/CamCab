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
