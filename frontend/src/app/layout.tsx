import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Ghost Contracts | Contract Review",
    template: "%s | Ghost Contracts",
  },
  description:
    "See what your contract isn't telling you. Review risky clauses and missing protections with Ghost Contracts.",
  icons: { icon: "/logo.svg", shortcut: "/logo.svg" },
  openGraph: {
    title: "Ghost Contracts",
    description: "See what your contract isn't telling you.",
    type: "website",
    images: [{ url: "/opengraph-image.png", width: 1200, height: 630, alt: "Ghost Contracts — See what your contract isn't telling you." }],
  },
  twitter: {
    card: "summary_large_image",
    title: "Ghost Contracts",
    description: "See what your contract isn't telling you.",
    images: ["/opengraph-image.png"],
  },
};
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
