"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import {
  CloudRain,
  IndianRupee,
  Info,
  Layers,
  LayoutDashboard,
  Menu,
  Sprout,
  X,
} from "lucide-react";
import { fetchHealth } from "@/lib/api";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/integrated", label: "Integrated Outlook", icon: Layers },
  { href: "/weather", label: "Weather", icon: CloudRain },
  { href: "/yield", label: "Crop Yield", icon: Sprout },
  { href: "/price", label: "Wholesale Price", icon: IndianRupee },
  { href: "/about", label: "Methodology", icon: Info },
];

export default function Navbar() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [apiStatus, setApiStatus] = useState<"checking" | "healthy" | "offline">("checking");

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((res) => {
        if (active) setApiStatus(res.status === "healthy" ? "healthy" : "offline");
      })
      .catch(() => {
        if (active) setApiStatus("offline");
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <header className="sticky top-0 z-40 border-b border-emerald-900/10 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        <Link href="/" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-agri-800 text-white shadow-sm">
            <Sprout className="h-5 w-5" />
          </div>
          <div>
            <span className="block text-base font-bold tracking-tight text-agri-900">
              ArgiCast AI
            </span>
            <span className="block text-[11px] font-medium text-slate-500">
              Karnataka Agricultural Forecasting
            </span>
          </div>
        </Link>

        <nav className="hidden items-center gap-1 md:flex">
          {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
            const isActive = pathname === href;
            return (
              <Link
                key={href}
                href={href}
                className={`flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-agri-50 text-agri-800 ring-1 ring-agri-200"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <Icon className="h-4 w-4" />
                {label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-3">
          <div
            className={`hidden items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium sm:flex ${
              apiStatus === "healthy"
                ? "bg-emerald-50 text-emerald-800 ring-1 ring-emerald-200"
                : apiStatus === "checking"
                ? "bg-slate-100 text-slate-600"
                : "bg-amber-50 text-amber-800 ring-1 ring-amber-200"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                apiStatus === "healthy"
                  ? "bg-emerald-500"
                  : apiStatus === "checking"
                  ? "bg-slate-400"
                  : "bg-amber-500"
              }`}
            />
            {apiStatus === "healthy"
              ? "3 ML Models Online"
              : apiStatus === "checking"
              ? "Connecting..."
              : "API Offline"}
          </div>

          <button
            type="button"
            onClick={() => setOpen((v) => !v)}
            className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 md:hidden"
            aria-label="Toggle navigation"
          >
            {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {open && (
        <div className="border-t border-slate-200 bg-white px-4 py-3 md:hidden">
          <div className="flex flex-col gap-1">
            {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
              const isActive = pathname === href;
              return (
                <Link
                  key={href}
                  href={href}
                  onClick={() => setOpen(false)}
                  className={`flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium ${
                    isActive
                      ? "bg-agri-50 text-agri-800"
                      : "text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </Link>
              );
            })}
          </div>
        </div>
      )}
    </header>
  );
}
