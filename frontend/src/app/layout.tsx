import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CAPF COMMANDER — UPSC CAPF AC Autonomous Study & Fitness Agent",
  description:
    "Personalized multi-agent AI mentor for UPSC CAPF Assistant Commandant Paper I, Paper II, PST/PET, Current Affairs, Revision & Accountability.",
  icons: {
    icon: "/logo.png",
    shortcut: "/logo.png",
    apple: "/logo.png",
  },
  openGraph: {
    title: "CAPF COMMANDER — UPSC CAPF AC Personal Mentor",
    description:
      "Autonomous AI study planner, syllabus tracker, PET fitness coach, current affairs MCQs & Paper I/II simulator.",
    images: [{ url: "/logo.png", width: 1254, height: 1254, alt: "CAPF COMMANDER Emblem" }],
  },
  twitter: {
    card: "summary",
    title: "CAPF COMMANDER — UPSC CAPF AC Mentor",
    images: ["/logo.png"],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased">
      <head>
        <meta name="color-scheme" content="light dark" />
      </head>
      <body className="min-h-full flex flex-col">{children}</body>
    </html>
  );
}

