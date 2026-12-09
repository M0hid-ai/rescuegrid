import type { NextConfig } from "next";

// RescueGrid by InitialCommitSiri — static export for Firebase Hosting.
// All server logic lives in the FastAPI backend (services/api).
const nextConfig: NextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  turbopack: {
    root: __dirname,
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
