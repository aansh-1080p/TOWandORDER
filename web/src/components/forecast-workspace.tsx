"use client";

import { useMemo, useState } from "react";
import { ArrowDownToLine } from "lucide-react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatDate, formatNumber } from "@/lib/api";
import { type UploadedForecast } from "@/lib/upload-forecast";
import { Button } from "@/components/ui/button";
import { DatasetUploadForm } from "@/components/upload-landing";

const axis = { fill: "#68736b", fontSize: 11 };
const tipStyle = { background: "#fffdf7", border: "1px solid #a9b4a8", borderRadius: 3, color: "#23352e" };

function Metric({ label, value, detail }: { label: string; value: string; detail: string }) {
  return <div className="metric"><div className="metric-label">{label}</div><div className="metric-value">{value}</div><div className="metric-detail">{detail}</div></div>;
}

function downloadForecast(data: UploadedForecast) {
  const header = "police_station,date,predicted_tickets,range_low,range_high";
  const rows = data.series.filter(row => row.is_future).map(row =>
    [JSON.stringify(row.police_station), row.date.slice(0, 10), row.pred, row.p10, row.p90].join(",")
  );
  const url = URL.createObjectURL(new Blob([[header, ...rows].join("\n")], { type: "text/csv;charset=utf-8" }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `tow-and-order-forecast-${data.metadata.date_max}.csv`;
  anchor.click();
  URL.revokeObjectURL(url);
}

export default function ForecastWorkspace({ uploaded, onUploaded }: { uploaded: UploadedForecast; onUploaded: (result: UploadedForecast) => void }) {
  const [station, setStation] = useState("");
  const selected = station && uploaded.stations.includes(station) ? station : uploaded.top[0]?.police_station || uploaded.stations[0];
  const series = useMemo(() => uploaded.series.filter(row => row.police_station === selected), [uploaded, selected]);
  const lastObservedDate = series.filter(row => !row.is_future).at(-1)?.date;
  const chart = series.map(row => ({
    day: formatDate(row.date),
    observed: row.is_future ? null : row.pred,
    forecast: row.is_future || row.date === lastObservedDate ? row.pred : null,
    lower: row.is_future ? row.p10 : null,
    upper: row.is_future ? row.p90 : null,
  }));
  const start = uploaded.city[0]?.date || uploaded.metadata.date_max;
  const end = uploaded.city.at(-1)?.date || uploaded.metadata.date_max;

  return <>
    <DatasetUploadForm onUploaded={onUploaded} compact/>
    <div className="forecast-result-bar"><div><span className="eyebrow">UPLOADED DATASET</span><strong>{formatNumber(uploaded.metadata.valid_rows)} tickets · {uploaded.metadata.stations} stations · through {formatDate(uploaded.metadata.date_max)}</strong><small>{uploaded.metadata.excluded_rows ? `${formatNumber(uploaded.metadata.excluded_rows)} invalid rows excluded · ` : ""}Forecast: {formatDate(start)}–{formatDate(end)}</small></div><div className="forecast-result-actions"><Button type="button" variant="outline" onClick={() => downloadForecast(uploaded)}><ArrowDownToLine size={15}/> Download CSV</Button></div></div>
    <div className="section-heading forecast-evaluation-heading"><div><span className="eyebrow">TWO SEVEN-DAY HOLDOUTS</span><h2>Forecast accuracy</h2></div><p>Each test predicts a full week using earlier records only.</p></div>
    <div className="metrics-grid forecast-accuracy"><Metric label="MASE" value={uploaded.metrics.mase?.toFixed(2) ?? "—"} detail="Below 1 beats weekly naïve"/><Metric label="MAE" value={uploaded.metrics.mae_model.toFixed(2)} detail="Tickets off per station-day"/><Metric label="RMSE" value={uploaded.metrics.rmse?.toFixed(2) ?? "—"} detail="Penalizes larger misses"/><Metric label="WAPE" value={uploaded.metrics.wape_pct == null ? "—" : `${uploaded.metrics.wape_pct.toFixed(1)}%`} detail="Error / observed tickets"/><Metric label="Moving average MAE" value={uploaded.metrics.mae_baseline.toFixed(2)} detail="Same holdout weeks"/><Metric label="Validation sample" value={formatNumber(uploaded.metrics.validation_station_days)} detail="Station-days across two weeks"/></div>
    <p className="forecast-interval-note">{uploaded.metrics.baseline_gain_pct == null ? "Baseline comparison unavailable." : `${Math.abs(uploaded.metrics.baseline_gain_pct).toFixed(1)}% ${uploaded.metrics.baseline_gain_pct >= 0 ? "lower" : "higher"} MAE than the seven-day moving-average baseline.`} {uploaded.metrics.interval} Ticket counts reflect enforcement activity, not measured parking demand.</p>
    <div className="content-grid forecast-grid">
      <div className="panel"><div className="section-heading"><div><span className="eyebrow">STATION WORKLOAD</span><h2>Observed history and seven-day forecast</h2></div><select value={selected} onChange={event => setStation(event.target.value)} aria-label="Select police station">{uploaded.stations.map(name => <option key={name} value={name}>{name}</option>)}</select></div><div className="chart tall"><ResponsiveContainer width="100%" height="100%"><LineChart data={chart}><CartesianGrid stroke="#d6ded3" vertical={false}/><XAxis dataKey="day" tick={axis} tickLine={false} axisLine={false} minTickGap={28}/><YAxis tick={axis} tickLine={false} axisLine={false}/><Tooltip contentStyle={tipStyle}/><Line dataKey="observed" name="Recorded tickets" stroke="#3e6d58" dot={false} strokeWidth={2}/><Line dataKey="forecast" name="Predicted tickets" stroke="#ba4d32" dot={false} strokeWidth={2}/><Line dataKey="upper" name="Upper range" stroke="#a48a5d" dot={false} strokeDasharray="4 4"/><Line dataKey="lower" name="Lower range" stroke="#a48a5d" dot={false} strokeDasharray="4 4"/></LineChart></ResponsiveContainer></div><p className="panel-note">The red line starts at the last recorded count to show the handoff; its later points are predictions. Dashed lines show approximate ranges.</p></div>
      <div className="panel"><div className="section-heading"><div><span className="eyebrow">DAY AHEAD</span><h2>Top stations · {formatDate(start)}</h2></div></div><div className="zone-list">{uploaded.top.map((row,index) => <div className="zone-row" key={row.police_station}><span className="zone-num">{String(index+1).padStart(2,"0")}</span><div className="zone-name"><strong>{row.police_station}</strong><small>{Math.round(row.p10)}–{Math.round(row.p90)} range</small></div><div className="score"><strong>{Math.round(row.pred)}</strong><small>tickets</small></div></div>)}</div></div>
    </div>
    <div className="panel forecast-city"><div className="section-heading"><div><span className="eyebrow">CITY TOTAL</span><h2>Seven-day ticket forecast</h2></div></div><div className="table-wrap"><table><thead><tr><th>Date</th><th>Predicted tickets</th><th>Estimated range</th></tr></thead><tbody>{uploaded.city.map(row => <tr key={row.date}><td>{formatDate(row.date)}</td><td><strong>{formatNumber(Math.round(row.pred))}</strong></td><td>{formatNumber(Math.round(row.p10))}–{formatNumber(Math.round(row.p90))}</td></tr>)}</tbody></table></div><p className="panel-note">City totals sum the station forecasts. Ranges are approximate.</p></div>
  </>;
}
