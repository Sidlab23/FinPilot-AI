"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import clsx from "clsx";

const NAV = [
  { href: "/",            label: "Dashboard" },
  { href: "/transactions", label: "Transactions" },
  { href: "/budgets",      label: "Budgets" },
  { href: "/anomalies",    label: "Anomalies" },
  { href: "/forecast",     label: "Forecast" },
  { href: "/documents",    label: "Documents" },
];

export default function Navbar() {
  const pathname = usePathname();
  const { theme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => setMounted(true), []);

  return (
    <nav className="fixed top-0 inset-x-0 z-50 h-16 bg-[var(--surface)]/80 backdrop-blur-md border-b flex items-center px-4 md:px-8">
      {/* Logo */}
      <Link href="/" className="flex items-center gap-2 mr-8 shrink-0">
        <svg width="28" height="28" viewBox="0 0 28 28" fill="none">
          <circle cx="14" cy="14" r="14" className="fill-brand-600"/>
          <text x="14" y="19" textAnchor="middle" fontSize="14" fontWeight="bold" fill="white">₿</text>
        </svg>
        <span className="font-bold text-lg tracking-tight hidden sm:block">
          Fin<span className="text-brand-500">Pilot</span>
        </span>
      </Link>

      {/* Desktop nav */}
      <div className="hidden md:flex items-center gap-1 flex-1">
        {NAV.map((n) => (
          <Link
            key={n.href}
            href={n.href}
            className={clsx(
              "px-3 py-1.5 rounded-lg text-sm font-medium transition-colors",
              pathname === n.href
                ? "bg-brand-600 text-white"
                : "text-[var(--muted)] hover:text-[var(--text)] hover:bg-[var(--bg)]"
            )}
          >
            {n.label}
          </Link>
        ))}
      </div>

      {/* Theme toggle */}
      <div className="ml-auto flex items-center gap-2">
        {mounted && (
          <button
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
            className="w-9 h-9 rounded-xl border flex items-center justify-center hover:bg-[var(--bg)] transition-colors"
            aria-label="Toggle theme"
          >
            {theme === "dark" ? (
              <SunIcon />
            ) : (
              <MoonIcon />
            )}
          </button>
        )}

        {/* Mobile hamburger */}
        <button
          className="md:hidden w-9 h-9 rounded-xl border flex items-center justify-center hover:bg-[var(--bg)] transition-colors"
          onClick={() => setOpen(!open)}
        >
          <svg width="18" height="18" fill="none" viewBox="0 0 18 18" stroke="currentColor" strokeWidth="2">
            {open ? (
              <path strokeLinecap="round" d="M3 3l12 12M15 3L3 15"/>
            ) : (
              <>
                <line x1="3" y1="5"  x2="15" y2="5"/>
                <line x1="3" y1="9"  x2="15" y2="9"/>
                <line x1="3" y1="13" x2="15" y2="13"/>
              </>
            )}
          </svg>
        </button>
      </div>

      {/* Mobile dropdown */}
      {open && (
        <div className="absolute top-16 inset-x-0 bg-[var(--surface)] border-b shadow-lg md:hidden">
          {NAV.map((n) => (
            <Link
              key={n.href}
              href={n.href}
              onClick={() => setOpen(false)}
              className={clsx(
                "block px-6 py-3 text-sm font-medium transition-colors",
                pathname === n.href
                  ? "text-brand-500 bg-brand-50 dark:bg-brand-900/20"
                  : "text-[var(--muted)] hover:text-[var(--text)]"
              )}
            >
              {n.label}
            </Link>
          ))}
        </div>
      )}
    </nav>
  );
}

function SunIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <circle cx="12" cy="12" r="5"/>
      <line x1="12" y1="1"  x2="12" y2="3"/>
      <line x1="12" y1="21" x2="12" y2="23"/>
      <line x1="4.22" y1="4.22"   x2="5.64" y2="5.64"/>
      <line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/>
      <line x1="1"  y1="12" x2="3"  y2="12"/>
      <line x1="21" y1="12" x2="23" y2="12"/>
      <line x1="4.22"  y1="19.78" x2="5.64" y2="18.36"/>
      <line x1="18.36" y1="5.64"  x2="19.78" y2="4.22"/>
    </svg>
  );
}

function MoonIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/>
    </svg>
  );
}
