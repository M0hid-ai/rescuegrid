"use client";
// RescueGrid by InitialCommitSiri — "Powered by <Google tool>" labels, toggled from the header.
import { createContext, useContext, useState, type ReactNode } from "react";

const Ctx = createContext<{ on: boolean; toggle: () => void }>({ on: false, toggle: () => {} });

export function PoweredProvider({ children }: { children: ReactNode }) {
  const [on, setOn] = useState(false);
  return <Ctx.Provider value={{ on, toggle: () => setOn((v) => !v) }}>{children}</Ctx.Provider>;
}

export const usePowered = () => useContext(Ctx);

export function PoweredBy({ tools, className = "" }: { tools: string[]; className?: string }) {
  const { on } = usePowered();
  if (!on) return null;
  return (
    <div className={`flex flex-wrap gap-1 ${className}`}>
      {tools.map((t) => (
        <span key={t} className="rounded-sm border border-water/40 bg-white px-1.5 py-0.5 text-[10px] font-medium text-water shadow-sm">
          Powered by {t}
        </span>
      ))}
    </div>
  );
}
