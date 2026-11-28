// Vercel project root: frontend. Set the assigned Render service origin at build time.
const origin = process.env.SENTINEL_API_ORIGIN;
const api = origin ? new URL(origin) : undefined;
if (
  api &&
  (api.protocol !== "https:" ||
    api.href !== api.origin + "/" ||
    api.username ||
    api.password)
) {
  throw new Error(
    "SENTINEL_API_ORIGIN must be the HTTPS origin of the approved backend",
  );
}
export const config = {
  framework: "vite",
  buildCommand: api
    ? "npm run build"
    : "VITE_PUBLISHED_EVIDENCE_ONLY=true npm run build",
  outputDirectory: "dist",
  rewrites: [
    ...(api
      ? [{ source: "/api/:path*", destination: api.origin + "/api/:path*" }]
      : []),
    {
      source: "/((?!api/|assets/|assessments/).*)",
      destination: "/index.html",
    },
  ],
  headers: [
    {
      source: "/((?!api/).*)",
      headers: [
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "X-Frame-Options", value: "DENY" },
        { key: "Referrer-Policy", value: "no-referrer" },
        {
          key: "Content-Security-Policy",
          value:
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; worker-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'self'",
        },
      ],
    },
  ],
};
