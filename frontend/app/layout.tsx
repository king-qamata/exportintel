import "./globals.css";
import type { Metadata } from "next";

import { AppHeader } from "@/components/AppHeader";

export const metadata: Metadata = {
  title: "ExportIntel",
  description: "Export intelligence for African SMB exporters",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <AppHeader />
        {children}
      </body>
    </html>
  );
}
