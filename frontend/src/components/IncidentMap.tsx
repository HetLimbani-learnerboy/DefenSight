import { useEffect, useRef } from "react";
import { Viewer, Cartesian3, Color, OpenStreetMapImageryProvider, EllipsoidTerrainProvider } from "cesium";
import type { Incident } from "../types";

type Props = { incidents: Incident[] };

export default function IncidentMap({ incidents }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const viewer = useRef<Viewer | null>(null);

  useEffect(() => {
    if (!container.current || viewer.current) return;
    const v = new Viewer(container.current, {
      imageryProvider: new OpenStreetMapImageryProvider({ url: "https://tile.openstreetmap.org/" }),
      terrainProvider: new EllipsoidTerrainProvider(),
      animation: false, timeline: false, baseLayerPicker: false,
      geocoder: true, homeButton: true, sceneModePicker: true,
      navigationHelpButton: false
    });
    viewer.current = v;
    return () => { if (viewer.current && !viewer.current.isDestroyed()) viewer.current.destroy(); viewer.current = null; };
  }, []);

  useEffect(() => {
    const v = viewer.current;
    if (!v) return;
    v.entities.removeAll();
    incidents.forEach((incident) => {
      v.entities.add({
        name: incident.title,
        position: Cartesian3.fromDegrees(incident.longitude, incident.latitude, 100),
        point: { pixelSize: 12, color: incident.severity === "critical" ? Color.RED : Color.ORANGE, outlineColor: Color.WHITE, outlineWidth: 2 },
        description: `${incident.category}<br/>Severity: ${incident.severity}<br/>Status: ${incident.assessment_status}`
      });
    });
  }, [incidents]);

  return <div className="map-shell"><div ref={container} className="cesium-map" /><div className="map-label">DEMO GEOGRAPHIC VIEW · Sample incident markers</div></div>;
}
