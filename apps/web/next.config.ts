import type { NextConfig } from "next";

// In development the FastAPI server runs separately; proxy /api to it so the
// browser sees one origin, as it will on Vercel.
const apiDevOrigin = process.env.MYSOUL_API_DEV_ORIGIN ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    if (process.env.NODE_ENV === "development") {
      return [{ source: "/api/:path*", destination: `${apiDevOrigin}/api/:path*` }];
    }
    // Production: the browser talks only to this site; Vercel forwards /api to the API project,
    // so the session cookie stays first-party (docs/deploy.md).
    const apiOrigin = process.env.MYSOUL_API_ORIGIN;
    return apiOrigin ? [{ source: "/api/:path*", destination: `${apiOrigin}/api/:path*` }] : [];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        ],
      },
    ];
  },
};

export default nextConfig;
