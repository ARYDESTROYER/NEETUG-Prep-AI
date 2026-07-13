import type { Metadata } from "next";
import { Geist } from "next/font/google";
import { Providers } from "./providers";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: { default: "Clarity — Personal NEET-PG preparation", template: "%s · Clarity" },
  description: "A focused NEET-PG diagnostic, adaptive learning path, reviewed question practice and evidence-aware progress tracking.",
  applicationName: "Clarity NEET-PG",
  openGraph: {
    title: "Clarity — Personal NEET-PG preparation",
    description: "A focused NEET-PG diagnostic, adaptive learning path, reviewed question practice and evidence-aware progress tracking.",
    type: "website",
    images: [{ url: "/og.png", width: 1200, height: 630, alt: "Clarity NEET-PG personal learning path" }],
  },
  twitter: {
    card: "summary_large_image",
    title: "Clarity — Personal NEET-PG preparation",
    description: "A focused NEET-PG diagnostic, adaptive learning path, reviewed question practice and evidence-aware progress tracking.",
    images: ["/og.png"],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={`${geistSans.variable} antialiased`}>
        <a className="skip-link" href="#main-content">Skip to main content</a>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
