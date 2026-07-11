import type { Metadata } from "next";
import { Inter, Source_Serif_4 } from "next/font/google";
import PaperTexture from "@/components/PaperTexture";
import "./globals.css";

const inter = Inter({
  variable: "--font-sans",
  subsets: ["latin"],
});

const sourceSerif = Source_Serif_4({
  variable: "--font-serif",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "DeepDive — Grounded Research Synthesis",
  description: "A calm, unhurried AI research assistant that explores web sources and academic papers with live citation grounding.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${sourceSerif.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col bg-[color:var(--dd-bg)] text-[color:var(--dd-ink)] relative overflow-x-hidden selection:bg-dd-accent-soft selection:text-dd-ink">
        {/* Full Page Paper Texture Overlay */}
        <PaperTexture />
        
        {/* Main content wrapper */}
        <div className="relative z-10 flex flex-col min-h-screen">
          {children}
        </div>
      </body>
    </html>
  );
}
