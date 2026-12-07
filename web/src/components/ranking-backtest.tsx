"use client";

import { useEffect, useMemo, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Activity, ShieldAlert } from "lucide-react";
import { getData } from "@/lib/api";

type Weekly = { cutoff: string; test_end: string; method: string; precision_at_k: number;
  ticket_share_pct: number; selected: string[]; train_records: number; test_records: number };
type Backtest = { top_k: number; station_count: number; folds: number; data_start: string; data_end: string;
  summary: { method: string; mean_precision_at_k: number; mean_ticket_share_pct: number }[];
  weekly: Weekly[]; outcome: string; replay_note: string };
const colors: Record<string, string> = { "Recorded volume": "#315f4d", "Historical PCIS": "#ba4d32", "Blind-spot proxy": "#a47636" };

export default function RankingBacktest() {
  const [topK, setTopK] = useState(8);
  const [data, setData] = useState<Backtest | null>(null);
  const [error, setError] = useState("");
  const [selectedWeek, setSelectedWeek] = useState("");
  useEffect(() => {
    let active = true;
    getData<Backtest>(`/api/backtest?top_k=${topK}`).then(result => {
      if (active) { setData(result); setSelectedWeek(result.weekly[0]?.test_end || ""); setTopK(result.top_k); setError(""); }
    }).catch(reason => { if (active) setError(String(reason)); });
    return () => { active = false; };
  }, [topK]);
  const chart = useMemo(() => {
    if (!data) return [];
    const byWeek = new Map<string, Record<string, string | number>>();
    data.weekly.forEach(row => {
      const existing = byWeek.get(row.test_end) || { week: row.test_end };
      existing[row.method] = Math.round(row.precision_at_k * 100);
      byWeek.set(row.test_end, existing);
    });
    return [...byWeek.values()];
  }, [data]);
  const detail = data?.weekly.filter(row => row.test_end === selectedWeek) || [];
  const kOptions = data ? [...new Set([1, 2, 3, 5, 8, 10, data.station_count].filter(k => k <= data.station_count))].sort((a, b) => a - b) : [5, 8, 10];
  return <>
    <div className="notice"><ShieldAlert size={18}/><span><strong>What this tests:</strong> can a ranking identify stations with many tickets in the following seven days? Tickets depend on enforcement presence. The result does not measure traffic congestion or patrol effectiveness.</span></div>
    <div className="toolbar wrap"><label className="planner-select">Top stations evaluated<select value={topK} onChange={e=>setTopK(Number(e.target.value))}>{kOptions.map(k => <option value={k} key={k}>Top {k}</option>)}</select></label>{data && <span className="pill blue">{data.folds} rolling weeks · {data.data_start} to {data.data_end}</span>}</div>
    {error && <div className="empty"><Activity size={24}/><strong>Could not load backtest</strong><span>{error}</span></div>}
    {!data && !error && <div className="empty"><Activity size={24}/><strong>Replaying historical weeks…</strong></div>}
    {data && <><div className="backtest-cards">{data.summary.map(row => <div className="panel backtest-card" key={row.method} style={{borderTopColor:colors[row.method]}}><span className="eyebrow">{row.method}</span><strong>{Math.round(row.mean_precision_at_k * 100)}<small>%</small></strong><span>mean precision@{data.top_k}</span><p>{row.mean_ticket_share_pct}% of next-week recorded tickets in selected stations</p></div>)}</div>
      <div className="panel backtest-chart"><div className="section-heading"><div><span className="eyebrow">ROLLING ORIGIN</span><h2>Week-by-week precision@{data.top_k}</h2></div></div><div className="chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={chart}><CartesianGrid stroke="#d6ded3" vertical={false}/><XAxis dataKey="week" tick={{fill:"#68736b",fontSize:11}}/><YAxis domain={[0,100]} unit="%" tick={{fill:"#68736b",fontSize:11}}/><Tooltip contentStyle={{background:"#fffdf7",border:"1px solid #a9b4a8",borderRadius:3,color:"#20332d"}}/>{Object.entries(colors).map(([name,color])=><Line key={name} type="monotone" dataKey={name} stroke={color} strokeWidth={2.5} dot={{r:3}}/>)}</LineChart></ResponsiveContainer></div><div className="backtest-legend">{Object.entries(colors).map(([name,color])=><span key={name}><i style={{background:color}}/>{name}</span>)}</div></div>
      <div className="panel backtest-detail"><div className="section-heading"><div><span className="eyebrow">AUDIT A WEEK</span><h2>Selected stations</h2></div><select aria-label="Test week" value={selectedWeek} onChange={e=>setSelectedWeek(e.target.value)}>{[...new Set(data.weekly.map(row=>row.test_end))].map(week=><option value={week} key={week}>Week ending {week}</option>)}</select></div><div className="backtest-methods">{detail.map(row=><div key={row.method}><h3 style={{color:colors[row.method]}}>{row.method}</h3><p>Precision@{data.top_k}: {Math.round(row.precision_at_k*100)}% · ticket share: {row.ticket_share_pct}%</p><ol>{row.selected.map(station=><li key={station}>{station}</li>)}</ol></div>)}</div></div>
      <div className="panel backtest-notes"><h3>Read the result carefully</h3><p>Each weekly ranking uses records dated on or before its cutoff. The following seven days are held out. Historical PCIS is reconstructed from the five configured components using only past records.</p><p>{data.replay_note}</p><p>If recorded volume wins on this outcome, that is useful evidence: PCIS targets a broader impact proxy, while this test observes ticket volume. Do not claim a congestion improvement from this chart.</p></div>
    </>}
  </>;
}
