"use client";

import { useEffect, useState } from "react";

const API=process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
type Campaign={id:number;name:string;brand:string};

export default function CampaignPage(){
 const [rows,setRows]=useState<Campaign[]>([]); const [status,setStatus]=useState(""); const [requirements,setRequirements]=useState("post,story");
 const [deliverables,setDeliverables]=useState("post");
 const [analytics,setAnalytics]=useState("");
 async function load(){
  const token=localStorage.getItem("nexus_token"); if(!token){setStatus("Sign in to manage campaigns.");return;}
  const r=await fetch(`${API}/campaigns`,{headers:{Authorization:`Bearer ${token}`}});
  if(r.ok)setRows(await r.json()); else setStatus("Could not load campaigns.");
 }
 useEffect(()=>{const timer=window.setTimeout(()=>{load()},0);return()=>window.clearTimeout(timer)},[]);
 async function create(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault(); const f=new FormData(e.currentTarget); const token=localStorage.getItem("nexus_token"); if(!token){setStatus("Sign in first.");return;}
  const r=await fetch(`${API}/campaigns`,{method:"POST",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify({name:f.get("name"),brand:f.get("brand")})});
  if(r.ok){e.currentTarget.reset();setStatus("Campaign saved.");load()}else setStatus("Campaign save failed.");
 }
 async function analyze(){
  const deliveredNames=deliverables.split(",").map(x=>x.trim()).filter(Boolean)
  const body={requirements:requirements.split(",").map(x=>x.trim()).filter(Boolean),deliverables:deliveredNames.map(name=>({name:name,delivered:true}))};
  const r=await fetch(API+"/phase3/campaign-analytics",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  setAnalytics(JSON.stringify(await r.json(),null,2));
 }
 return <div className="space-y-6"><div><p className="text-sm text-violet-400">Campaign operations</p><h1 className="mt-1 text-2xl font-semibold">Campaign Verification</h1></div>
 {status&&<p className="text-sm text-slate-300">{status}</p>}
 <form onSubmit={create} className="grid gap-3 rounded-xl border border-white/8 bg-[#111425] p-5 md:grid-cols-3"><input name="name" required placeholder="Campaign name" className="rounded-lg border border-white/10 bg-[#090c17] px-3 py-2"/><input name="brand" required placeholder="Brand" className="rounded-lg border border-white/10 bg-[#090c17] px-3 py-2"/><button className="rounded-lg bg-violet-600 px-4 py-2">Save campaign</button></form>
 <section className="grid gap-4 lg:grid-cols-2"><div className="rounded-xl border border-white/8 bg-[#111425] p-5"><h2 className="font-semibold">Campaign analytics</h2><label className="mt-4 block text-sm">Requirements (comma separated)<input value={requirements} onChange={e=>setRequirements(e.target.value)} className="mt-2 w-full rounded-lg border border-white/10 bg-[#090c17] px-3 py-2"/></label><label className="mt-3 block text-sm">Delivered names (comma separated)<input value={deliverables} onChange={e=>setDeliverables(e.target.value)} className="mt-2 w-full rounded-lg border border-white/10 bg-[#090c17] px-3 py-2"/></label><button onClick={analyze} className="mt-4 rounded-lg bg-violet-600 px-4 py-2 text-sm">Analyze compliance</button></div><pre className="max-h-80 overflow-auto rounded-xl border border-white/8 bg-[#111425] p-5 text-xs text-slate-300">{analytics||"Run campaign analysis to view results."}</pre></section>
 <section className="rounded-xl border border-white/8 bg-[#111425] p-5"><h2 className="mb-3 font-semibold">Saved campaigns</h2>{rows.map(r=><div key={r.id} className="border-t border-white/5 py-3 text-sm"><b>{r.name}</b><span className="ml-2 text-slate-500">{r.brand}</span></div>)}{!rows.length&&<p className="text-sm text-slate-500">No campaigns saved.</p>}</section>
 </div>
}
