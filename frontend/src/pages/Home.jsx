import MapView from "../components/MapView";
import { useEffect, useState } from "react";
import {
  ArrowLeftRight,
  ArrowRight,
  MapPin,
  Navigation,
  Route,
  Clock,
  Wallet,
  Ruler,
  Loader2,
  AlertCircle,
  Sparkles,
} from "lucide-react";
// import { compareRoadRoutes } from "../services/api";
import LocationSearch from "../components/LocationSearch";
import MetroJourneyPanel from "../components/MetroJourneyPanel";

import {
  compareRoadRoutes,
  getRoadRouteGeometry,
  updateTrafficScenario,
  getApiErrorMessage,
} from "../services/api";
const modes = [
  {
    id: "shortest",
    title: "Shortest",
    subtitle: "Minimum distance",
    icon: Ruler,
  },
  {
    id: "cheapest",
    title: "Cheapest",
    subtitle: "Minimum cost",
    icon: Wallet,
  },
  {
    id: "fastest",
    title: "Fastest",
    subtitle: "Minimum travel time",
    icon: Clock,
  },
];

function formatNumber(value) {
  return Number(value).toLocaleString("en-IN", {
    maximumFractionDigits: 2,
  });
}

function RouteResultCard({ mode, result, selected, onSelect }) {
  const config = modes.find((item) => item.id === mode);
  const Icon = config.icon;

  if (!result?.found) {
    return (
      <div className="route-card unavailable">
        <h3>{config.title}</h3>
        <p>{result?.message || "Route unavailable"}</p>
      </div>
    );
  }

  return (
    <button
      type="button"
      className={`route-card ${selected ? "selected" : ""}`}
      onClick={onSelect}
    >
      <div className="route-card-top">
        <div className="route-icon">
          <Icon size={19} />
        </div>
        <span className="route-mode">{config.title}</span>
        {selected && <span className="selected-label">Selected</span>}
      </div>

      <div className="route-primary">
        <h2>{formatNumber(result.total_distance_km)} km</h2>
        <p>{config.subtitle}</p>
      </div>

      <div className="route-stats">
        <div>
          <Wallet size={15} />
          <span>₹{formatNumber(result.estimated_cost_inr)}</span>
        </div>
        <div>
          <Clock size={15} />
          <span>
  {formatNumber(result.estimated_time_hours * 60)} min
</span>
        </div>
      </div>

      
      <div className="route-path">
        <span>
          {result.number_of_road_nodes} road intersections
        </span>
      </div>

    </button>
  );
}


export default function Home() {
  // const [cities, setCities] = useState([]);

  const [source, setSource] = useState("");
  const [destination, setDestination] = useState("");

  const [sourceLocation, setSourceLocation] = useState(null);
  const [destinationLocation, setDestinationLocation] = useState(null);

  const [results, setResults] = useState(null);
  const [selectedMode, setSelectedMode] = useState("shortest");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [geometryLoading, setGeometryLoading] = useState(false);
  const [geometryError, setGeometryError] = useState("");
  const [routeGeometries, setRouteGeometries] = useState({});
  const [metroJourney, setMetroJourney] = useState(null);

  // Traffic scenario states
  const [trafficScenario, setTrafficScenario] = useState("normal");
  const [trafficLoading, setTrafficLoading] = useState(true);
  const [trafficError, setTrafficError] = useState("");

  // Initialize default traffic scenario
  useEffect(() => {
    let isMounted = true;

    updateTrafficScenario("normal")
      .catch((err) => {
        console.error("Initial traffic setup failed:", err);

        if (isMounted) {
          setTrafficError(
            "Unable to initialize traffic conditions."
          );
        }
      })
      .finally(() => {
        if (isMounted) {
          setTrafficLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, []);

  function swapCities() {
    const previousSource = sourceLocation;
    const previousDestination = destinationLocation;

    setSourceLocation(previousDestination);
    setDestinationLocation(previousSource);

    setSource(previousDestination?.name || "");
    setDestination(previousSource?.name || "");

    setResults(null);
    setError("");
  }

  async function handleSearch(event) {
    event.preventDefault();

    if (!sourceLocation || !destinationLocation) {
      setError("Please search and select both locations.");
      return;
    }

    // Support both Nominatim and normalized coordinate formats.
    const sourceLat = Number(
      sourceLocation.lat ?? sourceLocation.latitude
    );

    const sourceLon = Number(
      sourceLocation.lon ?? sourceLocation.longitude
    );

    const destinationLat = Number(
      destinationLocation.lat ?? destinationLocation.latitude
    );

    const destinationLon = Number(
      destinationLocation.lon ?? destinationLocation.longitude
    );

    // Validate coordinates.
    if (
      !Number.isFinite(sourceLat) ||
      !Number.isFinite(sourceLon) ||
      !Number.isFinite(destinationLat) ||
      !Number.isFinite(destinationLon)
    ) {
      setError(
        "Invalid location coordinates. Please select your locations again."
      );

      console.error("Invalid location objects:", {
        sourceLocation,
        destinationLocation,
      });

      return;
    }

    // Compare actual numeric coordinates.
    if (
      sourceLat === destinationLat &&
      sourceLon === destinationLon
    ) {
      setError("Source and destination cannot be the same.");
      return;
    }

    // Normalize locations for the backend API.
    const source = {
      name: sourceLocation.name,
      lat: sourceLat,
      lon: sourceLon,
    };

    const destination = {
      name: destinationLocation.name,
      lat: destinationLat,
      lon: destinationLon,
    };

    setLoading(true);
    setError("");
    setResults(null);
    setGeometryError("");

    try {
      const data = await compareRoadRoutes(source, destination);

      setResults(data.routes);

      const preferred = ["shortest", "cheapest", "fastest"].find(
        (mode) => data.routes[mode]?.found
      );

      setSelectedMode(preferred || "shortest");
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not calculate routes. Please try again."));
    } finally {
      setLoading(false);
    }
  }


const handleTrafficChange = async (nextScenario) => {
  if (nextScenario === trafficScenario || trafficLoading) return;

  setTrafficLoading(true);
  setTrafficError("");

  try {
    // Apply the selected traffic scenario to the backend
    await updateTrafficScenario(nextScenario);

    // Update the route comparison if a journey is already selected
    if (results && sourceLocation && destinationLocation) {
      const normalizedSource = {
        name: source,
        lat: Number(sourceLocation.lat ?? sourceLocation.latitude),
        lon: Number(
          sourceLocation.lon ??
          sourceLocation.lng ??
          sourceLocation.longitude
        ),
      };

      const normalizedDestination = {
        name: destination,
        lat: Number(destinationLocation.lat ?? destinationLocation.latitude),
        lon: Number(
          destinationLocation.lon ??
          destinationLocation.lng ??
          destinationLocation.longitude
        ),
      };

      const data = await compareRoadRoutes(
        normalizedSource,
        normalizedDestination
      );

      setResults(data.routes);
    }

    setTrafficScenario(nextScenario);
  } catch (err) {
    console.error("Traffic scenario update failed:", err);

    setTrafficError(
      err.response?.data?.detail ||
      "Unable to update the traffic scenario. Please try again."
    );
  } finally {
    setTrafficLoading(false);
  }
};


  const selectedResult = results?.[selectedMode];

  // Fetch road geometry whenever the selected route changes
  

  // Fetch geometry for all available routes whenever comparison results change
  useEffect(() => {
    if (!results) {
      return;
    }

    let cancelled = false;

    async function loadAllRouteGeometries() {
      setGeometryLoading(true);
      setGeometryError("");

      try {
        const availableRoutes = Object.entries(results).filter(
          ([, result]) => result?.found && result.path?.length >= 2
        );

        const geometryResults = await Promise.allSettled(
          availableRoutes.map(async ([mode, result]) => {
            const data = await getRoadRouteGeometry(result.path, mode);
            return [mode, data];
          })
        );

        if (!cancelled) {
          const geometryMap = Object.fromEntries(
            geometryResults
              .filter((item) => item.status === "fulfilled")
              .map((item) => item.value)
          );
          setRouteGeometries(geometryMap);

          if (Object.keys(geometryMap).length === 0 && availableRoutes.length > 0) {
            setGeometryError("Routes were calculated, but map geometry could not be loaded.");
          } else if (geometryResults.some((item) => item.status === "rejected")) {
            setGeometryError("Some alternative route shapes could not be loaded. Available routes are still shown.");
          }
        }
      } catch (err) {
        if (!cancelled) {
          setGeometryError(getApiErrorMessage(err, "Unable to load route comparison geometry."));
        }
      } finally {
        if (!cancelled) {
          setGeometryLoading(false);
        }
      }
    }

    loadAllRouteGeometries();

    return () => {
      cancelled = true;
    };
  }, [results]);

  const geometry = routeGeometries[selectedMode] || null;

  return (
    <div className="app-shell">

      <header className="navbar">
        <a className="brand" href="/">
          <div className="brand-icon">
            <Route size={22} />
          </div>
          <span>Route<span className="brand-highlight">Wise</span></span>
        </a>

        <nav className="nav-links">
          <a href="#planner">Plan a trip</a>
          <a href="#results">Journeys</a>
          <a href="#map">Live map</a>
        </nav>

        <div className="nav-status">
          <span className="status-dot" />
          Delhi NCR · Route planning
        </div>
      </header>

      <main>
        <section className="hero">
          <div className="hero-content">
            <div className="eyebrow">
              <Sparkles size={15} />
              INTELLIGENT CITY NAVIGATION
            </div>

            <h1>
              Move through the city.
              <span>With a little more clarity.</span>
            </h1>

            <p>
              Explore road and metro options, compare journey estimates and follow a clearer path from door to destination.
            </p>
          </div>
        </section>

        <section className="planner-section" id="planner">
          <div className="planner-card">
            <div className="section-heading">
              <div>
                <span className="section-kicker">YOUR JOURNEY</span>
                <h2>Plan your next journey</h2>
                <p className="planner-hint">Search an address, landmark or station. You can also use your device location.</p>
              </div>
              <span className="engine-tag">
                <Navigation size={14} />
                Powered by Dijkstra
              </span>
            </div>

            <form onSubmit={handleSearch}>
              
<div className="city-inputs">
  <LocationSearch
    label="FROM"
    placeholder="Search starting location..."
    selectedLocation={sourceLocation}
    allowCurrentLocation
    onSelect={(location) => {
      setSourceLocation(location);
      setSource(location?.name || "");
      setResults(null);
      setError("");
    }}
  />

  <button
    type="button"
    className="swap-button"
    onClick={swapCities}
    aria-label="Swap locations"
  >
    <ArrowLeftRight size={19} />
  </button>

  

  <LocationSearch
    label="TO"
    placeholder="Search destination..."
    selectedLocation={destinationLocation}
    onSelect={(location) => {
      setDestinationLocation(location);
      setDestination(location?.name || "");
      setResults(null);
      setError("");
    }}
  />
</div>


              <button
                className="search-button"
                type="submit"
                disabled={loading}
              >
                {loading ? (
                  <>
                    <Loader2 className="spin" size={18} />
                    Calculating routes...
                  </>
                ) : (
                  <>
                    Explore journeys
                    <ArrowRight size={18} />
                  </>
                )}
              </button>
            </form>

            {error && (
              <div className="error-message">
                <AlertCircle size={17} />
                {error}
              </div>
            )}
          </div>
        </section>

        {results && (
          <section className="results-section" id="results">
            <div className="results-heading">
              <div>
                <span className="section-kicker">ROUTE ANALYSIS</span>
                <h2>Compare your travel options</h2>
                <p>
                  {source} <ArrowRight size={14} /> {destination}
                </p>
              </div>
              <span className="results-count">
                Road network options
              </span>
            </div>
            <p className="routing-scope-note">Road options use the C++ road-network engine. Metro directions use the configured static GTFS feed; estimates are indicative and are not live timetable predictions.</p>
            <div className="traffic-control">
              <div className="traffic-control-info">
                <strong>Road traffic scenario</strong>
                <span>Scenario modelling · Not live traffic</span>
              </div>

              <select
                value={trafficScenario}
                onChange={(e) => handleTrafficChange(e.target.value)}
                disabled={trafficLoading}
                className="traffic-select"
              >
                <option value="normal">Normal Traffic</option>
                <option value="moderate">Moderate Traffic</option>
                <option value="heavy">Heavy Traffic</option>
              </select>

              {trafficLoading && (
                <span className="traffic-status">Updating routes...</span>
              )}

              {trafficError && (
                <span className="traffic-error">{trafficError}</span>
              )}
            </div>
            <div className="route-grid">
              {modes.map((mode) => (
                <RouteResultCard
                  key={mode.id}
                  mode={mode.id}
                  result={results[mode.id]}
                  selected={selectedMode === mode.id}
                  onSelect={() => setSelectedMode(mode.id)}
                />
              ))}
            </div>

            {selectedResult?.found && (
              <div className="selected-route-panel">
                <div className="selected-panel-heading">
                  <div>
                    <span className="section-kicker">YOUR SELECTED ROUTE</span>
                    <h3>{selectedMode.toUpperCase()} ROUTE</h3>
                  </div>
                  <span className="live-label">Calculated by C++ engine</span>
                </div>

                {/* Route Summary */}
                <div className="summary-grid">
                  <div className="summary-item">
                    <Ruler size={19} />
                    <span>Distance</span>
                    <strong>
                      {formatNumber(selectedResult.total_distance_km)} km
                    </strong>
                  </div>

                  <div className="summary-item">
                    <Wallet size={19} />
                    <span>Estimated cost</span>
                    <strong>
                      ₹{formatNumber(selectedResult.estimated_cost_inr)}
                    </strong>
                  </div>

                  <div className="summary-item">
                    <Clock size={19} />
                    <span>Travel time</span>
                    <strong>
                      {formatNumber(selectedResult.estimated_time_hours * 60)} min
                    </strong>
                  </div>
                </div>

                {/* Journey Breakdown */}
                <div className="journey-details">
                  <h4>Journey breakdown</h4>

                  <div className="journey-line">
                    {/* Starting Location */}
                    <div className="journey-stop">
                      <div className="journey-marker">
                        <MapPin size={17} />
                      </div>

                      <div>
                        <strong>{source}</strong>
                        <small>
                          Starting location · Snapped{" "}
                          {(selectedResult.source_node.snap_distance_km * 1000).toFixed(0)} m
                          from road
                        </small>
                      </div>
                    </div>

                    {/* Destination */}
                    <div className="journey-stop">
                      <div className="journey-marker">
                        <Navigation size={17} />
                      </div>

                      <div>
                        <strong>{destination}</strong>
                        <small>
                          Destination · Snapped{" "}
                          {(selectedResult.destination_node.snap_distance_km * 1000).toFixed(0)} m
                          from road
                        </small>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}

            
<MetroJourneyPanel origin={sourceLocation} destination={destinationLocation} onJourneyChange={setMetroJourney} />

<div className="map-section" id="map">
  <div className="map-section-heading">
    <div>
      <span className="section-kicker">GEOGRAPHIC VIEW</span>
      <h3>Your journey, on the map</h3>
      <p>
        Compare the road network with the metro line, stations and interchange points for {source} to {destination}.
      </p>
    </div>
  </div>

  {geometryLoading && (
    <div className="map-placeholder">
      <Loader2 className="spin" size={28} />
      <h3>Finding the road route...</h3>
      <p>Retrieving road geometry from OpenStreetMap routing data.</p>
    </div>
  )}

  {geometryError && (
    <div className="error-message">
      <AlertCircle size={17} />
      {geometryError}
    </div>
  )}

  {!geometryLoading && geometry && selectedResult?.found && (
    <>
      <MapView
        geometry={geometry.geometry}
        routes={routeGeometries}
        selectedMode={selectedMode}
        source={{
          ...selectedResult.source_node,
          name: source,
        }}
        destination={{
          ...selectedResult.destination_node,
          name: destination,
        }}
        metroJourney={metroJourney}
        journeyOrigin={sourceLocation}
        journeyDestination={destinationLocation}
      />
      <div className="road-metrics">
        <div>
          <Ruler size={18} />
          <span>Road distance</span>
            <strong>
              {formatNumber(geometry.road_distance_km)} km
            </strong>   
          </div>

        <div>
          <Clock size={18} />
          <span>Road duration</span>
          <strong>{geometry.road_duration_hours} hrs</strong>
        </div>
      </div>

      <p className="map-attribution">
  Road geometry from OpenStreetMap. Route optimization powered by the C++ Dijkstra engine.
</p>
    </>
  )}
</div>

          </section>
        )}
      </main>

      <footer className="footer">
        <span>RouteWise © 2027</span>
        <span>Built with C++ · Dijkstra · FastAPI · React</span>
      </footer>
    </div>
  );
}
