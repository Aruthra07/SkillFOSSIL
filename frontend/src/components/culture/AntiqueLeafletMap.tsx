"use client";

import React, { useEffect, useRef } from "react";

export interface MapMarkerItem {
  id: string;
  title: string;
  subtitle: string;
  latitude: number;
  longitude: number;
  approximate?: boolean;
  href?: string;
}

export const AntiqueLeafletMap: React.FC<{
  markers: MapMarkerItem[];
  heightClass?: string;
}> = ({ markers, heightClass = "h-[380px]" }) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<any>(null);

  useEffect(() => {
    let cancelled = false;
    async function initMap() {
      if (!containerRef.current) return;
      const L = (await import("leaflet")).default;
      if (cancelled || !containerRef.current) return;

      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }

      const center: [number, number] =
        markers.length > 0 ? [markers[0].latitude, markers[0].longitude] : [11.5, 78.5];

      const map = L.map(containerRef.current, { scrollWheelZoom: false }).setView(center, 6);
      mapRef.current = map;

      L.tileLayer(
        process.env.NEXT_PUBLIC_MAP_TILE_URL || "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
        {
          attribution: "&copy; OpenStreetMap contributors",
          maxZoom: 18,
        }
      ).addTo(map);

      markers.forEach((m) => {
        const circle = L.circleMarker([m.latitude, m.longitude], {
          radius: 9,
          color: "#392419",
          weight: 2,
          fillColor: m.approximate ? "#B28A45" : "#713C37",
          fillOpacity: 0.88,
        }).addTo(map);

        const safeTitle = m.title.replace(/</g, "&lt;");
        const safeSub = m.subtitle.replace(/</g, "&lt;");
        const approxNote = m.approximate
          ? "<div style='font-size:11px;color:#80603A;margin-top:4px;'>Regional centroid (exact contributor address protected)</div>"
          : "";
        circle.bindPopup(
          `<div style="font-family:Georgia,serif;color:#211811;max-width:220px;">
            <strong style="color:#713C37;">${safeTitle}</strong>
            <div style="font-size:12px;margin-top:2px;">${safeSub}</div>
            ${approxNote}
          </div>`
        );
      });

      if (markers.length > 1) {
        const bounds = L.latLngBounds(markers.map((m) => [m.latitude, m.longitude]));
        map.fitBounds(bounds, { padding: [36, 36] });
      }
    }

    initMap();
    return () => {
      cancelled = true;
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, [markers]);

  return (
    <div className="space-y-2">
      <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
      <div
        ref={containerRef}
        className={`w-full border border-[#80603A] engraved-border ${heightClass}`}
        style={{ filter: "sepia(0.32) contrast(0.95) saturate(0.82)" }}
        aria-label="Interactive Heritage Cartography Map"
      />
      <p className="font-annotation text-xs italic text-[#392419]">
        Map tiles via OpenStreetMap. Private contributor locations are never plotted; regional markers show public or approximate archival coordinates.
      </p>
    </div>
  );
};
