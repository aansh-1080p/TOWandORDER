"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { Route, Timer, Users } from "lucide-react";
import { API, datasetHeaders } from "@/lib/api";
import { Button } from "@/components/ui/button";

const PatrolMap = dynamic(() => import("./patrol-map"), { ssr: false, loading: () => <div className="map-loading">Loading route map…</div> });

export type PatrolPlan = {
  metric: "blindspot_risk" | "PCIS"; teams: number; shift_minutes: number; dwell_minutes: number;
  window: "morning" | "evening"; start_hour: number; end_hour: number; speed_kmh: number; circuity: number; candidates: number;
  depot: { name: string; lat: number; lon: number };
  optimized: { coverage_pct: number; stops: number; travel_and_visit_minutes: number };
  baseline: { coverage_pct: number; stops: number; travel_and_visit_minutes: number };
  gain_pct_points: number; travel_model: string;
  routes: { team: number; color: string; minutes: number; path: number[][];
    stops: { name: string; lat: number; lon: number; arrival: string; score: number; reward: number }[] }[];
};

export default function PatrolPlanner() {
  const [teams, setTeams] = useState(3);
  const [shift, setShift] = useState(180);
  const [dwell, setDwell] = useState(15);
  const [metric, setMetric] = useState<"blindspot_risk" | "PCIS">("blindspot_risk");
  const [window, setWindow] = useState<"morning" | "evening">("evening");
  const [plan, setPlan] = useState<PatrolPlan | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function calculate(input: { teams: number; shift: number; dwell: number; metric: string; window: string }) {
    setBusy(true); setError("");
    try {
      const response = await fetch(`${API}/api/patrol-plan`, { method: "POST", headers: { "Content-Type": "application/json", ...datasetHeaders() },
        body: JSON.stringify({ teams: input.teams, shift_minutes: input.shift, dwell_minutes: input.dwell, metric: input.metric, window: input.window }) });
      if (!response.ok) throw new Error(`Planner returned ${response.status}`);
      setPlan(await response.json() as PatrolPlan);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Could not calculate routes."); }
    finally { setBusy(false); }
  }
  useEffect(() => { void calculate({ teams: 3, shift: 180, dwell: 15, metric: "blindspot_risk", window: "evening" }); }, []);

  return <>
    <div className="notice"><Route size={18}/><span>Routes are an <strong>estimated planning exercise</strong>. Travel uses straight-line distance with a road-distance factor and fixed speed; lines on the map are illustrative, not turn-by-turn navigation.</span></div>
    <div className="content-grid planner-grid">
      <div className="panel controls-panel"><div className="section-heading"><div><span className="eyebrow">PATROL CAPACITY</span><h2>Plan a shift</h2></div></div>
        <label className="range-row"><span>Teams <strong>{teams}</strong></span><input type="range" min="1" max="8" value={teams} onChange={e=>setTeams(Number(e.target.value))}/></label>
        <label className="planner-select">Visit window<select value={window} onChange={e=>{const next=e.target.value as typeof window; setWindow(next); setShift(current=>Math.min(current,next==="morning"?180:240));}}><option value="morning">Morning · 08:00–11:00</option><option value="evening">Evening · 17:00–21:00</option></select></label>
        <label className="range-row"><span>Shift length <strong>{shift} min</strong></span><input type="range" min="60" max={window==="morning"?180:240} step="15" value={shift} onChange={e=>setShift(Number(e.target.value))}/></label>
        <label className="range-row"><span>Time at each stop <strong>{dwell} min</strong></span><input type="range" min="5" max="45" step="5" value={dwell} onChange={e=>setDwell(Number(e.target.value))}/></label>
        <label className="planner-select">Priority signal<select value={metric} onChange={e=>setMetric(e.target.value as typeof metric)}><option value="blindspot_risk">Blind-spot risk</option><option value="PCIS">Impact score (PCIS)</option></select></label>
        <Button className="w-full mt-4" disabled={busy} onClick={()=>void calculate({teams,shift,dwell,metric,window})}>{busy ? "Calculating…" : "Calculate routes"}</Button>
        {error && <p className="error-text" role="alert">{error}</p>}
        <p className="panel-note">Each team starts and ends at an assumed central Bengaluru depot. Stops must fit within the selected shift and visit window. The solver uses route-order improvement plus feasible insertions and swaps; a global optimum is not guaranteed.</p>
      </div>
      <div className="panel outcome-panel"><div className="section-heading"><div><span className="eyebrow">SAME-BUDGET COMPARISON</span><h2>Risk covered</h2></div></div>
        {plan ? <><div className="big-number">{plan.optimized.coverage_pct}<span>%</span></div><p className="muted">Of the weighted risk among {plan.candidates} candidate stations.</p><div className="planner-comparison"><div><small>Route plan</small><strong>{plan.optimized.coverage_pct}%</strong><span>{plan.optimized.stops} stops</span></div><div><small>Rank-order dispatch</small><strong>{plan.baseline.coverage_pct}%</strong><span>{plan.baseline.stops} stops</span></div></div><p className="panel-note">Gain: {plan.gain_pct_points.toFixed(1)} percentage points. Both plans obey the same team, visit, travel-estimate, and shift constraints. This measures score coverage, not prevented violations.</p></> : <p className="muted">Calculating a feasible plan…</p>}
      </div>
    </div>
    {plan && <><div className="panel patrol-map-panel"><div className="section-heading"><div><span className="eyebrow">ESTIMATED ITINERARIES</span><h2>Teams on the map</h2></div><span className="pill blue">{String(plan.start_hour).padStart(2,"0")}:00–{String(plan.end_hour).padStart(2,"0")}:00 visit window</span></div><PatrolMap plan={plan}/><p className="panel-note">{plan.travel_model} Shared depot: {plan.depot.name}. Route lines connect stops directly for display.</p></div>
      <div className="planner-routes">{plan.routes.map(route => <div className="panel planner-route" key={route.team}><div className="planner-route-head"><span style={{background:route.color}}/><div><strong>Team {route.team}</strong><small>{route.stops.length} stops · {route.minutes.toFixed(0)} of {plan.shift_minutes} min</small></div></div>{route.stops.length ? <ol>{route.stops.map(stop => <li key={stop.name}><span>{stop.arrival}</span><strong>{stop.name}</strong><small>{plan.metric === "PCIS" ? "PCIS" : "Blind spot"} {stop.score}</small></li>)}</ol> : <p className="muted">No feasible stop within the shift.</p>}</div>)}</div>
    </>}
  </>;
}
