import type { Metadata } from "next";
import Link from "next/link";
import { Heebo } from "next/font/google";
import { DISCLAIMER } from "@/lib/text";
import "./globals.css";

const heebo = Heebo({
  variable: "--font-heebo",
  subsets: ["hebrew", "latin"],
});

export const metadata: Metadata = {
  title: "מתחמי התחדשות עירונית | Pinui Tracker",
  description: "כל מתחמי הפינוי-בינוי בישראל במקום אחד, עם קישור למקור הרשמי של כל נתון.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="he" dir="rtl" className={`${heebo.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col font-sans">
        <header className="border-b border-border bg-surface">
          <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
            <Link href="/" className="text-lg font-bold text-accent">
              Pinui Tracker
            </Link>
            <span className="rounded-full bg-accent-soft px-3 py-1 text-xs font-medium text-accent">
              גרסת הדגמה
            </span>
          </div>
        </header>
        <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8">{children}</main>
        <footer className="border-t border-border bg-surface">
          <p className="mx-auto max-w-5xl px-4 py-4 text-sm text-muted">{DISCLAIMER}</p>
        </footer>
      </body>
    </html>
  );
}
