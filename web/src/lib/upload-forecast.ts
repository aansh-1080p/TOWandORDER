import { API, type Forecast } from "@/lib/api";

type Point = Forecast["series"][number];

export type UploadedForecast = {
  dataset_id: string;
  metadata: { rows: number; valid_rows: number; excluded_rows: number; stations: number; date_min: string; date_max: string };
  metrics: { mae_model: number; mae_baseline: number; mase: number | null; rmse: number;
    wape_pct: number | null; baseline_gain_pct: number | null; validation_station_days: number;
    interval: string; model: string };
  stations: string[];
  series: (Point & { police_station: string })[];
  top: Forecast["top"];
  city: Forecast["city"];
};

export const UPLOAD_SESSION_KEY = "tow-and-order-upload-forecast-v1";
export const MAX_UPLOAD_BYTES = 150 * 1024 * 1024;

export async function createUploadedForecast(file: File): Promise<UploadedForecast> {
  if (file.size > MAX_UPLOAD_BYTES) throw new Error("CSV exceeds the 150 MB upload limit.");
  const body = new FormData();
  body.append("file", file);
  const response = await fetch(`${API}/api/forecast/upload`, { method: "POST", body });
  const result = await response.json();
  if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : `Forecast failed (${response.status}).`);
  return result as UploadedForecast;
}
