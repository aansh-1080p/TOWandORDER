"use client";

import { Fragment, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import dynamic from "next/dynamic";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Activity, ArrowUpRight, BarChart3, Bot, CalendarDays, Download, Gauge, Layers3, MapPinned, Menu, Radar, RotateCcw, Route, Settings2, ShieldCheck, SlidersHorizontal, X } from "lucide-react";
import { API, datasetHeaders, formatDate, formatNumber, getData, type Overview, type Zone } from "@/lib/api";
import { Button } from "@/components/ui/button";
import CopilotView from "@/components/copilot";
import PatrolPlanner from "@/components/patrol-planner";
import RankingBacktest from "@/components/ranking-backtest";
import HeroAtlas from "@/components/hero-atlas";
import ForecastWorkspace from "@/components/forecast-workspace";
import UploadLanding from "@/components/upload-landing";
import { UPLOAD_SESSION_KEY, type UploadedForecast } from "@/lib/upload-forecast";

const HotspotMap = dynamic(() => import("./hotspot-map"), { ssr: false, loading: () => <div className="map-loading">Loading interactive map…</div> });
type Section = "overview" | "explore" | "forecast" | "prioritize" | "simulator" | "planner" | "backtest" | "copilot";
const navigation = [
  { id: "overview", label: "Overview", icon: Gauge, group: "01 / OBSERVE" },
  { id: "explore", label: "Hotspot map", icon: MapPinned, group: "01 / OBSERVE" },
  { id: "forecast", label: "Forecast", icon: Activity, group: "01 / OBSERVE" },
  { id: "prioritize", label: "Priorities", icon: Radar, group: "02 / PLAN" },
  { id: "simulator", label: "Scenarios", icon: SlidersHorizontal, group: "02 / PLAN" },
  { id: "planner", label: "Patrol routes", icon: Route, group: "02 / PLAN" },
  { id: "backtest", label: "Backtest", icon: BarChart3, group: "03 / VERIFY" },
  { id: "copilot", label: "Ask Tow&Order", icon: Bot, group: "03 / VERIFY" },
] as const;
const title: Record<Section, string> = {
  overview: "Bengaluru, in tickets", explore: "Where pressure collects", forecast: "Recorded workload",
  prioritize: "Which places first", simulator: "Test a deployment", planner: "Patrol routes", backtest: "What held up", copilot: "Ask Tow&Order",
};
const subtitle: Record<Section, string> = {
  overview: "A field guide to the parking records, their blind spots, and the choices they support.",
  explore: "Inspect where recorded violations and blind spots concentrate.",
  forecast: "Seven-day workload estimates from the uploaded ticket records, by police station.",
  prioritize: "Compare explainable rankings and tune the impact policy.",
  simulator: "Explore coverage and assumption-based scenarios.",
  planner: "Build feasible patrol itineraries under a team and shift budget.",
  backtest: "Check rankings against later recorded ticket activity.",
  copilot: "Investigate a junction or patrol choice, then inspect the source behind each answer.",
};
const axis = { fill: "#68736b", fontSize: 11 };
const tipStyle = { background: "#fffdf7", border: "1px solid #a9b4a8", borderRadius: 3, color: "#23352e" };

function useData<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    if (!path) { setData(null); return; }
    let active = true;
    setData(null);
    getData<T>(path).then(d => { if (active) { setData(d); setError(""); } }).catch(e => { if (active) setError(String(e)); });
    return () => { active = false; };
  }, [path]);
  return { data, error };
}
function Empty({ error }: { error?: string }) {
  return <div className="empty"><Activity size={26} /><strong>{error ? "Could not load analytics" : "Loading analytics…"}</strong><span>{error ? `Start the FastAPI service at ${API}. ${error}` : "Reading the Tow&Order data artifacts."}</span></div>;
}
function Pill({ children, tone = "blue" }: { children: React.ReactNode; tone?: "blue" | "amber" | "green" }) { return <span className={`pill ${tone}`}>{children}</span>; }
function Metric({ label, value, detail, accent = "blue" }: { label: string; value: string; detail: string; accent?: string }) {
  return <div className={`metric accent-${accent}`}><div className="metric-label">{label}</div><div className="metric-value">{value}</div><div className="metric-detail">{detail}</div></div>;
}
function SectionHeader({ eyebrow, heading, aside }: { eyebrow: string; heading: string; aside?: React.ReactNode }) {
  return <div className="section-heading"><div><span className="eyebrow">{eyebrow}</span><h2>{heading}</h2></div>{aside}</div>;
}
function OverviewView({ overview }: { overview: Overview }) {
  const m = overview.meta;
  return <>
    <section className="hero">
      <div className="hero-content"><span className="hero-tag"><span className="hero-index">NO. 01</span> THE BENGALURU PARKING ATLAS</span><h2>At the curb,<br /><em>the city slows.</em></h2><p>Follow the ticket trail. Find the places it misses. Make a case for where a patrol should look next.</p><div className="hero-actions"><Button asChild><Link href="/explore">Open the map <ArrowUpRight size={17} /></Link></Button></div><span className="hero-period">OBSERVATION WINDOW&nbsp; / &nbsp;{formatDate(m.date_min)} — {formatDate(m.date_max)}</span></div>
      <div className="hero-visual"><HeroAtlas labels={overview.top_stations.map(station => station.police_station || "")}/><div className="hero-floating">FIG 01 <span/> {m.n_hotspots} high-impact cells</div></div>
    </section>
    {overview.historical && <div className="notice"><CalendarDays size={18}/><span><strong>Historical dataset:</strong> records run from {formatDate(m.date_min)} to {formatDate(m.date_max)}. The forecast covers {formatDate(overview.forecast_start)}–{formatDate(overview.forecast_end)}.</span></div>}
    <div className="metrics-grid"><Metric label="Recorded violations" value={formatNumber(m.total_violations)} detail="Across the historical dataset" accent="cyan"/><Metric label="High-impact cells" value={formatNumber(m.n_hotspots)} detail={`Of ${formatNumber(m.n_cells)} mapped cells`} accent="orange"/><Metric label="Police stations" value={String(m.n_stations)} detail="Across Bengaluru" accent="blue"/><Metric label="Evening device activity" value={`${m.debias_evening_exposure_pct}%`} detail="Of the observed daytime peak" accent="violet"/></div>
    <div className="content-grid two"><div className="panel"><SectionHeader eyebrow="CITY PULSE" heading="Violation activity by month"/><div className="chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={overview.monthly}><defs><linearGradient id="cityFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#ba4d32" stopOpacity={0.38}/><stop offset="100%" stopColor="#ba4d32" stopOpacity={0}/></linearGradient></defs><CartesianGrid stroke="#d6ded3" vertical={false}/><XAxis dataKey="month" tick={axis} tickLine={false} axisLine={false}/><YAxis tick={axis} tickLine={false} axisLine={false} width={45}/><Tooltip contentStyle={tipStyle}/><Area type="monotone" dataKey="n" name="Violations" stroke="#ba4d32" strokeWidth={3} fill="url(#cityFill)"/></AreaChart></ResponsiveContainer></div><p className="panel-note">Ticket counts reflect enforcement presence as well as violations.</p></div>
    <div className="panel"><SectionHeader eyebrow="DEPLOYMENT SIGNAL" heading="Highest blind-spot rankings" aside={<Link className="text-link" href="/prioritize">See all <ArrowUpRight size={15}/></Link>}/><div className="zone-list">{overview.top_stations.map((z,i)=><div className="zone-row" key={z.police_station}><span className="zone-num">{String(i+1).padStart(2,"0")}</span><div className="zone-name"><strong>{z.police_station}</strong><small>{formatNumber(z.violations)} recorded violations</small></div><div className="score"><strong>{z.blindspot_risk.toFixed(0)}</strong><small>blind-spot</small></div></div>)}</div></div></div>
    <div className="callout"><ShieldCheck size={22}/><div><strong>Tickets record enforcement as well as parking.</strong><p>Tow&Order predicts recorded ticket workload. Its impact and blind-spot rankings are proxies for where investigation may help; they are not measured traffic delay.</p></div></div>
  </>;
}
function ExploreView() {
  const [metric, setMetric] = useState<"PCIS" | "blindspot_risk">("PCIS");
  const [selected, setSelected] = useState<Zone | null>(null);
  const { data, error } = useData<Zone[]>(`/api/cells?metric=${metric}&limit=1800`);
  return <><div className="toolbar"><div className="segmented"><button className={metric === "PCIS" ? "active" : ""} onClick={()=>setMetric("PCIS")}>Impact score</button><button className={metric === "blindspot_risk" ? "active" : ""} onClick={()=>setMetric("blindspot_risk")}>Blind-spot score</button></div><Pill>H3 resolution 9</Pill></div>
    <div className="map-shell"><HotspotMap cells={data || []} metric={metric} onSelect={setSelected}/>{!data && <div className="map-overlay"><Empty error={error}/></div>}<div className="map-legend"><span>Lower</span><div/><span>Higher</span></div></div>
    <div className="content-grid map-details"><div className="panel"><SectionHeader eyebrow="SELECTED CELL" heading={selected ? selected.police_station || "Hotspot cell" : "Select a cell on the map"}/>{selected ? <><div className="selected-stats"><Metric label="Impact score" value={selected.PCIS.toFixed(0)} detail="Relative index" accent="cyan"/><Metric label="Blind-spot score" value={selected.blindspot_risk.toFixed(0)} detail="Relative index" accent="orange"/><Metric label="Recorded violations" value={formatNumber(selected.violations)} detail="In this H3 cell" accent="blue"/></div><p className="panel-note">{selected.junction_name && selected.junction_name !== "No Junction" ? `Nearest named junction: ${selected.junction_name}. ` : ""}Scores are relative to the cells in this dataset.</p></> : <p className="muted">Click a hexagon to inspect its scores and record count.</p>}</div><div className="panel aside-panel"><Layers3 size={24}/><h3>Read the map carefully</h3><p>High recorded counts may indicate intensive enforcement. The blind-spot layer adds a proxy for places with low evening ticket visibility; it has not been validated against measured traffic flow.</p></div></div>
  </>;
}
const defaultWeights = { V: .3, S: .2, L: .2, P: .2, T: .1 };
type Weights = typeof defaultWeights;
function PrioritizeView() {
  const [grain, setGrain] = useState<"station"|"junction">("station");
  const [metric, setMetric] = useState<"blindspot_risk"|"PCIS"|"gap_score">("blindspot_risk");
  const [weights, setWeights] = useState<Weights>(defaultWeights);
  const [scored, setScored] = useState<{ rows: (Zone & {PCIS_live:number})[] } | null>(null);
  const [scoreError, setScoreError] = useState("");
  const { data, error } = useData<Zone[]>(grain === "station" ? "/api/stations" : "/api/junctions");
  const rows = useMemo(()=>[...(data||[])].sort((a,b)=>(b[metric] ?? 0)-(a[metric] ?? 0)),[data,metric]);
  async function applyWeights() {
    setScoreError("");
    try { const r = await fetch(`${API}/api/score`, {method:"POST",headers:{"Content-Type":"application/json",...datasetHeaders()},body:JSON.stringify({grain,weights})}); if (!r.ok) throw new Error(`Scoring failed (${r.status})`); setScored(await r.json()); }
    catch(e) {setScoreError(String(e));}
  }
  useEffect(()=>{setScored(null)},[grain]);
  return <><div className="toolbar wrap"><div className="segmented"><button className={grain==="station"?"active":""} onClick={()=>setGrain("station")}>Police stations</button><button className={grain==="junction"?"active":""} onClick={()=>setGrain("junction")}>Junctions</button></div><select value={metric} onChange={e=>setMetric(e.target.value as typeof metric)} aria-label="Rank by"><option value="blindspot_risk">Blind-spot ranking</option><option value="PCIS">Impact score</option><option value="gap_score">Enforcement gap</option></select></div><div className="content-grid priority-grid"><div className="panel"><SectionHeader eyebrow="RANKED DEPLOYMENT" heading={`${grain === "station" ? "Stations" : "Junctions"} to investigate`} aside={<Pill tone="amber">Historical evidence</Pill>}/>{!data ? <Empty error={error}/> : <div className="table-wrap"><table><thead><tr><th>Rank</th><th>Location</th><th>Blind spot</th><th>Impact</th><th>Violations</th></tr></thead><tbody>{rows.slice(0,18).map((z,i)=><tr key={z.police_station||z.junction_name}><td className="rank">{String(i+1).padStart(2,"0")}</td><td><strong>{z.police_station||z.junction_name}</strong><small>{z.reason}</small></td><td><span className="table-score amber">{z.blindspot_risk.toFixed(0)}</span></td><td><span className="table-score">{z.PCIS.toFixed(0)}</span></td><td>{formatNumber(z.violations)}</td></tr>)}</tbody></table></div>}</div><div className="panel policy-panel"><SectionHeader eyebrow="POLICY STUDIO" heading="Tune the impact score"/><p className="muted">Adjust the five components, then calculate a new ranking. This preview does not change the original artifacts.</p>{([ ["V","Volume"],["S","Severity"],["L","Location"],["P","Peak overlap"],["T","Trend"] ] as const).map(([key,label])=><label className="range-row" key={key}><span>{label}<strong>{Math.round(weights[key]*100)}%</strong></span><input type="range" min="0" max="1" step="0.05" value={weights[key]} onChange={e=>setWeights({...weights,[key]:Number(e.target.value)})}/></label>)}<Button className="mt-4 w-full" onClick={applyWeights}>Calculate ranking</Button>{scoreError && <p className="error-text">{scoreError}</p>}{scored && <div className="preview-results"><h3>Reweighted top five</h3>{scored.rows.slice(0,5).map((r,i)=><div className="mini-row" key={i}><span>{r.police_station||r.junction_name}</span><strong>{r.PCIS_live.toFixed(0)}</strong></div>)}</div>}<p className="panel-note">Scores are normalized within each geographic level. They estimate relative impact, not measured traffic delay.</p></div></div></>;
}
function SimulatorView() {
  const { data, error } = useData<Zone[]>("/api/stations");
  const [units, setUnits] = useState(8);
  const [increase, setIncrease] = useState(25);
  const [elasticity, setElasticity] = useState(.4);
  const ranked = useMemo(()=>[...(data||[])].sort((a,b)=>b.PCIS*b.violations-a.PCIS*a.violations),[data]);
  const picked = ranked.slice(0,units);
  const totalImpact = ranked.reduce((s,z)=>s+z.PCIS*z.violations,0);
  const covered = picked.reduce((s,z)=>s+z.PCIS*z.violations,0);
  const ticketBase = picked.reduce((s,z)=>s+z.violations,0);
  const scenario = (e:number) => Math.round(ticketBase*increase/100*e);
  const curve = ranked.slice(0,24).map((_,i)=>({units:i+1,coverage:Math.round(100*ranked.slice(0,i+1).reduce((s,z)=>s+z.PCIS*z.violations,0)/(totalImpact||1))}));
  return <><div className="notice"><Settings2 size={18}/><span><strong>Planning scenario:</strong> coverage is calculated from historical scores. Estimated prevented tickets depend on an unvalidated deterrence assumption and are shown as a range.</span></div><div className="content-grid simulator-grid"><div className="panel controls-panel"><SectionHeader eyebrow="SCENARIO CONTROLS" heading="Set your capacity"/><label className="range-row"><span>Patrol units <strong>{units}</strong></span><input type="range" min="1" max="24" value={units} onChange={e=>setUnits(Number(e.target.value))}/></label><label className="range-row"><span>Enforcement increase <strong>{increase}%</strong></span><input type="range" min="0" max="100" step="5" value={increase} onChange={e=>setIncrease(Number(e.target.value))}/></label><label className="range-row"><span>Assumed deterrence <strong>{Math.round(elasticity*100)}%</strong></span><input type="range" min="0" max="1" step="0.05" value={elasticity} onChange={e=>setElasticity(Number(e.target.value))}/></label><p className="panel-note">Units are assigned to the highest PCIS × recorded volume stations, one unit per station. Travel times and shift schedules are not modeled.</p></div><div className="panel outcome-panel"><SectionHeader eyebrow="SCENARIO RESULT" heading="Impact covered"/>{!data ? <Empty error={error}/> : <><div className="big-number">{Math.round(100*covered/(totalImpact||1))}<span>%</span></div><div className="coverage-track"><i style={{width:`${100*covered/(totalImpact||1)}%`}}/></div><p className="muted">Share of this dataset’s PCIS-weighted recorded volume covered by the selected stations.</p><div className="scenario-ranges"><div><small>Low assumption</small><strong>{formatNumber(scenario(elasticity*.5))}</strong></div><div><small>Selected assumption</small><strong>{formatNumber(scenario(elasticity))}</strong></div><div><small>High assumption</small><strong>{formatNumber(scenario(Math.min(1,elasticity*1.5)))}</strong></div></div><p className="panel-note">These are illustrative ticket reductions, not measured or causal congestion benefits.</p></>}</div></div><div className="content-grid two"><div className="panel"><SectionHeader eyebrow="CAPACITY CURVE" heading="Coverage as units increase"/><div className="chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={curve}><defs><linearGradient id="coverageFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#3e6d58" stopOpacity={.3}/><stop offset="100%" stopColor="#3e6d58" stopOpacity={0}/></linearGradient></defs><CartesianGrid stroke="#d6ded3" vertical={false}/><XAxis dataKey="units" tick={axis} tickLine={false} axisLine={false}/><YAxis tick={axis} tickLine={false} axisLine={false} unit="%"/><Tooltip contentStyle={tipStyle}/><Area dataKey="coverage" stroke="#3e6d58" fill="url(#coverageFill)" strokeWidth={3}/></AreaChart></ResponsiveContainer></div></div><div className="panel"><SectionHeader eyebrow="SELECTED PLAN" heading={`${units} stations in focus`}/><div className="zone-list compact">{picked.map((z,i)=><div className="zone-row" key={z.police_station}><span className="zone-num">{String(i+1).padStart(2,"0")}</span><div className="zone-name"><strong>{z.police_station}</strong><small>{formatNumber(z.violations)} records</small></div><div className="score"><strong>{z.PCIS.toFixed(0)}</strong><small>PCIS</small></div></div>)}</div></div></div></>;
}
export default function Dashboard({ section: requested }: { section: string }) {
  const router = useRouter();
  const section = (navigation.some(x=>x.id===requested) ? requested : "overview") as Section;
  const [uploaded, setUploaded] = useState<UploadedForecast | null>(null);
  const [ready, setReady] = useState(false);
  const { data: overview, error } = useData<Overview>(uploaded ? `/api/overview?dataset=${uploaded.dataset_id}` : null);
  const [menuOpen, setMenuOpen] = useState(false);
  const pageNumber = String(navigation.findIndex(item => item.id === section) + 1).padStart(2, "0");
  useEffect(() => {
    const saved = window.sessionStorage.getItem(UPLOAD_SESSION_KEY);
    if (!saved) { setReady(true); return; }
    try {
      const parsed = JSON.parse(saved) as UploadedForecast;
      if (!parsed.dataset_id) throw new Error("Missing dataset ID");
      window.sessionStorage.setItem("tow-and-order-dataset-id", parsed.dataset_id);
      fetch(`${API}/api/health`, { headers: { "X-Tow-Order-Dataset": parsed.dataset_id } })
        .then(response => { if (response.ok) setUploaded(parsed); else { window.sessionStorage.removeItem(UPLOAD_SESSION_KEY); window.sessionStorage.removeItem("tow-and-order-dataset-id"); } })
        .catch(() => { window.sessionStorage.removeItem(UPLOAD_SESSION_KEY); window.sessionStorage.removeItem("tow-and-order-dataset-id"); })
        .finally(() => setReady(true));
    } catch {
      window.sessionStorage.removeItem(UPLOAD_SESSION_KEY);
      window.sessionStorage.removeItem("tow-and-order-dataset-id");
      setReady(true);
    }
  }, []);
  function activate(result: UploadedForecast) {
    window.sessionStorage.setItem(UPLOAD_SESSION_KEY, JSON.stringify(result));
    window.sessionStorage.setItem("tow-and-order-dataset-id", result.dataset_id);
    setUploaded(result);
    router.push("/forecast");
  }
  function startOver() {
    window.sessionStorage.removeItem(UPLOAD_SESSION_KEY);
    window.sessionStorage.removeItem("tow-and-order-dataset-id");
    setUploaded(null);
    setMenuOpen(false);
    router.push("/");
  }
  if (!ready) return <div className="upload-loading">Opening Tow&Order…</div>;
  if (!uploaded) return <UploadLanding onUploaded={activate}/>;
  return <div className="app-shell">
    <aside className={`sidebar ${menuOpen ? "open" : ""}`}>
      <div className="brand"><div className="brand-mark" aria-hidden="true"><span>T<b>.</b></span></div><div><strong>Tow&Order</strong><span>BENGALURU / FIELD ATLAS</span></div><button className="mobile-close" onClick={() => setMenuOpen(false)} aria-label="Close menu"><X size={20}/></button></div>
      <nav aria-label="Main navigation">{navigation.map((item, index) => { const Icon = item.icon; return <Fragment key={item.id}>{(index === 0 || navigation[index - 1].group !== item.group) && <div className="sidebar-label">{item.group}</div>}<Link href={item.id === "overview" ? "/" : `/${item.id}`} className={`nav-item ${section === item.id ? "active" : ""}`} onClick={() => setMenuOpen(false)}><Icon size={17}/><span>{item.label}</span><small>{String(index + 1).padStart(2, "0")}</small></Link></Fragment>; })}</nav>
      <div className="sidebar-bottom"><div className="sidebar-foot">12.97° N&nbsp; / &nbsp;77.59° E</div></div>
    </aside>
    <div className="main-area">
      <header className="topbar"><button className="menu-button" onClick={() => setMenuOpen(true)} aria-label="Open menu"><Menu size={21}/></button><div className="breadcrumb">TOW&ORDER <span>/</span> <strong>{title[section]}</strong></div><div className="topbar-right"><span className="dataset-tag"><span className="live-dot"/> UPLOADED DATASET</span><button className="new-dataset" onClick={startOver} aria-label="Start a new dataset"><RotateCcw size={13}/><span>New dataset</span></button><span className="topbar-edition">BLR&nbsp; / &nbsp;{pageNumber}</span></div></header>
      <main className="main-content"><div className="page-heading"><div><span className="eyebrow">FIELD SHEET &nbsp; {pageNumber} / {String(navigation.length).padStart(2, "0")}</span><h1>{title[section]}</h1><p>{subtitle[section]}</p></div>{overview && section !== "forecast" && <div className="date-chip"><CalendarDays size={16}/><span>Records to {formatDate(overview.meta.date_max)}</span></div>}</div>{!overview ? <Empty error={error}/> : section === "overview" ? <OverviewView overview={overview}/> : section === "explore" ? <ExploreView/> : section === "forecast" ? <ForecastWorkspace uploaded={uploaded} onUploaded={activate}/> : section === "prioritize" ? <PrioritizeView/> : section === "simulator" ? <SimulatorView/> : section === "planner" ? <PatrolPlanner/> : section === "backtest" ? <RankingBacktest/> : <CopilotView/>}</main>
      <footer className="footer"><span>TOW&ORDER / BENGALURU PARKING ATLAS</span><span>Uploaded records · {formatDate(uploaded.metadata.date_min)}–{formatDate(uploaded.metadata.date_max)}</span></footer>
    </div>
  </div>;
}
