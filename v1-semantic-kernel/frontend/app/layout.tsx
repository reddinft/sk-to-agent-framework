import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Student Tutor v1 (Semantic Kernel)",
  description: "Phase 1: Built the old way with Semantic Kernel",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        {children}
      </body>
    </html>
  );
}
