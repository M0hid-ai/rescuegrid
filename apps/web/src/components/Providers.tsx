"use client";
import type { ReactNode } from "react";
import { LangProvider } from "@/lib/i18n";
import { PoweredProvider } from "@/lib/powered";

export function Providers({ children }: { children: ReactNode }) {
  return (
    <LangProvider>
      <PoweredProvider>{children}</PoweredProvider>
    </LangProvider>
  );
}
