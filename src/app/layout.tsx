import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Quant Marketing Cloud — Faculty & Research',
  description: 'Explore quantitative marketing faculty, research topics, and methods across 35 universities. Official faculty profiles, CVs, and personal websites.',
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
