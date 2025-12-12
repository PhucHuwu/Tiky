import type React from "react";
import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { Analytics } from "@vercel/analytics/next";
import "./globals.css";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { UserProvider } from "@/lib/user-context";

const _geist = Geist({ subsets: ["latin"] });
const _geistMono = Geist_Mono({ subsets: ["latin"] });

export const metadata: Metadata = {
    title: "Tiky - Khám Phá Cuốn Sách Tiếp Theo Của Bạn",
    description: "Hệ thống gợi ý sách thông minh với AI. Tìm kiếm, khám phá và đọc những cuốn sách phù hợp nhất với bạn.",
    generator: "v0.app",
    icons: {
        icon: [
            {
                url: "/icon-light-32x32.png",
                media: "(prefers-color-scheme: light)",
            },
            {
                url: "/icon-dark-32x32.png",
                media: "(prefers-color-scheme: dark)",
            },
            {
                url: "/icon.svg",
                type: "image/svg+xml",
            },
        ],
        apple: "/apple-icon.png",
    },
};

export default function RootLayout({
    children,
}: Readonly<{
    children: React.ReactNode;
}>) {
    return (
        <html lang="vi">
            <body className={`font-sans antialiased`}>
                <UserProvider>
                    <Navbar />
                    <main className="min-h-screen">{children}</main>
                    <Footer />
                </UserProvider>
                <Analytics />
            </body>
        </html>
    );
}
