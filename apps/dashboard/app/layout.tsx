import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'JARVIS AI — Web Command Dashboard',
  description: 'Local AI Voice-Controlled Desktop & Browser Automation Dashboard',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="bg-[#090B12] text-slate-100 antialiased">{children}</body>
    </html>
  );
}
