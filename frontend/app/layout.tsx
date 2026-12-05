import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SafeVoice",
  description: "Trauma-informed TFGBV awareness, anonymous reporting, and evidence preservation.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
