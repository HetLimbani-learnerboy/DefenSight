import "cesium/Build/Cesium/Widgets/widgets.css";
import "../map.css";
import { useEffect, useMemo, useRef, useState } from "react";
import type { FormEvent, KeyboardEvent } from "react";
import {
  Activity,
  AlertTriangle,
  Building2,
  Compass,
  LocateFixed,
  LoaderCircle,
  Maximize,
  Minus,
  Mountain,
  Pause,
  Play,
  Plus,
  RotateCcw,
  Search,
  X,
} from "lucide-react";
import {
  CallbackProperty,
  Cartesian2,
  Cartesian3,
  CesiumTerrainProvider,
  Color,
  CustomDataSource,
  EllipsoidTerrainProvider,
  Entity,
  HeightReference,
  ImageryLayer,
  Ion,
  OpenStreetMapImageryProvider,
  ScreenSpaceEventHandler,
  ScreenSpaceEventType,
  Viewer,
  createOsmBuildingsAsync,
} from "cesium";
import type { Cesium3DTileset } from "cesium";
import type { Incident } from "../types";
import {
  searchIndiaLocations,
  type GeocodingResult,
} from "../services/geocodingService";

type Props = {
  incidents: Incident[];
  reviewId?: string | null;
  sample?: boolean;
  apiError?: string;
  onRefresh: () => void;
};

type Layers = {
  imagery: boolean;
  incidents: boolean;
  affectedArea: boolean;
  terrain: boolean;
  buildings: boolean;
};

type Severity = Incident["severity"];

type DemoPolygonFeature = {
  type: "Feature";
  properties: { label: string; source: string };
  geometry: {
    type: "Polygon";
    coordinates: number[][][];
  };
};

const INDIA_VIEW = {
  longitude: 82.5,
  latitude: 22.5,
  height: 6_700_000,
};

const SEVERITIES: Severity[] = ["critical", "high", "medium", "low"];
const SEVERITY_COLORS: Record<Severity, Color> = {
  critical: Color.fromCssColorString("#ff4d5e"),
  high: Color.fromCssColorString("#ff922f"),
  medium: Color.fromCssColorString("#ffd43b"),
  low: Color.fromCssColorString("#48d597"),
};
const SEVERITY_LABELS: Record<Severity, string> = {
  critical: "Critical",
  high: "High",
  medium: "Medium",
  low: "Low",
};
const DEMO_TIMELINE = [
  { label: "Initial observation", assessment: "Unassessed (sample)" },
  { label: "Sample review", assessment: "Under review (sample)" },
  { label: "Assessment checkpoint", assessment: "Verified (sample)" },
  { label: "Demo closeout", assessment: "Closed (sample)" },
];

function isValidIncident(incident: Incident): boolean {
  return (
    Number.isFinite(incident.latitude) &&
    incident.latitude >= -90 &&
    incident.latitude <= 90 &&
    Number.isFinite(incident.longitude) &&
    incident.longitude >= -180 &&
    incident.longitude <= 180
  );
}

function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (character) => {
    const entities: Record<string, string> = {
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    };
    return entities[character];
  });
}

function createIllustrativePolygon(incident: Incident): DemoPolygonFeature {
  const latitudeOffset = 0.12;
  const longitudeOffset = 0.14;
  const west = incident.longitude - longitudeOffset;
  const east = incident.longitude + longitudeOffset;
  const south = Math.max(-89.8, incident.latitude - latitudeOffset);
  const north = Math.min(89.8, incident.latitude + latitudeOffset);

  return {
    type: "Feature",
    properties: {
      label: "Illustrative sample perimeter",
      source: "Generated for demonstration; not an assessed boundary",
    },
    geometry: {
      type: "Polygon",
      coordinates: [[
        [west, south],
        [east, south],
        [east, north],
        [west, north],
        [west, south],
      ]],
    },
  };
}

function getPickedEntityId(picked: unknown): string | undefined {
  if (typeof picked !== "object" || picked === null || !("id" in picked)) {
    return undefined;
  }

  const id = picked.id;
  if (id instanceof Entity) return id.id;
  return typeof id === "string" ? id : undefined;
}

function formatCoordinates(latitude: number, longitude: number): string {
  return `${Math.abs(latitude).toFixed(3)}°${latitude < 0 ? "S" : "N"} · ${Math.abs(longitude).toFixed(3)}°${longitude < 0 ? "W" : "E"}`;
}

export default function IncidentMap({ incidents, apiError, onRefresh, reviewId, sample }: Props) {
  const workspace = useRef<HTMLDivElement>(null);
  const mapContainer = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<Viewer | null>(null);
  const incidentSourceRef = useRef<CustomDataSource | null>(null);
  const areaSourceRef = useRef<CustomDataSource | null>(null);
  const buildingsRef = useRef<Cesium3DTileset | null>(null);
  const incidentsRef = useRef<Incident[]>([]);
  const selectedIdRef = useRef<string | null>(null);
  const timelinePlayingRef = useRef(false);
  const timelineStepRef = useRef(0);
  const lastGeocodeRequestRef = useRef(0);

  const [selectedIncidentId, setSelectedIncidentId] = useState<string | null>(null);
  const [layers, setLayers] = useState<Layers>({
    imagery: true,
    incidents: true,
    affectedArea: false,
    terrain: false,
    buildings: false,
  });
  const [severityFilter, setSeverityFilter] = useState<Record<Severity, boolean>>({
    critical: true,
    high: true,
    medium: true,
    low: true,
  });
  const [cameraPosition, setCameraPosition] = useState({
    latitude: INDIA_VIEW.latitude,
    longitude: INDIA_VIEW.longitude,
    height: INDIA_VIEW.height,
    heading: 0,
  });
  const [searchText, setSearchText] = useState("");
  const [searchResults, setSearchResults] = useState<GeocodingResult[]>([]);
  const [searchBusy, setSearchBusy] = useState(false);
  const [searchError, setSearchError] = useState("");
  const [terrainStatus, setTerrainStatus] = useState("Off");
  const [buildingsStatus, setBuildingsStatus] = useState("Off");
  const [layerError, setLayerError] = useState("");
  const [timelineStep, setTimelineStep] = useState(0);
  const [timelinePlaying, setTimelinePlaying] = useState(false);
  const [fullscreen, setFullscreen] = useState(false);

  const ionToken = import.meta.env.VITE_CESIUM_ION_TOKEN?.trim() ?? "";
  const validIncidents = useMemo(
    () => incidents.filter(isValidIncident),
    [incidents],
  );
  const invalidIncidentCount = incidents.length - validIncidents.length;
  const selectedIncident =
    validIncidents.find((incident) => incident.id === selectedIncidentId) ?? null;
  const visibleIncidents = useMemo(
    () => validIncidents.filter(
      (incident) => layers.incidents && severityFilter[incident.severity],
    ),
    [validIncidents, layers.incidents, severityFilter],
  );

  incidentsRef.current = validIncidents;
  selectedIdRef.current = selectedIncidentId;
  timelinePlayingRef.current = timelinePlaying;
  timelineStepRef.current = timelineStep;

  useEffect(() => {
    if (!mapContainer.current) return;

    if (ionToken) Ion.defaultAccessToken = ionToken;

    const viewer = new Viewer(mapContainer.current, {
      baseLayer: new ImageryLayer(
        new OpenStreetMapImageryProvider({
          url: "https://tile.openstreetmap.org/",
        }),
      ),
      terrainProvider: new EllipsoidTerrainProvider(),
      animation: false,
      timeline: false,
      baseLayerPicker: false,
      geocoder: false,
      homeButton: false,
      sceneModePicker: false,
      navigationHelpButton: false,
      fullscreenButton: false,
      infoBox: false,
      selectionIndicator: false,
    });

    viewer.scene.screenSpaceCameraController.enableRotate = true;
    viewer.scene.screenSpaceCameraController.enableTilt = true;
    viewer.scene.screenSpaceCameraController.enableZoom = true;
    viewer.scene.screenSpaceCameraController.enableLook = true;
    viewer.scene.screenSpaceCameraController.minimumZoomDistance = 35_000;
    viewer.scene.screenSpaceCameraController.maximumZoomDistance = 25_000_000;
    viewer.camera.setView({
      destination: Cartesian3.fromDegrees(
        INDIA_VIEW.longitude,
        INDIA_VIEW.latitude,
        INDIA_VIEW.height,
      ),
      orientation: {
        heading: 0,
        pitch: -Math.PI / 2 + 0.15,
        roll: 0,
      },
    });

    const incidentSource = new CustomDataSource("DefenSight incidents");
    incidentSource.clustering.enabled = true;
    incidentSource.clustering.pixelRange = 48;
    incidentSource.clustering.minimumClusterSize = 4;
    void viewer.dataSources.add(incidentSource);
    incidentSourceRef.current = incidentSource;

    const areaSource = new CustomDataSource("Illustrative incident areas");
    void viewer.dataSources.add(areaSource);
    areaSourceRef.current = areaSource;

    const clickHandler = new ScreenSpaceEventHandler(viewer.scene.canvas);
    clickHandler.setInputAction(
      (movement: { position: Cartesian2 }) => {
        const pickedId = getPickedEntityId(
          viewer.scene.pick(movement.position),
        );
        const incident = incidentsRef.current.find(
          (item) => item.id === pickedId,
        );

        if (!incident) {
          setSelectedIncidentId(null);
          viewer.selectedEntity = undefined;
          return;
        }

        setSelectedIncidentId(incident.id);
        const entity = incidentSource.entities.getById(incident.id);
        if (entity) viewer.selectedEntity = entity;
        viewer.camera.flyTo({
          destination: Cartesian3.fromDegrees(
            incident.longitude,
            incident.latitude,
            380_000,
          ),
          orientation: { heading: 0, pitch: -Math.PI / 4, roll: 0 },
          duration: 1.8,
        });
      },
      ScreenSpaceEventType.LEFT_CLICK,
    );

    const cameraTimer = window.setInterval(() => {
      if (viewer.isDestroyed()) return;
      const position = viewer.camera.positionCartographic;
      setCameraPosition({
        latitude: (position.latitude * 180) / Math.PI,
        longitude: (position.longitude * 180) / Math.PI,
        height: position.height,
        heading: viewer.camera.heading,
      });
    }, 500);

    const fullscreenListener = () => {
      setFullscreen(document.fullscreenElement === workspace.current);
    };
    const resizeListener = () => {
      if (!viewer.isDestroyed()) viewer.forceResize();
    };
    document.addEventListener("fullscreenchange", fullscreenListener);
    window.addEventListener("resize", resizeListener);

    viewerRef.current = viewer;
    return () => {
      window.clearInterval(cameraTimer);
      document.removeEventListener("fullscreenchange", fullscreenListener);
      window.removeEventListener("resize", resizeListener);
      clickHandler.destroy();
      incidentSourceRef.current = null;
      areaSourceRef.current = null;
      buildingsRef.current = null;
      if (!viewer.isDestroyed()) viewer.destroy();
      viewerRef.current = null;
    };
  }, [ionToken]);

  useEffect(() => {
    const viewer = viewerRef.current;
    const source = incidentSourceRef.current;
    if (!viewer || !source || viewer.isDestroyed()) return;

    source.entities.removeAll();
    source.clustering.enabled = visibleIncidents.length >= 100;
    for (const incident of visibleIncidents) {
      const color = SEVERITY_COLORS[incident.severity];
      source.entities.add({
        id: incident.id,
        name: incident.title,
        position: Cartesian3.fromDegrees(
          incident.longitude,
          incident.latitude,
        ),
        point: {
          pixelSize: new CallbackProperty(() => {
            const isSelected = selectedIdRef.current === incident.id;
            const baseSize = isSelected ? 16 : 11;
            if (!timelinePlayingRef.current) return baseSize;
            const pulse =
              (Math.sin(Date.now() / 260 + timelineStepRef.current) + 1) * 2;
            return baseSize + pulse;
          }, false),
          color,
          outlineColor: Color.WHITE,
          outlineWidth: 2,
          heightReference: HeightReference.CLAMP_TO_GROUND,
        },
        label: {
          text: incident.title,
          show: new CallbackProperty(
            () => selectedIdRef.current === incident.id,
            false,
          ),
          font: "13px sans-serif",
          fillColor: Color.WHITE,
          outlineColor: Color.BLACK,
          outlineWidth: 3,
          style: 2,
          pixelOffset: new Cartesian2(0, -25),
          heightReference: HeightReference.CLAMP_TO_GROUND,
        },
        description: `
          <div style="padding:10px">
            <h3>${escapeHtml(incident.title)}</h3>
            <p><b>Category:</b> ${escapeHtml(incident.category)}</p>
            <p><b>Severity:</b> ${SEVERITY_LABELS[incident.severity]}</p>
            <p><b>Assessment:</b> ${escapeHtml(incident.assessment_status.replace(/_/g, " "))}</p>
            <p><b>Coordinates:</b> ${incident.latitude.toFixed(5)}, ${incident.longitude.toFixed(5)}</p>
          </div>
        `,
      });
    }

    const activeSelection = selectedIdRef.current;
    const stillVisible = visibleIncidents.some(
      (incident) => incident.id === activeSelection,
    );
    if (activeSelection && !stillVisible) {
      setSelectedIncidentId(null);
      viewer.selectedEntity = undefined;
    }
  }, [visibleIncidents]);

  // Center a dashboard deep link once, even if incident data arrives after the viewer.
  const focused = useRef<string | null>(null);
  useEffect(() => {
    if (!reviewId) {
      focused.current = null;
      return;
    }
    const viewer = viewerRef.current;
    const target = validIncidents.find(item => item.id === reviewId);
    if (!target || !viewer || viewer.isDestroyed() || focused.current === reviewId) return;
    focused.current = reviewId;
    setSelectedIncidentId(reviewId);
    viewer.selectedEntity = incidentSourceRef.current?.entities.getById(reviewId);
    viewer.camera.setView({
      destination: Cartesian3.fromDegrees(target.longitude, target.latitude, 380_000),
      orientation: { heading: 0, pitch: -Math.PI / 2, roll: 0 },
    });
    return () => { if (viewer.isDestroyed()) focused.current = null; };
  }, [reviewId, validIncidents]);

  useEffect(() => {
    const viewer = viewerRef.current;
    const source = areaSourceRef.current;
    if (!viewer || !source || viewer.isDestroyed()) return;

    source.entities.removeAll();
    if (!layers.affectedArea || !selectedIncident) return;

    const color = SEVERITY_COLORS[selectedIncident.severity];
    source.entities.add({
      id: `sample-radius-${selectedIncident.id}`,
      name: "Illustrative 25 km radius",
      position: Cartesian3.fromDegrees(
        selectedIncident.longitude,
        selectedIncident.latitude,
      ),
      ellipse: {
        semiMajorAxis: 25_000,
        semiMinorAxis: 25_000,
        material: color.withAlpha(0.12),
        outline: true,
        outlineColor: color.withAlpha(0.8),
        outlineWidth: 2,
        heightReference: HeightReference.CLAMP_TO_GROUND,
      },
    });

    const polygon = createIllustrativePolygon(selectedIncident);
    const ring = polygon.geometry.coordinates[0];
    source.entities.add({
      id: `sample-polygon-${selectedIncident.id}`,
      name: polygon.properties.label,
      polygon: {
        hierarchy: Cartesian3.fromDegreesArray(ring.flat()),
        material: color.withAlpha(0.08),
        outline: true,
        outlineColor: color.withAlpha(0.6),
        heightReference: HeightReference.CLAMP_TO_GROUND,
      },
    });
  }, [layers.affectedArea, selectedIncident]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || viewer.isDestroyed()) return;
    const imageryLayer = viewer.imageryLayers.get(0);
    if (imageryLayer) imageryLayer.show = layers.imagery;
  }, [layers.imagery]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || viewer.isDestroyed()) return;
    let cancelled = false;

    if (!layers.terrain) {
      viewer.terrainProvider = new EllipsoidTerrainProvider();
      setTerrainStatus(ionToken ? "Off" : "Needs ion token");
      return;
    }

    setLayerError("");
    setTerrainStatus("Loading");
    void CesiumTerrainProvider.fromIonAssetId(1)
      .then((provider) => {
        if (cancelled || viewer.isDestroyed()) return;
        viewer.terrainProvider = provider;
        setTerrainStatus("Active");
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        setLayers((current) => ({ ...current, terrain: false }));
        setTerrainStatus("Unavailable");
        setLayerError(
          `Cesium World Terrain could not be loaded: ${error instanceof Error ? error.message : "request failed"}`,
        );
      });

    return () => {
      cancelled = true;
    };
  }, [ionToken, layers.terrain]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || viewer.isDestroyed()) return;
    let cancelled = false;

    if (!layers.buildings) {
      setBuildingsStatus(ionToken ? "Off" : "Needs ion token");
      return;
    }

    setLayerError("");
    setBuildingsStatus("Loading");
    let pendingTileset: Cesium3DTileset | null = null;
    void createOsmBuildingsAsync()
      .then((tileset) => {
        pendingTileset = tileset;
        if (cancelled || viewer.isDestroyed()) {
          if (!tileset.isDestroyed()) tileset.destroy();
          return;
        }
        viewer.scene.primitives.add(tileset);
        buildingsRef.current = tileset;
        setBuildingsStatus("Active");
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        setLayers((current) => ({ ...current, buildings: false }));
        setBuildingsStatus("Unavailable");
        setLayerError(
          `Cesium OSM Buildings could not be loaded: ${error instanceof Error ? error.message : "request failed"}`,
        );
      });

    return () => {
      cancelled = true;
      if (pendingTileset && !pendingTileset.isDestroyed()) {
        viewer.scene.primitives.remove(pendingTileset);
      }
      if (buildingsRef.current === pendingTileset) {
        buildingsRef.current = null;
      }
    };
  }, [ionToken, layers.buildings]);

  useEffect(() => {
    const query = searchText.trim();
    if (query.length < 3) {
      setSearchResults([]);
      setSearchError("");
      setSearchBusy(false);
      return;
    }

    const controller = new AbortController();
    const delay = Math.max(
      550,
      1_000 - (Date.now() - lastGeocodeRequestRef.current),
    );
    const timer = window.setTimeout(() => {
      lastGeocodeRequestRef.current = Date.now();
      setSearchBusy(true);
      setSearchError("");
      void searchIndiaLocations(query, controller.signal)
        .then((results) => {
          if (!controller.signal.aborted) setSearchResults(results);
        })
        .catch((error: unknown) => {
          if (controller.signal.aborted) return;
          setSearchError(
            error instanceof Error ? error.message : "Location search failed",
          );
          setSearchResults([]);
        })
        .finally(() => {
          if (!controller.signal.aborted) setSearchBusy(false);
        });
    }, delay);

    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [searchText]);

  useEffect(() => {
    if (!timelinePlaying) return;
    const timer = window.setInterval(() => {
      setTimelineStep((current) => (current + 1) % DEMO_TIMELINE.length);
    }, 1_400);
    return () => window.clearInterval(timer);
  }, [timelinePlaying]);

  function setLayer<K extends keyof Layers>(key: K, enabled: boolean) {
    setLayers((current) => ({ ...current, [key]: enabled }));
  }

  function flyToIndia() {
    const viewer = viewerRef.current;
    if (!viewer || viewer.isDestroyed()) return;
    setSelectedIncidentId(null);
    viewer.selectedEntity = undefined;
    viewer.camera.flyTo({
      destination: Cartesian3.fromDegrees(
        INDIA_VIEW.longitude,
        INDIA_VIEW.latitude,
        INDIA_VIEW.height,
      ),
      orientation: { heading: 0, pitch: -Math.PI / 2 + 0.15, roll: 0 },
      duration: 2.2,
    });
  }

  function chooseLocation(location: GeocodingResult) {
    const viewer = viewerRef.current;
    if (!viewer || viewer.isDestroyed()) return;

    const isLargeRegion = ["state", "county", "administrative"].includes(
      location.category,
    );
    viewer.camera.flyTo({
      destination: Cartesian3.fromDegrees(
        location.longitude,
        location.latitude,
        isLargeRegion ? 600_000 : 150_000,
      ),
      orientation: { heading: 0, pitch: -Math.PI / 3, roll: 0 },
      duration: 2,
    });
    setSelectedIncidentId(null);
    viewer.selectedEntity = undefined;
    setSearchText(location.name.split(",")[0]);
    setSearchResults([]);
  }

  function zoom(direction: "in" | "out") {
    const viewer = viewerRef.current;
    if (!viewer || viewer.isDestroyed()) return;
    const height = viewer.camera.positionCartographic.height;
    const step = Math.max(1_000, Math.min(height * 0.25, 1_200_000));
    if (direction === "in") {
      viewer.camera.zoomIn(Math.min(step, Math.max(0, height - 35_000)));
    } else {
      viewer.camera.zoomOut(Math.min(step, Math.max(0, 25_000_000 - height)));
    }
  }

  function resetCompass() {
    const viewer = viewerRef.current;
    if (!viewer || viewer.isDestroyed()) return;
    viewer.camera.flyTo({
      destination: Cartesian3.clone(viewer.camera.position),
      orientation: {
        heading: 0,
        pitch: viewer.camera.pitch,
        roll: 0,
      },
      duration: 0.7,
    });
  }

  async function toggleFullscreen() {
    const element = workspace.current;
    if (!element) return;
    try {
      if (document.fullscreenElement) {
        await document.exitFullscreen();
      } else {
        await element.requestFullscreen();
      }
    } catch (error) {
      setLayerError(
        `Fullscreen is unavailable: ${error instanceof Error ? error.message : "browser rejected the request"}`,
      );
    }
  }

  function handleMapKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (
      event.target instanceof HTMLInputElement ||
      event.target instanceof HTMLButtonElement
    ) {
      return;
    }
    const viewer = viewerRef.current;
    if (!viewer || viewer.isDestroyed()) return;

    const camera = viewer.camera;
    const step = Math.max(0.025, camera.positionCartographic.height / 80_000_000);
    switch (event.key) {
      case "ArrowLeft":
        camera.rotateLeft(step);
        break;
      case "ArrowRight":
        camera.rotateRight(step);
        break;
      case "ArrowUp":
        camera.lookUp(step);
        break;
      case "ArrowDown":
        camera.lookDown(step);
        break;
      case "+":
      case "=":
        zoom("in");
        break;
      case "-":
        zoom("out");
        break;
      default:
        return;
    }
    event.preventDefault();
  }

  function handleSearchSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (searchResults[0]) chooseLocation(searchResults[0]);
  }

  return (
    <div
      className={`map-workspace${fullscreen ? " is-fullscreen" : ""}`}
      ref={workspace}
      tabIndex={0}
      onKeyDown={handleMapKeyDown}
      aria-label="Interactive 3D map of India"
    >
      <div className="map-canvas" ref={mapContainer} />

      <header className="map-topbar">
        <div className="map-title">
          <span className="eyebrow">DEFENSIGHT · GEOSPATIAL</span>
          <h1>India incident map</h1>
          <span className="map-live-status"><i /> {sample ? "FICTIONAL SAMPLE" : "LIVE MAP VIEW"}</span>
        </div>

        <div className="map-search-wrap">
          <form className="map-search" onSubmit={handleSearchSubmit}>
            {searchBusy ? <LoaderCircle className="spin" size={17} /> : <Search size={17} />}
            <input
              value={searchText}
              onChange={(event) => setSearchText(event.target.value)}
              placeholder="Search Indian cities, states, places…"
              aria-label="Search locations in India"
              autoComplete="off"
            />
            {searchText && (
              <button
                type="button"
                className="icon-button search-clear"
                onClick={() => {
                  setSearchText("");
                  setSearchResults([]);
                }}
                aria-label="Clear location search"
              >
                <X size={15} />
              </button>
            )}
          </form>
          {(searchResults.length > 0 || searchError) && (
            <div className="search-results">
              {searchError && <p className="search-message">{searchError}</p>}
              {searchResults.map((result) => (
                <button
                  type="button"
                  className="search-result"
                  key={result.id}
                  onClick={() => chooseLocation(result)}
                >
                  <LocateFixed size={15} />
                  <span>{result.name}</span>
                </button>
              ))}
            </div>
          )}
          <small className="search-attribution">Search by OpenStreetMap · Results limited to India</small>
        </div>

        <div className="map-header-actions">
          <button className="map-action-button" onClick={onRefresh} title="Refresh incident data">
            <Activity size={15} />
            <span>Refresh</span>
          </button>
          <button
            className="map-action-button fullscreen-action"
            onClick={() => void toggleFullscreen()}
            title={fullscreen ? "Exit fullscreen" : "Fullscreen"}
          >
            <Maximize size={16} />
          </button>
        </div>
      </header>

      {(apiError || layerError) && (
        <div className="map-error-banner" role="status">
          <AlertTriangle size={16} />
          <span>{layerError || `Incident API: ${apiError}`}</span>
          <button
            className="icon-button"
            aria-label="Dismiss map warning"
            onClick={() => setLayerError("")}
          >
            <X size={15} />
          </button>
        </div>
      )}

      <aside className="map-panel map-layer-panel">
        <div className="map-panel-heading">
          <div>
            <span className="eyebrow">MAP CONFIGURATION</span>
            <h2>Layers & filters</h2>
          </div>
          <Mountain size={17} />
        </div>
        <div className="map-section-label">GEOGRAPHY</div>
        <LayerToggle
          label="OpenStreetMap imagery"
          description="Map tiles · © OpenStreetMap contributors"
          checked={layers.imagery}
          onChange={(checked) => setLayer("imagery", checked)}
        />
        <LayerToggle
          label="3D terrain"
          description={terrainStatus}
          checked={layers.terrain}
          disabled={!ionToken}
          busy={terrainStatus === "Loading"}
          onChange={(checked) => setLayer("terrain", checked)}
        />
        <LayerToggle
          label="OSM 3D buildings"
          description={buildingsStatus}
          checked={layers.buildings}
          disabled={!ionToken}
          busy={buildingsStatus === "Loading"}
          onChange={(checked) => setLayer("buildings", checked)}
        />
        <LayerToggle
          label="Incident markers"
          description={`${visibleIncidents.length} visible · ${validIncidents.length} valid`}
          checked={layers.incidents}
          onChange={(checked) => setLayer("incidents", checked)}
        />
        <LayerToggle
          label="Affected area"
          description={
            selectedIncident
              ? "Illustrative radius + sample polygon"
              : "Select an incident to enable"
          }
          checked={layers.affectedArea}
          disabled={!selectedIncident}
          onChange={(checked) => setLayer("affectedArea", checked)}
        />

        <div className="map-section-label map-section-spaced">SEVERITY FILTER</div>
        <div className="severity-filter-list">
          {SEVERITIES.map((severity) => (
            <label className="severity-filter" key={severity}>
              <input
                type="checkbox"
                checked={severityFilter[severity]}
                onChange={(event) =>
                  setSeverityFilter((current) => ({
                    ...current,
                    [severity]: event.target.checked,
                  }))
                }
              />
              <span className={`severity-dot ${severity}`} />
              <span>{SEVERITY_LABELS[severity]}</span>
              <small>
                {validIncidents.filter((item) => item.severity === severity).length}
              </small>
            </label>
          ))}
        </div>

        <div className="unavailable-layers">
          <span className="map-section-label">NOT CONFIGURED</span>
          <span><Building2 size={13} /> Warehouses · no coordinates in API</span>
          <span><Compass size={13} /> Infrastructure · no dataset</span>
        </div>
        <p className="layer-note">
          {ionToken
            ? "Terrain and buildings load from your Cesium ion account when enabled."
            : "Set VITE_CESIUM_ION_TOKEN to enable ion terrain and building layers."}
        </p>
      </aside>

      <div className="map-controls">
        <div className="map-zoom-controls">
          <button onClick={() => zoom("in")} title="Zoom in" aria-label="Zoom in">
            <Plus size={18} />
          </button>
          <button onClick={() => zoom("out")} title="Zoom out" aria-label="Zoom out">
            <Minus size={18} />
          </button>
        </div>
        <button
          className="map-control-button compass-button"
          onClick={resetCompass}
          title="Reset compass to north"
          aria-label="Reset compass to north"
        >
          <Compass
            size={20}
            style={{ transform: `rotate(${-cameraPosition.heading}rad)` }}
          />
          <span>N</span>
        </button>
        <button
          className="map-control-button"
          onClick={flyToIndia}
          title="Return to India view"
          aria-label="Return to India view"
        >
          <RotateCcw size={17} />
        </button>
      </div>

      <aside className="map-panel map-details-panel">
        {selectedIncident ? (
          <>
            <div className="map-panel-heading">
              <div>
                <span className="eyebrow">SELECTED INCIDENT</span>
                <h2>Incident details</h2>
              </div>
              <button
                className="icon-button"
                onClick={() => {
                  setSelectedIncidentId(null);
                  if (viewerRef.current) viewerRef.current.selectedEntity = undefined;
                }}
                aria-label="Close incident details"
              >
                <X size={16} />
              </button>
            </div>
            <span className={`severity-chip ${selectedIncident.severity}`}>
              <i /> {SEVERITY_LABELS[selectedIncident.severity]}
            </span>
            <h3 className="selected-incident-title">{selectedIncident.title}</h3>
            <dl className="incident-detail-list">
              <div><dt>Category</dt><dd>{selectedIncident.category}</dd></div>
              <div><dt>Assessment</dt><dd>{selectedIncident.assessment_status.replace(/_/g, " ")}</dd></div>
              <div>
                <dt>Coordinates</dt>
                <dd>{formatCoordinates(selectedIncident.latitude, selectedIncident.longitude)}</dd>
              </div>
              {selectedIncident.description && (
                <div className="incident-description">
                  <dt>Details</dt>
                  <dd>{selectedIncident.description}</dd>
                </div>
              )}
            </dl>
            <div className="area-disclaimer">
              <AlertTriangle size={14} />
              Area overlays are illustrative samples, not verified assessments.
            </div>
            <button className="return-india-button" onClick={flyToIndia}>
              <RotateCcw size={15} /> Return to India view
            </button>
          </>
        ) : (
          <>
            <div className="map-panel-heading">
              <div>
                <span className="eyebrow">OPERATIONAL OVERVIEW</span>
                <h2>India region</h2>
              </div>
              <span className="region-status-dot" />
            </div>
            <p className="region-description">
              Select an incident marker to inspect its API-sourced details and fly to its location.
            </p>
            <div className="region-stat">
              <span>INCIDENTS ON MAP</span>
              <strong>{visibleIncidents.length}</strong>
            </div>
            <div className="region-stat">
              <span>INVALID COORDINATES</span>
              <strong>{invalidIncidentCount}</strong>
            </div>
            {validIncidents.length === 0 && (
              <p className="empty-incidents">
                No geocoded incidents are available. The map remains usable while the API is empty or offline.
              </p>
            )}
            <div className="severity-legend">
              <span className="map-section-label">MARKER LEGEND</span>
              {SEVERITIES.map((severity) => (
                <div key={severity}>
                  <i className={`severity-dot ${severity}`} />
                  {SEVERITY_LABELS[severity]}
                </div>
              ))}
            </div>
          </>
        )}
      </aside>

      <div className="map-bottom-left">
        <span><i className="status-dot" /> 3D globe</span>
        <span>Height {cameraPosition.height >= 1_000
          ? `${(cameraPosition.height / 1_000).toFixed(0)} km`
          : `${cameraPosition.height.toFixed(0)} m`}</span>
        <span>{formatCoordinates(cameraPosition.latitude, cameraPosition.longitude)}</span>
      </div>

      <div className="map-attribution">
        © OpenStreetMap contributors · Search by Nominatim
      </div>

      <section className="map-timeline" aria-label="Sample incident timeline">
        <div className="timeline-title">
          <div>
            <span className="eyebrow">DEMO PLAYBACK</span>
            <strong>Incident timeline</strong>
          </div>
          <span className="simulation-badge">SIMULATION ONLY</span>
        </div>
        <button
          className="timeline-play"
          onClick={() => setTimelinePlaying((current) => !current)}
          aria-label={timelinePlaying ? "Pause sample timeline" : "Play sample timeline"}
        >
          {timelinePlaying ? <Pause size={16} /> : <Play size={16} />}
        </button>
        <div className="timeline-track-wrap">
          <input
            type="range"
            min="0"
            max={DEMO_TIMELINE.length - 1}
            step="1"
            value={timelineStep}
            onChange={(event) => setTimelineStep(Number(event.target.value))}
            aria-label="Sample timeline position"
          />
          <div className="timeline-labels">
            {DEMO_TIMELINE.map((step, index) => (
              <button
                key={step.label}
                className={index === timelineStep ? "active" : ""}
                onClick={() => setTimelineStep(index)}
              >
                <i />
                <span>{step.label}</span>
              </button>
            ))}
          </div>
        </div>
        <div className="timeline-current">
          <span>T+{String(timelineStep * 30).padStart(2, "0")}m</span>
          <strong>{DEMO_TIMELINE[timelineStep].label}</strong>
          <small>Sample status: {DEMO_TIMELINE[timelineStep].assessment}</small>
          <small>Illustrative sequence · not historical incident data</small>
        </div>
      </section>

      {invalidIncidentCount > 0 && (
        <div className="invalid-coordinate-note">
          <AlertTriangle size={13} />
          {invalidIncidentCount} incident{invalidIncidentCount === 1 ? "" : "s"} hidden due to invalid coordinates
        </div>
      )}
    </div>
  );
}

type LayerToggleProps = {
  label: string;
  description: string;
  checked: boolean;
  disabled?: boolean;
  busy?: boolean;
  onChange: (checked: boolean) => void;
};

function LayerToggle({
  label,
  description,
  checked,
  disabled = false,
  busy = false,
  onChange,
}: LayerToggleProps) {
  return (
    <label className={`map-layer-toggle${disabled ? " disabled" : ""}`}>
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled || busy}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span className="layer-toggle-indicator" />
      <span className="layer-toggle-copy">
        <strong>{label}</strong>
        <small>{busy ? "Loading…" : description}</small>
      </span>
      {busy && <LoaderCircle className="spin layer-spinner" size={14} />}
    </label>
  );
}
