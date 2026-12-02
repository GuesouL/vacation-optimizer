import type { MetadataRoute } from "next";

/**
 * The web app manifest: what a phone uses when someone taps "Add to Home Screen".
 * Next.js serves it at /manifest.webmanifest and links it from every page.
 * The maskable icon has extra space around the symbol, because Android may crop
 * icons to a circle or squircle and the safe zone is the middle 80%.
 */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "BridgeDay",
    short_name: "BridgeDay",
    description: "Find the most days off for the fewest PTO days.",
    start_url: "/plan",
    display: "standalone",
    background_color: "#F7F5F0",
    theme_color: "#1B4F5F",
    icons: [
      { src: "/brand/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/brand/icon-512.png", sizes: "512x512", type: "image/png" },
      { src: "/brand/icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
