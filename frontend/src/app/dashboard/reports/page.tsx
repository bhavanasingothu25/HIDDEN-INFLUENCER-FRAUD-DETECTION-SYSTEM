"use client";

import { useEffect, useState } from "react";
import { Download, LoaderCircle } from "lucide-react";

const API=process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export default function ReportsPage(){
 const [rows,setRows]=useState<Array<{id:number;module:string;filename:string|null;created_at:string;result:object}>>([]);
 const [status,setStatus]=useState("");
 const [loading,setLoading]=useState(true);
 useEffect(()=>{
  const timer=window.setTimeout(()=>{
   const token=localStorage.getItem("nexus_token");
   if(!token){setStatus("Sign in to view saved analysis reports.");setLoading(false);return;}
   fetch(`${API}/analyses`,{headers:{Authorization:`Bearer ${token}`}}).then(r=>r.ok?r.json():[]).then(setRows).catch(()=>setStatus("Could not load reports")).finally(()=>setLoading(false));
  },0);
  return()=>window.clearTimeout(timer);
 },[]);
 async function download(row:{module:string;filename:string|null;result:object}){
  const moduleResults:Record<string,object>={}
  moduleResults[row.module]=row.result
  const response=await fetch(API+"/phase3/report/pdf",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({title:row.module+" analysis report",overview:"Authorized/test dataset analysis",module_results:moduleResults,limitations:"Missing evidence is reported as unavailable or insufficient data."})});
  if(!response.ok){setStatus("PDF report generation failed");return;}
  const url=URL.createObjectURL(await response.blob()); const a=document.createElement("a");a.href=url;a.download=`${row.module}-report.pdf`;a.click();URL.revokeObjectURL(url);
 }
 return <div className="space-y-6"><div><p className="text-sm text-violet-400">Document center</p><h1 className="mt-1 text-2xl font-semibold">Reports</h1></div>
 {loading&&<div className="flex items-center gap-2 text-sm text-slate-400"><LoaderCircle className="animate-spin" size={16}/>Loading reports...</div>}
 {status&&<p className="text-sm text-rose-400">{status}</p>}
 <section className="overflow-x-auto rounded-xl border border-white/8 bg-[#111425] p-5"><table className="w-full text-left text-sm"><thead className="text-xs uppercase text-slate-500"><tr><th className="pb-3">Module</th><th>Source</th><th>Created</th><th></th></tr></thead><tbody className="divide-y divide-white/5">{rows.map(row=><tr key={row.id}><td className="py-4">{row.module}</td><td>{row.filename || "Manual payload"}</td><td>{new Date(row.created_at).toLocaleString()}</td><td><button onClick={()=>download(row)} className="flex items-center gap-1 text-violet-400"><Download size={15}/>PDF</button></td></tr>)}</tbody></table>{!loading&&!rows.length&&!status&&<p className="py-6 text-sm text-slate-500">No saved analyses yet.</p>}</section>
 </div>
}
