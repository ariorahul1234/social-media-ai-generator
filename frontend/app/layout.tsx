import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AutoContent — Social Media AI Generator",
  description: "Turn a video into editable, platform-specific social media drafts.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen">{children}</body>
    </html>
  );
}
