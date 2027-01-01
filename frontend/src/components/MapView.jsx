
import React, { useEffect, useState } from "react";

import {
  MapContainer,
  TileLayer,
  Polyline,
  CircleMarker,
  Popup,
  useMap,
} from "react-leaflet";

import {
  Maximize2,
  Minimize2,
  LocateFixed,
} from "lucide-react";

import "leaflet/dist/leaflet.css";

// --------------------------------------------------
// FIT MAP TO ALL AVAILABLE ROUTES
// --------------------------------------------------

function FitRoute({ positions }) {
  const map = useMap();

  useEffect(() => {
    if (positions.length > 0) {
      map.fitBounds(positions, {
        padding: [55, 55],
        maxZoom: 16,
      });
    }
  }, [positions, map]);

  return null;
}

// --------------------------------------------------
// MAP CONTROLS
// --------------------------------------------------

function MapControls({ positions }) {
  const map = useMap();
  const [fullscreen, setFullscreen] = useState(false);

  function resetView() {
    if (positions.length > 0) {
      map.fitBounds(positions, {
        padding: [55, 55],
        maxZoom: 16,
      });
    }
  }

  function toggleFullscreen() {
    const mapElement = map.getContainer().parentElement;

    if (!document.fullscreenElement) {
      mapElement.requestFullscreen?.();
    } else {
      document.exitFullscreen?.();
    }

    setTimeout(() => map.invalidateSize(), 200);
  }

  useEffect(() => {
    function handleFullscreenChange() {
      setFullscreen(Boolean(document.fullscreenElement));
      map.invalidateSize();
    }

    document.addEventListener(
      "fullscreenchange",
      handleFullscreenChange
    );

    return () => {
      document.removeEventListener(
        "fullscreenchange",
        handleFullscreenChange
      );
    };
  }, [map]);

  return (
    <div className="custom-map-controls">
      <button
        type="button"
        onClick={resetView}
        title="Fit route"
        aria-label="Fit route"
      >
        <LocateFixed size={18} />
      </button>

      <button
        type="button"
        onClick={toggleFullscreen}
        title={fullscreen ? "Exit fullscreen" : "Fullscreen"}
        aria-label={fullscreen ? "Exit fullscreen" : "Fullscreen"}
      >
        {fullscreen ? (
          <Minimize2 size={18} />
        ) : (
          <Maximize2 size={18} />
        )}
      </button>
    </div>
  );
}

// --------------------------------------------------
// MAIN MAP COMPONENT
// --------------------------------------------------

export default function MapView({
  geometry = [],
  routes = {},
  selectedMode = "shortest",
  source = null,
  destination = null,
  metroJourney = null,
  journeyOrigin = null,
  journeyDestination = null,
  journeyAlternative = null,
}) {
  // Route-specific colors and labels
  const routeStyles = {
    shortest: {
      color: "#2563eb",
      label: "Shortest",
    },
    cheapest: {
      color: "#16a36a",
      label: "Cheapest",
    },
    fastest: {
      color: "#ea8a25",
      label: "Fastest",
    },
  };


  // Traffic congestion colors based on simulated multiplier
  const getTrafficColor = (multiplier) => {
    if (multiplier <= 1.05) return "#16a36a"; // Green
    if (multiplier <= 1.5) return "#eab308";  // Yellow
    return "#dc2626";                         // Red
  };

  const selectedRoute = routes[selectedMode];

  const selectedSegments = selectedRoute?.segments || [];


  // Get all available route geometries
  const availableRoutes = Object.entries(routes).filter(
    ([, data]) => data?.geometry?.length > 0
  );

  // Combine coordinates from all available routes
  const routePositions = availableRoutes.flatMap(
    ([, data]) => data.geometry
  );

  // Include metro shape geometry when fitting the combined journey.
  const unifiedLegs = journeyAlternative?.legs || [];
  const metroPositions = unifiedLegs.flatMap((leg) => leg.geometry || []);
  const roadPositions = routePositions.length ? routePositions : geometry;
  const accessPositions = journeyOrigin && metroJourney?.origin_station
    ? [[Number(journeyOrigin.lat ?? journeyOrigin.latitude), Number(journeyOrigin.lon ?? journeyOrigin.longitude ?? journeyOrigin.lng)], [metroJourney.origin_station.latitude, metroJourney.origin_station.longitude]]
    : [];
  const egressPositions = journeyDestination && metroJourney?.destination_station
    ? [[metroJourney.destination_station.latitude, metroJourney.destination_station.longitude], [Number(journeyDestination.lat ?? journeyDestination.latitude), Number(journeyDestination.lon ?? journeyDestination.longitude ?? journeyDestination.lng)]]
    : [];
  const unifiedPositions = unifiedLegs.flatMap((leg) => leg.geometry || []);
  const mapPositions = [...roadPositions, ...metroPositions, ...unifiedPositions, ...accessPositions, ...egressPositions]
    .filter((point) => Array.isArray(point) && point.length >= 2 && point.every((value) => Number.isFinite(Number(value))));

  if (mapPositions.length === 0 && !journeyAlternative) {
    return (
      <div className="map-placeholder">
        Road geometry is not available.
      </div>
    );
  }

  const sourcePosition = source && Number.isFinite(Number(source.latitude)) && Number.isFinite(Number(source.longitude))
    ? [Number(source.latitude), Number(source.longitude)]
    : null;

  const destinationPosition = destination && Number.isFinite(Number(destination.latitude)) && Number.isFinite(Number(destination.longitude))
    ? [Number(destination.latitude), Number(destination.longitude)]
    : null;

  return (
    <div className="interactive-map">

      <MapContainer
        center={mapPositions[0]}
        zoom={14}
        scrollWheelZoom={true}
        zoomControl={true}
        className="leaflet-map"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <FitRoute positions={mapPositions} />

        <MapControls positions={mapPositions} />

        {/* ---------------------------------- */}
        {/* DRAW ALTERNATIVE ROUTES FIRST */}
        {/* ---------------------------------- */}

        {availableRoutes
          .filter(([mode]) => mode !== selectedMode)
          .map(([mode, data]) => (
            <Polyline
              key={mode}
              positions={data.geometry}
              pathOptions={{
                color: routeStyles[mode]?.color || "#64748b",
                weight: 5,
                opacity: 0.65,
                lineCap: "round",
                lineJoin: "round",
              }}
            />
          ))}

        {/* ---------------------------------- */}
        {/* HIGHLIGHT SELECTED ROUTE */}
        {/* ---------------------------------- */}

        
        {/* ---------------------------------- */}
        {/* HIGHLIGHT SELECTED ROUTE */}
        {/* ---------------------------------- */}

        {availableRoutes
          .filter(([mode]) => mode === selectedMode)
          .map(([mode, data]) => (
            <React.Fragment key={mode}>

              {/* White outline beneath selected route */}
              <Polyline
                positions={data.geometry}
                pathOptions={{
                  color: "#ffffff",
                  weight: 11,
                  opacity: 0.9,
                  lineCap: "round",
                  lineJoin: "round",
                }}
              />

              {/* Base selected route */}
              <Polyline
                positions={data.geometry}
                pathOptions={{
                  color: routeStyles[mode]?.color || "#2563eb",
                  weight: 7,
                  opacity: selectedSegments.length > 0 ? 0.45 : 1,
                  lineCap: "round",
                  lineJoin: "round",
                }}
              />

              {/* Individual traffic-colored road segments */}
              {data.segments?.map((segment, index) => (
                <Polyline
                  key={`traffic-${mode}-${index}`}
                  positions={segment.geometry}
                  pathOptions={{
                    color: getTrafficColor(
                      segment.traffic_multiplier
                    ),
                    weight: 7,
                    opacity: 1,
                    lineCap: "round",
                    lineJoin: "round",
                  }}
                >
                  <Popup>
                    <strong>
                      {segment.road_type?.toUpperCase() || "ROAD"}
                    </strong>
                    <br />
                    Traffic multiplier:{" "}
                    {segment.traffic_multiplier.toFixed(2)}x
                    <br />
                    Distance: {segment.distance_km.toFixed(2)} km
                    <br />
                    Base speed: {segment.speed_kmph.toFixed(1)} km/h
                    <br />
                    Estimated time:{" "}
                    {(segment.estimated_time_hours * 60).toFixed(2)} min
                  </Popup>
                </Polyline>
              ))}

            </React.Fragment>
          ))}



        {/* Approximate first/last-mile connectors (straight-line, not pedestrian routing) */}
        {accessPositions.length === 2 && accessPositions.every((point) => point.every(Number.isFinite)) && (
          <Polyline positions={accessPositions} pathOptions={{ color: "#64748b", weight: 4, dashArray: "5 7", opacity: 0.9 }}>
            <Popup>Approximate walk to the first metro station</Popup>
          </Polyline>
        )}
        {egressPositions.length === 2 && egressPositions.every((point) => point.every(Number.isFinite)) && (
          <Polyline positions={egressPositions} pathOptions={{ color: "#64748b", weight: 4, dashArray: "5 7", opacity: 0.9 }}>
            <Popup>Approximate walk from the final metro station</Popup>
          </Polyline>
        )}

        {/* GTFS metro line shapes */}
        {(metroJourney?.legs || []).map((leg, index) => {
          const positions = leg.geometry || [];
          if (positions.length < 2) return null;
          const rawLineColor = String(leg.line_color || "").replace(/^#/, "");
          const color = leg.mode === "walk" ? "#64748b" : (/^[0-9a-fA-F]{6}$/.test(rawLineColor) ? `#${rawLineColor}` : "#176b50");
          return (
            <React.Fragment key={`metro-${leg.from.stop_id}-${leg.to.stop_id}-${index}`}>
              <Polyline
                positions={positions}
                pathOptions={{
                  color,
                  weight: leg.mode === "walk" ? 4 : 6,
                  opacity: 0.95,
                  dashArray: leg.mode === "walk" ? "7 7" : undefined,
                  lineCap: "round",
                  lineJoin: "round",
                }}
              >
                <Popup>
                  <strong>{leg.mode === "walk" ? "Station transfer" : leg.line}</strong>
                  <br />{leg.from.name} → {leg.to.name}
                  <br />Indicative duration: {Math.round(leg.duration_seconds / 60)} min
                </Popup>
              </Polyline>
              <CircleMarker center={[leg.from.latitude, leg.from.longitude]} radius={5} pathOptions={{ color: "#ffffff", weight: 2, fillColor: color, fillOpacity: 1 }}>
                <Popup><strong>{leg.from.name}</strong><br />{leg.mode === "walk" ? "Transfer point" : leg.line}</Popup>
              </CircleMarker>
            </React.Fragment>
          );
        })}
        {metroJourney?.destination_station && (
          <CircleMarker center={[metroJourney.destination_station.latitude, metroJourney.destination_station.longitude]} radius={6} pathOptions={{ color: "#ffffff", weight: 2, fillColor: "#176b50", fillOpacity: 1 }}>
            <Popup><strong>{metroJourney.destination_station.name}</strong><br />Metro alighting station</Popup>
          </CircleMarker>
        )}

        {/* Unified journey legs: road and GTFS geometry share one map. */}
        {unifiedLegs.map((leg, index) => {
          const positions = leg.geometry || [];
          if (positions.length < 2) return null;
          const raw = String(leg.line_color || "").replace(/^#/, "");
          const color = leg.mode === "metro" && /^[0-9a-fA-F]{6}$/.test(raw) ? `#${raw}` : leg.mode === "metro" ? "#176b50" : leg.mode === "walk" ? "#64748b" : "#ea8a25";
          return <React.Fragment key={`unified-${journeyAlternative.id}-${index}`}>
            <Polyline positions={positions} pathOptions={{ color, weight: leg.mode === "walk" ? 4 : 6, opacity: 0.95, dashArray: leg.mode === "walk" ? "6 7" : undefined, lineCap: "round", lineJoin: "round" }}>
              <Popup><strong>{leg.mode.toUpperCase()}</strong><br/>{leg.start?.name} → {leg.end?.name}<br/>{Math.round(Number(leg.duration_seconds || 0) / 60)} min · {(Number(leg.distance_m || 0) / 1000).toFixed(2)} km<br/>{leg.estimate_status}</Popup>
            </Polyline>
          </React.Fragment>;
        })}
        {unifiedLegs.filter((leg) => leg.mode === "walk" && leg.geometry?.length !== 2 && leg.start?.coordinates && leg.end?.coordinates).map((leg, index) => <Polyline key={`approx-walk-${index}`} positions={[leg.start.coordinates, leg.end.coordinates]} pathOptions={{ color: "#64748b", weight: 3, dashArray: "5 7", opacity: 0.8 }}><Popup>Approximate straight-line walking estimate · Not pedestrian-routed</Popup></Polyline>)}
        {/* ---------------------------------- */}
        {/* STARTING POINT */}
        {/* ---------------------------------- */}

        {sourcePosition && (
          <CircleMarker
            center={sourcePosition}
            radius={10}
            pathOptions={{
              color: "#ffffff",
              weight: 4,
              fillColor: "#16a36a",
              fillOpacity: 1,
            }}
          >
            <Popup>
              <strong>{source.name}</strong>
              <br />
              Starting road node
              <br />
              Snap distance:{" "}
              {(source.snap_distance_km * 1000).toFixed(0)} m
            </Popup>
          </CircleMarker>
        )}

        {/* ---------------------------------- */}
        {/* DESTINATION POINT */}
        {/* ---------------------------------- */}

        {destinationPosition && (
          <CircleMarker
            center={destinationPosition}
            radius={10}
            pathOptions={{
              color: "#ffffff",
              weight: 4,
              fillColor: "#e35b62",
              fillOpacity: 1,
            }}
          >
            <Popup>
              <strong>{destination.name}</strong>
              <br />
              Destination road node
              <br />
              Snap distance:{" "}
              {(destination.snap_distance_km * 1000).toFixed(0)} m
            </Popup>
          </CircleMarker>
        )}

      </MapContainer>

      {/* ---------------------------------- */}
      {/* ROUTE COMPARISON LEGEND */}
      {/* ---------------------------------- */}

      <div className="map-legend">
        {["shortest", "cheapest", "fastest"].map((mode) => (
          <div
            key={mode}
            className={
              selectedMode === mode
                ? "active-route-legend"
                : ""
            }
          >
            <span
              className="legend-line"
              style={{
                background: routeStyles[mode].color,
              }}
            />

            <span>{routeStyles[mode].label}</span>

            {selectedMode === mode && (
              <strong>Selected</strong>
            )}
          </div>
        ))}

        {(metroJourney || journeyAlternative?.mode === "metro") && (
          <div className="metro-route-legend-item">
            <span className="legend-line metro-legend-line" />
            <span>Metro</span>
          </div>
        )}
      </div>


      {/* TRAFFIC CONGESTION LEGEND */}

      <div className="traffic-map-legend">
        <strong>Road Congestion</strong>

        <div>
          <span className="congestion-dot normal"></span>
          <span>Normal (≤ 1.05x)</span>
        </div>

        <div>
          <span className="congestion-dot moderate"></span>
          <span>Moderate (1.05x – 1.50x)</span>
        </div>

        <div>
          <span className="congestion-dot heavy"></span>
          <span>Heavy (&gt; 1.50x)</span>
        </div>

        <small>Simulated traffic · Not live traffic</small>
      </div>


    </div>
  );
}
