import "./globals.css";

export const metadata = {
  title: "ജന മിത്ര — Jana Mitra",
  description: "AI-powered Malayalam government services assistant for Kerala citizens",
  icons: { icon: "/favicon.ico" },
};

export default function RootLayout({ children }) {
  return (
    <html lang="ml" suppressHydrationWarning>
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
        <meta name="theme-color" content="#0d0b09" />
        <meta name="apple-mobile-web-app-capable" content="yes" />
        <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
        <meta name="description" content="AI-powered Malayalam government services assistant for Kerala citizens" />
        <meta property="og:title" content="ജന മിത്ര — Jana Mitra" />
        <meta property="og:description" content="AI-powered Malayalam government services assistant for Kerala citizens" />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Noto+Sans+Malayalam:wght@300;400;500;600;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="theme-bg">
        {children}
      </body>
    </html>
  );
}
