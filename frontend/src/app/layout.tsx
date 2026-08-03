import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { Analytics } from "@vercel/analytics/next";
import { NotificationProvider } from "@/components/notifications";
import { AuthProvider } from "@/components/auth-context";
import "./globals.css";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "AI Hiring Intelligence",
  description: "AI-powered recruitment assistant for intelligent candidate evaluation",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <AuthProvider>
          <NotificationProvider>
            {children}
            <Analytics />
          </NotificationProvider>
        </AuthProvider>
      </body>
    </html>
  );
}
