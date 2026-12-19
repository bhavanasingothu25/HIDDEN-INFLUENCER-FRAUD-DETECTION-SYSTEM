import { Suspense } from "react";
import DashboardLayout from "../dashboard-layout";

export default function Layout({ children }: { children: React.ReactNode }) {
  return <Suspense fallback={<div className="min-h-screen bg-[#090c17]" />}><DashboardLayout>{children}</DashboardLayout></Suspense>;
}
