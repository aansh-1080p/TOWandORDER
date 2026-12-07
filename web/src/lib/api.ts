export const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export type Meta = {
  total_violations: number; date_min: string; date_max: string; n_stations: number;
  n_junctions: number; n_cells: number; n_hotspots: number; repeat_share: number;
  severe_share: number; debias_evening_exposure_pct: number;
};
export type Metrics = { mae_model: number; improvement_pct: number; mase: number; precision_at_10: number; coverage_conformal_pct: number; best_model: string };
export type Zone = {
  police_station?: string; junction_name?: string; h3_r9?: string; lat: number; lon: number;
  polygon?: [number, number][];
  PCIS: number; blindspot_risk: number; gap_score?: number; violations: number;
  tier: string; peak_hour?: number; reason?: string;
  V?: number; S?: number; L?: number; P?: number; T?: number;
};
export type Overview = {
  meta: Meta; metrics: Metrics; forecast_start: string; forecast_end: string;
  historical: boolean; top_stations: Zone[];
  monthly: { month: string; n: number }[];
  violation_mix: { tags: string; n: number }[];
};
export type Forecast = {
  stations: string[]; selected: string;
  series: { date: string; pred: number; p10: number; p90: number; baseline: number; is_future: boolean }[];
  top: { police_station: string; date: string; pred: number; p10: number; p90: number }[];
  city: { date: string; pred: number; p10: number; p90: number }[];
};
export function datasetHeaders(): Record<string, string> {
  if (typeof window === "undefined") return {};
  const id = window.sessionStorage.getItem("tow-and-order-dataset-id");
  return id ? { "X-Tow-Order-Dataset": id } : {};
}
export async function getData<T>(path: string): Promise<T> {
  const response = await fetch(`${API}${path}`, { cache: "no-store", headers: datasetHeaders() });
  if (!response.ok) throw new Error(`API returned ${response.status}`);
  return response.json() as Promise<T>;
}
export const formatNumber = (n: number) => new Intl.NumberFormat("en-IN").format(n);
export const formatDate = (iso: string) => {
  const day = iso.slice(0, 10);
  return new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }).format(new Date(`${day}T00:00:00Z`));
};
