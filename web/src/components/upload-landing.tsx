"use client";

import { useState, type FormEvent } from "react";
import { Activity, ArrowUpRight, BarChart3, Bot, FileUp, MapPinned, Route, SlidersHorizontal } from "lucide-react";
import { Button } from "@/components/ui/button";
import { createUploadedForecast, type UploadedForecast } from "@/lib/upload-forecast";

export function DatasetUploadForm({ onUploaded, compact = false }: { onUploaded: (result: UploadedForecast) => void; compact?: boolean }) {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) { setError("Choose a CSV file first."); return; }
    setBusy(true);
    setError("");
    try {
      onUploaded(await createUploadedForecast(file));
      setFile(null);
      const input = document.getElementById(compact ? "replace-ticket-file" : "ticket-file") as HTMLInputElement | null;
      if (input) input.value = "";
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not process this dataset.");
    } finally {
      setBusy(false);
    }
  }

  return <form className={`panel forecast-upload ${compact ? "compact" : ""}`} onSubmit={submit}>
    <div className="forecast-upload-title"><FileUp size={23}/><div><span className="eyebrow">{compact ? "REPLACE DATASET" : "START HERE"}</span><h2>{compact ? "Upload a new file" : "Upload your ticket records"}</h2></div></div>
    <p>Use a UTF-8 CSV in the source ticket schema. It needs ticket dates, stations, locations, coordinates, violation types, and vehicle fields. At least 64 days and 100 valid Bengaluru tickets are required.</p>
    <div className="forecast-upload-controls"><input id={compact ? "replace-ticket-file" : "ticket-file"} aria-label="Ticket CSV" type="file" accept=".csv,text/csv" onChange={event => { setFile(event.target.files?.[0] || null); setError(""); }}/><Button type="submit" disabled={busy}>{busy ? "Preparing your site…" : "Build my dashboard"} <ArrowUpRight size={15}/></Button></div>
    <small>CSV up to 150 MB · Your upload is isolated from the bundled dataset and kept for this server session.</small>
    {error && <p className="error-text" role="alert">{error}</p>}
  </form>;
}

const features = [
  { icon: BarChart3, label: "Overview", detail: "Ticket volume, station coverage, and activity over time." },
  { icon: MapPinned, label: "Hotspot map", detail: "Where recorded violations and blind spots cluster." },
  { icon: Activity, label: "Forecast", detail: "Seven days of station and city ticket predictions." },
  { icon: SlidersHorizontal, label: "Priorities & scenarios", detail: "Rank places and test patrol capacity assumptions." },
  { icon: Route, label: "Patrol routes", detail: "Estimated itineraries under a shift and team budget." },
  { icon: Bot, label: "Backtest & Copilot", detail: "Check past rankings and ask questions grounded in your file." },
];

export default function UploadLanding({ onUploaded }: { onUploaded: (result: UploadedForecast) => void }) {
  return <div className="upload-landing"><header className="upload-masthead"><div className="brand-mark" aria-hidden="true"><span>T<b>.</b></span></div><div><strong>Tow&Order</strong><span>BENGALURU / TICKET INTELLIGENCE</span></div></header>
    <main className="upload-main"><div className="upload-intro"><span className="eyebrow">DATASET / 01</span><h1>Your records,<br/><em>the city in view.</em></h1><p>Tow&Order turns a parking ticket CSV into a working map, station rankings, patrol plans, a seven-day forecast, and a check against later recorded activity.</p></div>
      <DatasetUploadForm onUploaded={onUploaded}/>
      <section className="upload-preview" aria-labelledby="preview-title"><div className="section-heading"><div><span className="eyebrow">AFTER UPLOAD</span><h2 id="preview-title">What you can examine</h2></div></div><div className="upload-preview-grid">{features.map(({icon: Icon,label,detail},index)=><div className="upload-preview-item" key={label}><span>{String(index+1).padStart(2,"0")}</span><Icon size={20}/><h3>{label}</h3><p>{detail}</p></div>)}</div></section>
      <p className="upload-footnote">These outputs describe recorded ticket activity. Blind-spot and congestion impact scores are proxies; the route map is an estimate.</p>
    </main></div>;
}
