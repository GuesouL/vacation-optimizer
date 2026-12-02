import type { Metadata, Viewport } from "next";
import { Bricolage_Grotesque, Figtree } from "next/font/google";
import "./globals.css";
import Providers from "./providers";

// The fonts from the agreed mockup: Figtree for text, Bricolage Grotesque for headings and big numbers.
const body = Figtree({ variable: "--font-figtree", subsets: ["latin"] });
const display = Bricolage_Grotesque({ variable: "--font-bricolage", subsets: ["latin"] });

export const metadata: Metadata = {
  // Absolute base for the link-preview image (opengraph-image.png), which chat apps fetch by full URL.
  metadataBase: new URL("https://bridgeday.app"),
  title: "BridgeDay",
  description: "Find the most days off for the fewest PTO days.",
};

// "cover" lets the page draw under the iPhone's notch and home bar, and turns on the
// env(safe-area-inset-*) values the CSS uses to keep text and buttons clear of them.
// Needed for the iPhone app; in Safari the insets are usually 0, so nothing moves.
export const viewport: Viewport = {
  viewportFit: "cover",
  themeColor: "#a9d1ca",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${body.variable} ${display.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col bg-background text-foreground">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
