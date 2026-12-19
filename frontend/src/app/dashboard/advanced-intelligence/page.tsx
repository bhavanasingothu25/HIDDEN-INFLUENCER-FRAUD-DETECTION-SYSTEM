"use client";

import { useState } from "react";
import { BarChart3, Download, LoaderCircle } from "lucide-react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export default function AdvancedIntelligencePage() {
  const [comparison, setComparison] = useState("{}");
  const [result, setResult] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function post(path: string, body: unknown) {
    const response = await fetch(`${API}${path}`, {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify(body),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Request failed");
    return data;
  }

  async function runComparison() {
    setLoading(true); setError(""); setResult("");
    try {
      const data = await post("/phase3/compare", JSON.parse(comparison));
      setResult(JSON.stringify(data, null, 2));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Comparison failed");
    } finally { setLoading(false); }
  }

  async function downloadReport() {
    setLoading(true); setError("");
    try {
      const payload = JSON.parse(comparison);
      const response = await fetch(`${API}/phase3/report/pdf`, {
        method:"POST", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({
          title:"Influencer Intelligence Report",
          overview:payload.influencers?.map((item:{name:string})=>item.name).join(", ") || "Not supplied",
          module_results:{comparison:"See supplied influencer comparison"},
          trust_score:"See supplied influencer values",
          explanation:"See module evidence and limitations",
          evidence:payload.influencers?.map((item:{name:string;evidence?:string[]})=>({name:item.name,evidence:item.evidence})),
          recommendations:"Run the comparison or recommendation endpoint for evidence-based recommendations",
          limitations:"Missing values are not treated as negative evidence."
        })
      });
      if (!response.ok) throw new Error("PDF report request failed");
      const blob=await response.blob();
      const url=URL.createObjectURL(blob);
      const link=document.createElement("a"); link.href=url; link.download="intelligence-report.pdf"; link.click();
      URL.revokeObjectURL(url);
    } catch(caught) { setError(caught instanceof Error ? caught.message : "PDF generation failed"); }
    finally { setLoading(false); }
  }

  return <div className="space-y-6">
    <div><p className="text-sm text-violet-400">Decision intelligence</p><h1 className="mt-1 text-2xl font-semibold">Advanced influencer intelligence</h1></div>
    <section className="grid gap-4 lg:grid-cols-2">
      <article className="rounded-xl border border-white/8 bg-[#111425] p-5">
        <h2 className="font-semibold">Influencer comparison</h2>
        <p className="mt-1 text-xs text-slate-500">Provide authorized/test numeric dimensions. Missing dimensions remain unavailable.</p>
        <textarea aria-label="Influencer comparison JSON" value={comparison} onChange={e=>setComparison(e.target.value)} rows={14} className="mt-4 w-full rounded-lg border border-white/10 bg-[#090c17] p-3 font-mono text-xs"/>
        <div className="mt-3 flex gap-2">
          <button onClick={runComparison} disabled={loading} className="flex items-center gap-2 rounded-lg bg-violet-600 px-4 py-2 text-sm">{loading?<LoaderCircle className="animate-spin" size={16}/>:<BarChart3 size={16}/>}Compare</button>
          <button onClick={downloadReport} disabled={loading} className="flex items-center gap-2 rounded-lg border border-white/10 px-4 py-2 text-sm"><Download size={16}/>PDF report</button>
        </div>
      </article>
      <article className="rounded-xl border border-white/8 bg-[#111425] p-5">
        <h2 className="font-semibold">Evidence-based result</h2>
        {error && <p className="mt-3 text-sm text-rose-400">{error}</p>}
        {result ? <pre className="mt-4 max-h-[520px] overflow-auto rounded-lg bg-[#090c17] p-4 text-xs text-slate-300">{result}</pre> : <p className="mt-4 text-sm text-slate-500">Run a comparison to view chart-ready dimensions, ranking and limitations.</p>}
      </article>
    </section>
  </div>;
}
