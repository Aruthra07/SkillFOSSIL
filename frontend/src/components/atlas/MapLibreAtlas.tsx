"use client";

import React, { useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { BrassCompassIcon } from "@/components/heritage/EngravedIcons";

export interface AtlasMapMarker {
  id: string;
  label: string;
  sublabel?: string;
  latitude: number;
  longitude: number;
  tone?: "primary" | "nearby" | "stay" | "transit" | "gi";
}

export const MapLibreAtlas: React.FC<{
  center: [number, number]; // [lng, lat]
  zoom?: number;
  markers?: AtlasMapMarker[];
  routeCoordinates?: [number, number][]; // [[lng, lat], ...]
  geoJsonUrl?: string;
  selectedDistrict?: string;
  highlightGeoJson?: any;
  onSelectMapPoint?: (lat: number, lng: number) => void;
  onSelectMarker?: (marker: AtlasMapMarker) => void;
  onSelectDistrict?: (districtName: string, centroidLat?: number, centroidLng?: number) => void;
  heightClass?: string;
}> = ({
  center,
  zoom = 10,
  markers = [],
  routeCoordinates = [],
  geoJsonUrl,
  selectedDistrict,
  highlightGeoJson,
  onSelectMapPoint,
  onSelectMarker,
  onSelectDistrict,
  heightClass = "h-[460px]",
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markerRefs = useRef<maplibregl.Marker[]>([]);
  const onSelectDistrictRef = useRef(onSelectDistrict);
  onSelectDistrictRef.current = onSelectDistrict;
  const onSelectMapPointRef = useRef(onSelectMapPoint);
  onSelectMapPointRef.current = onSelectMapPoint;

  useEffect(() => {
    if (!containerRef.current) return;
    const styleUrl = process.env.NEXT_PUBLIC_MAPLIBRE_STYLE_URL;
    const map = new maplibregl.Map({
      container: containerRef.current,
      style: styleUrl || {
        version: 8,
        sources: {
          osm: {
            type: "raster",
            tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
            tileSize: 256,
            attribution: "&copy; OpenStreetMap contributors",
          },
        },
        layers: [
          {
            id: "osm-parchment",
            type: "raster",
            source: "osm",
            paint: {
              "raster-saturation": -0.35,
              "raster-contrast": 0.05,
              "raster-brightness-min": 0.08,
            },
          },
        ],
      },
      center,
      zoom,
    });

    map.addControl(new maplibregl.NavigationControl(), "top-right");
    map.on("click", (e) => {
      if (onSelectMapPointRef.current) {
        onSelectMapPointRef.current(e.lngLat.lat, e.lngLat.lng);
      }
    });

    mapRef.current = map;
    return () => {
      markerRefs.current.forEach((m) => m.remove());
      markerRefs.current = [];
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    map.flyTo({ center, zoom, essential: true, duration: 900 });
  }, [center[0], center[1], zoom]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    markerRefs.current.forEach((m) => m.remove());
    markerRefs.current = [];

    const colorByTone: Record<string, string> = {
      primary: "#713C37",
      gi: "#B28A45",
      nearby: "#45513A",
      stay: "#A65F43",
      transit: "#392419",
    };

    markers.forEach((mk) => {
      const el = document.createElement("button");
      el.type = "button";
      el.title = mk.label;
      el.style.width = mk.tone === "primary" ? "20px" : "14px";
      el.style.height = mk.tone === "primary" ? "20px" : "14px";
      el.style.borderRadius = "9999px";
      el.style.background = colorByTone[mk.tone || "nearby"] || "#713C37";
      el.style.border = "2px solid #F4E8CE";
      el.style.boxShadow = "0 2px 8px rgba(33,24,17,0.5)";
      el.style.cursor = "pointer";

      el.addEventListener("click", (ev) => {
        ev.stopPropagation();
        if (onSelectMarker) onSelectMarker(mk);
      });

      const popup = new maplibregl.Popup({ offset: 14 }).setHTML(
        `<div style="font-family:Georgia,serif;color:#211811;padding:2px 4px;">
          <strong style="color:#713C37;">${mk.label.replace(/</g, "&lt;")}</strong>
          ${mk.sublabel ? `<div style="font-size:11px;margin-top:2px;">${mk.sublabel.replace(/</g, "&lt;")}</div>` : ""}
        </div>`
      );

      const m = new maplibregl.Marker({ element: el })
        .setLngLat([mk.longitude, mk.latitude])
        .setPopup(popup)
        .addTo(map);
      markerRefs.current.push(m);
    });
  }, [markers, onSelectMarker]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    const applyRoute = () => {
      if (map.getLayer("heritage-route-line")) map.removeLayer("heritage-route-line");
      if (map.getSource("heritage-route")) map.removeSource("heritage-route");
      if (!routeCoordinates || routeCoordinates.length < 2) return;

      map.addSource("heritage-route", {
        type: "geojson",
        data: {
          type: "Feature",
          properties: {},
          geometry: { type: "LineString", coordinates: routeCoordinates },
        },
      });
      map.addLayer({
        id: "heritage-route-line",
        type: "line",
        source: "heritage-route",
        paint: {
          "line-color": "#713C37",
          "line-width": 4,
          "line-dasharray": [2, 1.2],
        },
      });
    };

    if (map.loaded()) applyRoute();
    else map.once("load", applyRoute);
  }, [routeCoordinates]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !geoJsonUrl) return;

    const applyGeoJson = () => {
      if (!map.getSource("tn-districts-src")) {
        map.addSource("tn-districts-src", {
          type: "geojson",
          data: geoJsonUrl,
        });
        map.addLayer({
          id: "tn-districts-fill",
          type: "fill",
          source: "tn-districts-src",
          paint: {
            "fill-color": "#B28A45",
            "fill-opacity": 0.14,
          },
        });
        map.addLayer({
          id: "tn-districts-line",
          type: "line",
          source: "tn-districts-src",
          paint: {
            "line-color": "#80603A",
            "line-width": 1.3,
            "line-opacity": 0.85,
          },
        });
        map.on("mouseenter", "tn-districts-fill", () => {
          map.getCanvas().style.cursor = "pointer";
        });
        map.on("mouseleave", "tn-districts-fill", () => {
          map.getCanvas().style.cursor = "";
        });
        map.on("click", "tn-districts-fill", (e) => {
          const feat = e.features && e.features[0];
          const props = (feat?.properties || {}) as Record<string, any>;
          const dt = String(props.dtname || "").trim();
          const cLat = props.centroid_lat !== undefined ? Number(props.centroid_lat) : e.lngLat.lat;
          const cLng = props.centroid_lng !== undefined ? Number(props.centroid_lng) : e.lngLat.lng;
          if (dt && onSelectDistrictRef.current) {
            onSelectDistrictRef.current(dt, cLat, cLng);
          }
        });
      }
    };

    if (map.loaded()) applyGeoJson();
    else map.once("load", applyGeoJson);
  }, [geoJsonUrl]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const applyDistrictHighlight = () => {
      if (!map.getLayer("tn-districts-fill")) return;
      if (selectedDistrict) {
        map.setPaintProperty("tn-districts-fill", "fill-color", [
          "case",
          ["==", ["get", "dtname"], selectedDistrict],
          "#8B4B34",
          "#B28A45",
        ]);
        map.setPaintProperty("tn-districts-fill", "fill-opacity", [
          "case",
          ["==", ["get", "dtname"], selectedDistrict],
          0.34,
          0.11,
        ]);
      } else {
        map.setPaintProperty("tn-districts-fill", "fill-color", "#B28A45");
        map.setPaintProperty("tn-districts-fill", "fill-opacity", 0.14);
      }
    };
    if (map.loaded()) applyDistrictHighlight();
    else map.once("load", applyDistrictHighlight);
  }, [selectedDistrict]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const applyZone = () => {
      if (map.getLayer("gi-zone-line")) map.removeLayer("gi-zone-line");
      if (map.getLayer("gi-zone-fill")) map.removeLayer("gi-zone-fill");
      if (map.getSource("gi-zone-src")) map.removeSource("gi-zone-src");
      if (!highlightGeoJson) return;

      map.addSource("gi-zone-src", { type: "geojson", data: highlightGeoJson });
      map.addLayer({
        id: "gi-zone-fill",
        type: "fill",
        source: "gi-zone-src",
        paint: { "fill-color": "#2B5B45", "fill-opacity": 0.22 },
      });
      map.addLayer({
        id: "gi-zone-line",
        type: "line",
        source: "gi-zone-src",
        paint: { "line-color": "#2B5B45", "line-width": 2.2, "line-dasharray": [2, 1] },
      });
    };
    if (map.loaded()) applyZone();
    else map.once("load", applyZone);
  }, [highlightGeoJson]);

  return (
    <div className="relative">
      <div
        ref={containerRef}
        className={`w-full border-2 border-[#80603A] engraved-border ${heightClass}`}
        aria-label="MapLibre Interactive Cultural Atlas"
      />
      <div className="pointer-events-none absolute left-3 top-3 flex items-center gap-2 border border-[#B28A45] bg-[#392419]/90 px-2.5 py-1 text-[11px] text-[#F4E8CE]">
        <BrassCompassIcon size={20} />
        <span className="font-annotation italic">
          {center[1].toFixed(3)}°N, {center[0].toFixed(3)}°E · Click map to inspect coordinates
        </span>
      </div>
    </div>
  );
};
