import type { ReactNode } from "react";
import { useEffect } from "react";
import { useLocation } from "react-router-dom";
import Header from "./Header";
import LightningStrike from "../execution/LightningStrike";

export default function AppShell({ children }: { children: ReactNode }) {
  // A new page always starts at its top, so a run opens at its first step instead of wherever the card was.
  const { pathname } = useLocation();
  useEffect(() => { window.scrollTo(0, 0); }, [pathname]);
  return (
    <div className="min-h-screen">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-purple focus:px-3 focus:py-2">
        Skip to content
      </a>
      <Header />
      <LightningStrike />
      <main id="main" className="mx-auto max-w-6xl px-4 pb-20 pt-6">{children}</main>
      <footer className="mx-auto max-w-6xl px-4 pb-10 text-sm text-mute">
        SupplAIGuard is a hackathon project. Demo repositories are intentionally vulnerable and must not be deployed.
      </footer>
    </div>
  );
}
