/** @type {import('next').NextConfig} */

// Production: set BACKEND_URL in Vercel env to your API host (e.g. http://your-host:8890)
// Local dev: defaults to the uvicorn dev server port.
const BACKEND = process.env.BACKEND_URL ?? "http://localhost:8890";

const nextConfig = {
  reactStrictMode: true,
  images: { remotePatterns: [{ protocol: "https", hostname: "**" }] },
  async rewrites() {
    return [
      // Proxy /api/* through Next.js (server-side) → the FastAPI backend.
      // Avoids mixed-content errors when frontend is on Vercel HTTPS
      // and backend is on raw HTTP.
      { source: "/api/:path*", destination: `${BACKEND}/:path*` },
    ];
  },
};

export default nextConfig;
