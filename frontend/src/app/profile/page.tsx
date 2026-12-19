"use client";
import Link from "next/link";
import { useState } from "react";
export default function Profile(){
 const [saved,setSaved]=useState(false);
 return <main className="min-h-screen bg-[#090c17] px-4 py-12 text-white"><div className="mx-auto max-w-xl"><Link href="/dashboard" className="text-sm text-violet-400">← Dashboard</Link><h1 className="mt-4 text-2xl font-semibold">User profile</h1><form onSubmit={e=>{e.preventDefault();setSaved(true)}} className="mt-6 space-y-4 rounded-xl border border-white/10 bg-[#111425] p-6"><label className="block text-sm">Name<input defaultValue="Alex Morgan" className="mt-2 w-full rounded-lg border border-white/10 bg-[#090c17] px-3 py-3"/></label><label className="block text-sm">Email<input defaultValue="alex@example.com" type="email" className="mt-2 w-full rounded-lg border border-white/10 bg-[#090c17] px-3 py-3"/></label><button className="rounded-lg bg-violet-600 px-4 py-3">Save profile</button>{saved&&<p className="text-sm text-emerald-400">Profile saved for this session.</p>}</form></div></main>
}
