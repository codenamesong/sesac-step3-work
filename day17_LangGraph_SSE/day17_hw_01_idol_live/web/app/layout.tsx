import type { Metadata } from "next";
import Session from "@/components/Session";
import "./globals.css";

export const metadata: Metadata = { title: "아이돌 커뮤니티" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko">
      <body>
        <Session>{children}</Session>
      </body>
    </html>
  );
}
