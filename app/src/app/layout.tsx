import type { Metadata, Viewport } from "next";
import "@fontsource-variable/fraunces/full.css";
import "@fontsource-variable/hanken-grotesk";
import "@fontsource-variable/jetbrains-mono";
import "./globals.css";

export const metadata: Metadata = {
  title: "FIELDWISE",
  description: "Até quando a sua rotação continua a melhor? Apoio à decisão com dados da NASA.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#2f5d3a",
};

// As fontes vêm do pacote (sem Google em tempo de execução), então funcionam offline.
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="pt" className="h-full antialiased">
      <body className="min-h-full">{children}</body>
    </html>
  );
}
