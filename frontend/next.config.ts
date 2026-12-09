import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  images: {
    unoptimized: true,
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    if (process.env.NODE_ENV === "development" && !process.env.VERCEL) {
      const localBackend =
        process.env.LOCAL_BACKEND_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";
      return [
        {
          source: "/api/:path*",
          destination: `${localBackend}/api/:path*`,
        },
        {
          source: "/health",
          destination: `${localBackend}/health`,
        },
      ];
    }
    return [];
  },
};

export default nextConfig;
