import "./globals.css";
import type { Metadata } from "next";
import { AppShell } from "../components/AppShell";

export const metadata: Metadata = {
  title: "Taoyuan GrantMind",
  description: "Government grant and tender research platform",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="zh-Hant" translate="no" className="notranslate" suppressHydrationWarning>
      <body><AppShell>{children}</AppShell></body>
    </html>
  );
}
