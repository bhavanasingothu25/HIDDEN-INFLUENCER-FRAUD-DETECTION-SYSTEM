"use client";

import { useParams } from "next/navigation";
import { Suspense, useEffect, useMemo, useState } from "react";
import { Download, Plus, Search, UploadCloud } from "lucide-react";

const names: Record<string,string> = {
  "influencer-analysis":"Influencer Analysis","fake-followers":"Fake Followers","audience-intelligence":"Audience Intelligence",
  "location-analysis":"Location Analysis","campaign-verification":"Campaign Verification","conversation-analysis":"Conversation Analysis",
  "promotion-detection":"Promotion Detection","account-classification":"Account Classification","trust-score":"Trust Score",
  "reports":"Reports","settings":"Settings"
};

const sampleRows = [
  ["maya.creates","Instagram","82","Low risk"],["tech_nova","YouTube","61","Review"],["home.with.eli","TikTok","77","Low risk"],["fit.jordan","Instagram","48","High review"]
];

const aiEndpoints: Record<string,string> = {
  "fake-followers":"fake-followers",
  "audience-intelligence":"audience-interests",
  "location-analysis":"locations",
  "campaign-verification":"campaigns",
  "conversation-analysis":"conversations",
  "promotion-detection":"promotions",
  "account-classification":"account-classification",
  "trust-score":"multi-signal"
};

export default function SectionPage() {
  return <Suspense fallback={<div className="text-slate-400">Loading intelligence module...</div>}><SectionContent/></Suspense>;
}

function SectionContent() {
  const params = useParams();
  const section = String(params.section);
  const title = names[section] || "Intelligence";
  const [query,setQuery]=useState("");
  const [showAdd,setShowAdd]=useState(false);
  const [status,setStatus]=useState("");
  const [profiles,setProfiles]=useState(sampleRows);
  const [aiPayload,setAiPayload]=useState("{}");
  const [aiResult,setAiResult]=useState("");
  const [aiError,setAiError]=useState("");
  const [isAnalyzing,setIsAnalyzing]=useState(false);
  const filtered=useMemo(()=>profiles.filter(r=>r.some(v=>v.toLowerCase().includes(query.toLowerCase()))),[profiles,query]);

  useEffect(() => {
    if (section !== "influencer-analysis") return;
    const token=typeof window !== "undefined" ? localStorage.getItem("nexus_token") : null;
    if(!token) return;
    const apiUrl=process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
    fetch(`${apiUrl}/influencers`,{headers:{Authorization:`Bearer ${token}`}})
      .then(r=>r.ok?r.json():[])
      .then((rows:Array<{id:number;handle:string;platform:string}>)=>{
        if(rows.length) setProfiles(rows.map(row=>[row.handle,row.platform,"—","Saved"]));
      }).catch(()=>undefined);
  },[section]);

  async function saveInfluencer(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form=new FormData(event.currentTarget);
    const handle=String(form.get("handle"));
    const platform=String(form.get("platform"));
    const token=typeof window !== "undefined" ? localStorage.getItem("nexus_token") : null;
    if(!token){setProfiles(p=>[[handle,platform,"Pending","Added"],...p]);setShowAdd(false);return;}
    try {
      const apiUrl=process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
      const response=await fetch(`${apiUrl}/influencers`,{method:"POST",headers:{"Content-Type":"application/json",Authorization:`Bearer ${token}`},body:JSON.stringify({handle,platform})});
      if(!response.ok) throw new Error("Could not save influencer");
      setProfiles(p=>[[handle,platform,"—","Saved"],...p]);setShowAdd(false);setStatus("Influencer saved.");
    } catch(caught){setStatus(caught instanceof Error ? caught.message : "Could not save influencer");}
  }

  async function runAnalysis() {
    setAiError(""); setAiResult(""); setIsAnalyzing(true);
    try {
      const payload=JSON.parse(aiPayload);
      const endpoint=aiEndpoints[section];
      if(!endpoint) throw new Error("This module does not expose an AI endpoint");
      const apiUrl=process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
      const token=typeof window !== "undefined" ? localStorage.getItem("nexus_token") : null;
      const response=await fetch(`${apiUrl}/ai/${endpoint}`,{method:"POST",headers:{"Content-Type":"application/json",...(token?{"Authorization":`Bearer ${token}`}:{})},body:JSON.stringify(payload)});
      const data=await response.json();
      if(!response.ok) throw new Error(data.detail || "Analysis request failed");
      setAiResult(JSON.stringify(data,null,2));
      if(token) {
        fetch(`${apiUrl}/analyses`,{method:"POST",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify({module:section,filename:"manual-payload.json",result:data})}).catch(()=>undefined);
      }
    } catch(error) {
      setAiError(error instanceof Error ? error.message : "Invalid JSON or analysis request failed");
    } finally { setIsAnalyzing(false); }
  }

  function exportCsv() {
    const csv = ["Profile,Platform,Trust Score,Status", ...filtered.map(r=>r.join(","))].join("\n");
    const url=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));
    const a=document.createElement("a"); a.href=url; a.download=`${section}-sample.csv`; a.click(); URL.revokeObjectURL(url);
  }
  async function upload(file?: File) {
    if (!file) return;
    if (!["text/csv","application/json"].includes(file.type) && !/\.(csv|json)$/i.test(file.name)) { setStatus("Unsupported file. Choose CSV or JSON."); return; }
    if (file.size>5*1024*1024) { setStatus("File exceeds 5 MB limit."); return; }
    setStatus(`Validated ${file.name} (${Math.ceil(file.size/1024)} KB).`);
    const aiModule=aiEndpoints[section];
    if(!aiModule) return;
    const token=typeof window !== "undefined" ? localStorage.getItem("nexus_token") : null;
    if(!token){setStatus("Validated locally. Sign in to upload and analyze through FastAPI.");return;}
    const form=new FormData(); form.append("module",aiModule); form.append("file",file);
    try {
      const apiUrl=process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
      const response=await fetch(`${apiUrl}/datasets/upload-and-analyze`,{method:"POST",headers:{Authorization:`Bearer ${token}`},body:form});
      const data=await response.json();
      if(!response.ok) throw new Error(data.detail || "Upload failed");
      setStatus(`Uploaded and analyzed: ${file.name}`);
      setAiResult(JSON.stringify(data.result,null,2));
    } catch(caught) { setStatus(caught instanceof Error ? caught.message : "Upload failed"); }
  }

  return <div className="space-y-6">
    <div className="flex flex-wrap items-end justify-between gap-3"><div><p className="text-sm text-violet-400">Intelligence module</p><h1 className="mt-1 text-2xl font-semibold">{title}</h1></div>
      <div className="flex gap-2">
        {section==="influencer-analysis" && <button onClick={()=>setShowAdd(v=>!v)} className="flex items-center gap-2 rounded-lg bg-violet-600 px-4 py-2 text-sm hover:bg-violet-500"><Plus size={17}/>Add profile</button>}
        <button onClick={exportCsv} className="flex items-center gap-2 rounded-lg border border-white/10 px-4 py-2 text-sm hover:bg-white/5"><Download size={17}/>Export CSV</button>
      </div>
    </div>
    <p className="rounded-lg border border-violet-400/20 bg-violet-400/5 px-3 py-2 text-xs text-violet-200">Sample preview data. This module does not produce or display invented AI conclusions.</p>
    {showAdd && <form onSubmit={saveInfluencer} className="grid gap-3 rounded-xl border border-white/8 bg-[#111425] p-5 md:grid-cols-3">
      <input name="handle" required className="rounded-lg border border-white/10 bg-[#090c17] px-3 py-2" placeholder="Profile handle"/>
      <select name="platform" className="rounded-lg border border-white/10 bg-[#090c17] px-3 py-2"><option>Instagram</option><option>YouTube</option><option>TikTok</option></select>
      <button className="rounded-lg bg-violet-600 px-4 py-2">Save profile</button>
    </form>}
    {(section==="influencer-analysis" || aiEndpoints[section]) && <section className="rounded-xl border border-white/8 bg-[#111425] p-5">
      <label className="flex cursor-pointer items-center gap-3 rounded-lg border border-dashed border-violet-400/30 p-5"><UploadCloud className="text-violet-400"/><span><b className="block text-sm">Upload authorized analytics dataset</b><span className="text-xs text-slate-500">CSV or JSON, maximum 5 MB</span></span><input type="file" accept=".csv,.json,text/csv,application/json" className="hidden" onChange={e=>upload(e.target.files?.[0])}/></label>
      {status && <p className="mt-3 text-sm text-slate-300">{status}</p>}
    </section>}
    {aiEndpoints[section] && <section className="rounded-xl border border-white/8 bg-[#111425] p-5">
      <div className="flex items-center justify-between gap-3"><div><h2 className="font-semibold">Authorized data analysis</h2><p className="text-xs text-slate-500">Send only authorized analytics as JSON. Missing fields remain insufficient data.</p></div><button onClick={runAnalysis} disabled={isAnalyzing} className="rounded-lg bg-violet-600 px-4 py-2 text-sm disabled:opacity-60">{isAnalyzing?"Processing...":"Run analysis"}</button></div>
      <textarea value={aiPayload} onChange={e=>setAiPayload(e.target.value)} rows={6} className="mt-4 w-full rounded-lg border border-white/10 bg-[#090c17] p-3 font-mono text-xs" aria-label="Analysis JSON payload"/>
      {aiError && <p className="mt-3 text-sm text-rose-400">{aiError}</p>}
      {aiResult && <pre className="mt-4 max-h-96 overflow-auto rounded-lg bg-[#090c17] p-4 text-xs text-slate-300">{aiResult}</pre>}
    </section>}
    {section==="settings" ? <SettingsPanel/> : <section className="rounded-xl border border-white/8 bg-[#111425] p-5">
      <div className="mb-4 flex items-center rounded-lg border border-white/10 px-3"><Search size={17} className="text-slate-500"/><input value={query} onChange={e=>setQuery(e.target.value)} aria-label="Filter records" className="w-full bg-transparent px-3 py-2 outline-none" placeholder={`Filter ${title.toLowerCase()} records...`}/></div>
      <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="text-xs uppercase text-slate-500"><tr><th className="pb-3">Profile</th><th>Platform</th><th>Trust score</th><th>Status</th></tr></thead><tbody className="divide-y divide-white/5">{filtered.map((r,i)=><tr key={i}>{r.map((v,j)=><td key={j} className="py-4">{j===3?<span className="rounded-full bg-violet-500/10 px-2 py-1 text-xs text-violet-300">{v}</span>:v}</td>)}</tr>)}</tbody></table></div>
    </section>}
  </div>
}

function SettingsPanel() {
  const [saved,setSaved]=useState(false);
  return <form onSubmit={e=>{e.preventDefault();setSaved(true)}} className="max-w-xl space-y-4 rounded-xl border border-white/8 bg-[#111425] p-5">
    <label className="block text-sm">Display name<input className="mt-2 w-full rounded-lg border border-white/10 bg-[#090c17] px-3 py-2" defaultValue="Alex Morgan"/></label>
    <label className="block text-sm">Email<input type="email" className="mt-2 w-full rounded-lg border border-white/10 bg-[#090c17] px-3 py-2" defaultValue="alex@example.com"/></label>
    <button className="rounded-lg bg-violet-600 px-4 py-2">Save settings</button>{saved&&<p className="text-sm text-emerald-400">Settings saved for this session.</p>}
  </form>
}
