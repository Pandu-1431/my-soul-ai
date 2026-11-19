import type { MetadataRoute } from "next";

/** Makes the app installable ("Add to Home screen" on Android, Mac and desktop Chrome). */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "MY SOUL AI",
    short_name: "MY SOUL AI",
    description: "Personal AI: central brain, departments and UPSC 2027 mentor",
    start_url: "/",
    scope: "/",
    display: "standalone",
    background_color: "#f7f7f8",
    theme_color: "#4f46e5",
    icons: [
      { src: "/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
      { src: "/icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
