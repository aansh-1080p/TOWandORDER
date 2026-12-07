"use client";
import { useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";
import { MapLibreOverlay } from "@deck.gl/maplibre";
import { PolygonLayer } from "@deck.gl/layers";
import type { Zone } from "@/lib/api";
import "maplibre-gl/dist/maplibre-gl.css";

function color(value: number): [number, number, number, number] {
  if (value >= 75) return [181, 70, 45, 220];
  if (value >= 50) return [207, 126, 71, 215];
  if (value >= 25) return [207, 171, 100, 205];
  return [127, 154, 130, 175];
}
export default function HotspotMap({ cells, metric, onSelect }: { cells: Zone[]; metric: "PCIS" | "blindspot_risk"; onSelect: (zone: Zone) => void }) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<maplibregl.Map | null>(null);
  const overlay = useRef<MapLibreOverlay | null>(null);
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;
  useEffect(() => {
    if (!container.current || map.current) return;
    const m = new maplibregl.Map({
      container: container.current,
      style: "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
      center: [77.5946, 12.9716], zoom: 10.25, attributionControl: false,
    });
    m.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    m.addControl(new maplibregl.AttributionControl({ compact: true }), "bottom-right");
    const layer = new MapLibreOverlay({ layers: [] });
    m.addControl(layer as unknown as maplibregl.IControl);
    map.current = m;
    overlay.current = layer;
    return () => { m.remove(); map.current = null; overlay.current = null; };
  }, []);
  useEffect(() => {
    if (!overlay.current) return;
    overlay.current.setProps({ layers: [new PolygonLayer<Zone>({
      id: `cells-${metric}`, data: cells, getPolygon: d => d.polygon || [],
      getFillColor: d => color(d[metric]), pickable: true, autoHighlight: true,
      stroked: false, extruded: false,
      onClick: info => { if (info.object) onSelectRef.current(info.object); },
    })] });
  }, [cells, metric]);
  return <div className="map-canvas" ref={container} aria-label="Interactive Bengaluru hotspot map"/>;
}
