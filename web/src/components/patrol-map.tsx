"use client";

import { useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";
import type { PatrolPlan } from "@/components/patrol-planner";
import "maplibre-gl/dist/maplibre-gl.css";

export default function PatrolMap({ plan }: { plan: PatrolPlan }) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<maplibregl.Map | null>(null);

  useEffect(() => {
    if (!container.current || map.current) return;
    const instance = new maplibregl.Map({
      container: container.current,
      style: "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
      center: [77.5946, 12.9716], zoom: 11, attributionControl: false,
    });
    instance.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    instance.addControl(new maplibregl.AttributionControl({ compact: true }), "bottom-right");
    map.current = instance;
    return () => { instance.remove(); map.current = null; };
  }, []);

  useEffect(() => {
    const instance = map.current;
    if (!instance) return;
    const draw = () => {
      const routeData = { type: "FeatureCollection" as const, features: plan.routes.filter(r => r.path.length > 1).map(r => ({
        type: "Feature" as const, properties: { color: r.color },
        geometry: { type: "LineString" as const, coordinates: r.path },
      })) };
      const stopData = { type: "FeatureCollection" as const, features: plan.routes.flatMap(r => r.stops.map(s => ({
        type: "Feature" as const, properties: { color: r.color, name: s.name, arrival: s.arrival },
        geometry: { type: "Point" as const, coordinates: [s.lon, s.lat] },
      }))) };
      if (!instance.getSource("patrol-routes")) {
        instance.addSource("patrol-routes", { type: "geojson", data: routeData });
        instance.addLayer({ id: "patrol-lines", type: "line", source: "patrol-routes",
          paint: { "line-color": ["get", "color"], "line-width": 4, "line-opacity": .85 } });
        instance.addSource("patrol-stops", { type: "geojson", data: stopData });
        instance.addLayer({ id: "patrol-points", type: "circle", source: "patrol-stops",
          paint: { "circle-radius": 7, "circle-color": ["get", "color"], "circle-stroke-width": 2, "circle-stroke-color": "#ffffff" } });
        instance.addSource("patrol-depot", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "Point", coordinates: [plan.depot.lon, plan.depot.lat] } } });
        instance.addLayer({ id: "patrol-depot-point", type: "circle", source: "patrol-depot",
          paint: { "circle-radius": 9, "circle-color": "#20332d", "circle-stroke-width": 3, "circle-stroke-color": "#fffdf7" } });
      } else {
        (instance.getSource("patrol-routes") as maplibregl.GeoJSONSource).setData(routeData);
        (instance.getSource("patrol-stops") as maplibregl.GeoJSONSource).setData(stopData);
      }
      const coords = plan.routes.flatMap(r => r.path);
      if (coords.length) {
        const bounds = new maplibregl.LngLatBounds();
        coords.forEach(c => bounds.extend(c as [number, number]));
        instance.fitBounds(bounds, { padding: 45, maxZoom: 12, duration: 0 });
      }
    };
    if (instance.isStyleLoaded()) draw(); else instance.once("load", draw);
    return () => { instance.off("load", draw); };
  }, [plan]);

  return <div className="patrol-map" ref={container} aria-label="Estimated patrol itineraries on the Bengaluru map"/>;
}
