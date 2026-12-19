"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity, BarChart3, Bot, FileBarChart, Fingerprint, Gauge, LayoutDashboard,
  MapPinned, Megaphone, Menu, MessageSquareText, Settings, ShieldAlert,
  UserRoundSearch, Users, X
} from "lucide-react";
import { Network } from "lucide-react";
import { useState } from "react";

const nav = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "Influencer Analysis", href: "/dashboard/influencer-analysis", icon: UserRoundSearch },
  { label: "Fake Followers", href: "/dashboard/fake-followers", icon: ShieldAlert },
  { label: "Audience Intelligence", href: "/dashboard/audience-intelligence", icon: Users },
  { label: "Location Analysis", href: "/dashboard/location-analysis", icon: MapPinned },
  { label: "Campaign Verification", href: "/dashboard/campaign-verification", icon: Megaphone },
  { label: "Conversation Analysis", href: "/dashboard/conversation-analysis", icon: MessageSquareText },
  { label: "Promotion Detection", href: "/dashboard/promotion-detection", icon: BarChart3 },
  { label: "Account Classification", href: "/dashboard/account-classification", icon: Fingerprint },
  { label: "Trust Score", href: "/dashboard/trust-score", icon: Gauge },
  { label: "Advanced Intelligence", href: "/dashboard/advanced-intelligence", icon: Network },
  { label: "Reports", href: "/dashboard/reports", icon: FileBarChart },
  { label: "Settings", href: "/dashboard/settings", icon: Settings },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  return (
    <div className="min-h-screen bg-[#090c17] text-slate-100">
      <aside className={`fixed inset-y-0 left-0 z-40 w-64 border-r border-white/8 bg-[#0d1020] transition-transform lg:translate-x-0 ${open ? "translate-x-0" : "-translate-x-full"}`}>
        <div className="flex h-20 items-center justify-between px-6">
          <Link href="/dashboard" className="flex items-center gap-3">
            <div className="grid h-9 w-9 place-items-center rounded-xl bg-violet-600 shadow-[0_0_24px_rgba(124,58,237,.45)]"><Bot size={20}/></div>
            <div><p className="text-sm font-bold tracking-wide">NEXUS INTELLIGENCE</p><p className="text-[10px] text-slate-500">MARKETING AI</p></div>
          </Link>
          <button aria-label="Close navigation" onClick={() => setOpen(false)} className="lg:hidden"><X size={20}/></button>
        </div>
        <nav className="space-y-1 px-3 py-4">
          {nav.map(({ label, href, icon: Icon }) => {
            const active = pathname === href;
            return <Link key={href} href={href} onClick={() => setOpen(false)} className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition ${active ? "bg-violet-500/15 text-violet-300" : "text-slate-400 hover:bg-white/5 hover:text-white"}`}><Icon size={18}/>{label}</Link>;
          })}
        </nav>
      </aside>
      <div className="lg:pl-64">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-white/8 bg-[#090c17]/90 px-4 backdrop-blur lg:px-8">
          <button aria-label="Open navigation" onClick={() => setOpen(true)} className="lg:hidden"><Menu/></button>
          <div className="hidden items-center gap-2 text-xs text-slate-500 sm:flex"><Activity size={14} className="text-emerald-400"/> Platform operational</div>
          <div className="flex items-center gap-3">
            <div className="hidden text-right sm:block"><p className="text-sm font-medium">Alex Morgan</p><p className="text-xs text-slate-500">Administrator</p></div>
            <div className="h-9 w-9 rounded-full bg-gradient-to-br from-violet-400 to-indigo-700" />
          </div>
        </header>
        <main className="p-4 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
