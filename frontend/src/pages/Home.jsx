import { useEffect, useMemo, useState } from "react";
import {
  ArrowDownUp, ArrowRight, Activity, Clock3, Compass, Footprints,
  Layers3, Menu, Route, ShieldCheck, TrainFront, Wallet, X, Zap,
} from "lucide-react";
import LocationSearch from "../components/LocationSearch";
import MapView from "../components/MapView";
import {
  planJourneys, getApiErrorMessage,
  updateTrafficScenario,
} from "../services/api";

const routeModes = [
  { id: "fastest", title: "Fastest", detail: "Lowest estimated travel time", icon: Zap, accent: "lime" },
  { id: "shortest", title: "Shortest", detail: "Least road distance", icon: Route, accent: "blue" },
  { id: "cheapest", title: "Lowest cost", detail: "Lowest modelled road cost", icon: Wallet, accent: "amber" },
];

const format = (value, digits = 1) => Number(value || 0).toLocaleString("en-IN", { maximumFractionDigits: digits });
const coord = (location, axis) => Number(axis === "lat" ? (location?.lat ?? location?.latitude) : (location?.lon ?? location?.longitude ?? location?.lng));

function RouteOption({ mode, result, selected, onSelect }) {
  const config = routeModes.find((item) => item.id === mode);
  const Icon = config.icon;
  if (!result?.found) return <div className="rw-route-option unavailable"><span>{config.title}</span><strong>Unavailable</strong><small>{result?.message || "No route returned by the road engine."}</small></div>;
  return (
    <button type="button" className={`rw-route-option ${selected ? "selected" : ""}`} onClick={onSelect}>
      <div className="rw-option-top"><span className={`rw-option-icon ${config.accent}`}><Icon size={17}/></span><span>{config.title}</span>{selected && <b>SELECTED</b>}</div>
      <strong className="rw-option-time">{format(result.estimated_time_hours * 60)} <small>min</small></strong>
      <div className="rw-option-meta"><span>{format(result.total_distance_km)} km</span><span>₹{format(result.estimated_cost_inr, 0)} est.</span></div>
      <div className="rw-option-track"><i style={{ width: selected ? "100%" : "62%" }}/></div>
      <small>{config.detail}</small>
    </button>
  );
}

export default function Home() {
  const [sourceLocation, setSourceLocation] = useState(null);
  const [destinationLocation, setDestinationLocation] = useState(null);
  const [source, setSource] = useState("");
  const [destination, setDestination] = useState("");
  const [journeyPlan, setJourneyPlan] = useState(null);
  const [selectedJourneyId, setSelectedJourneyId] = useState(null);
  const [preference, setPreference] = useState("fastest");
  const [permittedModes, setPermittedModes] = useState(["car", "metro"]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [trafficScenario, setTrafficScenario] = useState("normal");
  const [trafficLoading, setTrafficLoading] = useState(false);
  const [mobileNav, setMobileNav] = useState(false);

  useEffect(() => { updateTrafficScenario("normal").catch(() => {}); }, []);

  const normalized = useMemo(() => {
    if (!sourceLocation || !destinationLocation) return null;
    return {
      source: { name: sourceLocation.name, lat: coord(sourceLocation, "lat"), lon: coord(sourceLocation, "lon") },
      destination: { name: destinationLocation.name, lat: coord(destinationLocation, "lat"), lon: coord(destinationLocation, "lon") },
    };
  }, [sourceLocation, destinationLocation]);

  async function handleSearch(event) {
    event.preventDefault();
    if (!normalized || !Number.isFinite(normalized.source.lat) || !Number.isFinite(normalized.destination.lat)) {
      setError("Choose a valid starting point and destination from the search results.");
      return;
    }
    if (normalized.source.lat === normalized.destination.lat && normalized.source.lon === normalized.destination.lon) {
      setError("Your starting point and destination must be different.");
      return;
    }
    if (!permittedModes.length) { setError("Select at least one transport mode."); return; }
    setLoading(true); setError(""); setJourneyPlan(null); setSelectedJourneyId(null);
    try {
      const data = await planJourneys(normalized.source, normalized.destination, { preference, permittedModes, alternatives: 8 });
      setJourneyPlan(data);
      setSelectedJourneyId(data.recommended_alternative_id || data.alternatives?.[0]?.id || null);
    } catch (err) {
      setError(getApiErrorMessage(err, "We couldn't calculate routes. Check that the routing service is running."));
    } finally { setLoading(false); }
  }

  async function changeTraffic(value) {
    setTrafficLoading(true);
    try {
      await updateTrafficScenario(value);
      setTrafficScenario(value);
      if (normalized && journeyPlan) {
        const data = await planJourneys(normalized.source, normalized.destination, { preference, permittedModes, alternatives: 8 });
        setJourneyPlan(data);
        setSelectedJourneyId(data.recommended_alternative_id || data.alternatives?.[0]?.id || null);
      }
    } catch (err) { setError(getApiErrorMessage(err, "Traffic scenario could not be updated.")); }
    finally { setTrafficLoading(false); }
  }

  function swapLocations() {
    setSourceLocation(destinationLocation); setDestinationLocation(sourceLocation);
    setSource(destination); setDestination(source); setJourneyPlan(null); setSelectedJourneyId(null); setError("");
  }

  const selectedJourney = journeyPlan?.alternatives?.find((item) => item.id === selectedJourneyId) || journeyPlan?.alternatives?.[0];
  const activeMap = Boolean(selectedJourney?.legs?.some((leg) => leg.geometry?.length > 1));
  const formatDuration = (seconds) => { const mins = Math.max(0, Math.round(Number(seconds || 0) / 60)); return mins < 60 ? `${mins} min` : `${Math.floor(mins / 60)} hr ${mins % 60} min`; };
  const formatDistance = (meters) => Number(meters || 0) >= 1000 ? `${(Number(meters) / 1000).toFixed(1)} km` : `${Math.round(Number(meters || 0))} m`;
  const toggleMode = (mode) => setPermittedModes((current) => current.includes(mode) ? current.filter((item) => item !== mode) : [...current, mode]);

  return (
    <div className="rw-app">
      <header className="rw-nav">
        <a className="rw-brand" href="#top" aria-label="RouteWise home"><span className="rw-brand-mark"><Route size={19}/></span><span>route<span>wise</span></span><small>MOVE WITH INTENT</small></a>
        <nav className={mobileNav ? "rw-nav-links open" : "rw-nav-links"}>
          <a href="#planner" onClick={() => setMobileNav(false)}>Plan a journey</a>
          <a href="#map" onClick={() => setMobileNav(false)}>Explore map</a>
          <a href="#network" onClick={() => setMobileNav(false)}>Network</a>
        </nav>
        <div className="rw-nav-right"><span className="rw-network-pill"><i/> ROUTING ENGINE READY</span><button className="rw-mobile-menu" onClick={() => setMobileNav((v) => !v)} aria-label="Toggle navigation">{mobileNav ? <X/> : <Menu/>}</button><a href="#planner" className="rw-nav-cta">Plan a trip <ArrowRight size={15}/></a></div>
      </header>

      <main id="top">
        <section className="rw-hero">
          <div className="rw-hero-grid">
            <div className="rw-hero-copy">
              <div className="rw-eyebrow"><span/> THE CITY, CONNECTED <span className="rw-eyebrow-line"/></div>
              <h1>Every journey.<br/><em>Smarter by design.</em></h1>
              <p>One clear view across roads and metro. Compare your options, understand every connection, and move through the city with confidence.</p>
              <div className="rw-hero-proof"><span><ShieldCheck size={15}/> Data-aware routing</span><span><Layers3 size={15}/> Multi-network thinking</span></div>
              <a className="rw-hero-link" href="#planner">Find your way <ArrowRight size={16}/></a>
            </div>
            <div className="rw-hero-visual" aria-label="RouteWise map preview">
              <div className="rw-visual-top"><span><i/> DELHI NCR NETWORK</span><span>ROUTEWISE / 02</span></div>
              <div className="rw-map-art">
                <div className="rw-map-grid"/>
                <svg viewBox="0 0 620 390" role="img" aria-label="Abstract road and metro network illustration">
                  <path className="rw-map-road" d="M-20 295 C100 270 115 190 225 205 S380 310 650 125"/>
                  <path className="rw-map-road secondary" d="M30 -10 C110 80 220 75 300 150 S430 245 620 260"/>
                  <path className="rw-map-road secondary" d="M80 400 C180 300 235 290 315 180 S470 50 570 -10"/>
                  <path className="rw-map-metro" d="M45 325 L155 260 L245 280 L335 180 L420 145 L560 55"/>
                  <path className="rw-map-metro alt" d="M155 260 L205 155 L315 105 L420 145"/>
                  <g className="rw-map-stations"><circle cx="155" cy="260" r="7"/><circle cx="245" cy="280" r="7"/><circle cx="335" cy="180" r="7"/><circle cx="420" cy="145" r="7"/><circle cx="560" cy="55" r="7"/></g>
                  <circle className="rw-map-origin" cx="45" cy="325" r="9"/><circle className="rw-map-destination" cx="560" cy="55" r="9"/>
                </svg>
                <div className="rw-map-label origin"><span/> START POINT <b>Central Delhi</b></div>
                <div className="rw-map-label destination"><span/> DESTINATION <b>Connected city</b></div>
                <div className="rw-map-floating"><span><i/> ROUTEWISE CONCEPT</span><strong>Multiple ways<br/>to get there.</strong><small>Illustrative network motif · Not live data</small></div>
              </div>
              <div className="rw-visual-bottom"><span><b>01</b> Road network</span><span><b>02</b> Metro connections</span><span><b>03</b> Journey options</span></div>
            </div>
          </div>
          <div className="rw-hero-foot"><span>BUILT AROUND THE WAY CITIES ACTUALLY MOVE</span><span>DELHI NCR <ArrowRight size={13}/> AND BEYOND</span></div>
        </section>

        <section className="rw-planner-wrap" id="planner">
          <div className="rw-planner-intro"><div><span className="rw-kicker">01 / JOURNEY PLANNER</span><h2>Where are you<br/>headed?</h2></div><p>Start with two places.<br/>We'll map the possibilities.</p></div>
          <form className="rw-planner-card" onSubmit={handleSearch}>
            <div className="rw-planner-head"><div><span className="rw-live-dot"/> NEW JOURNEY</div><span>ROAD + METRO OPTIONS</span></div>
            <div className="rw-fields">
              <LocationSearch label="YOUR STARTING POINT" placeholder="Search a place, station or address" selectedLocation={sourceLocation} allowCurrentLocation onSelect={(location) => { setSourceLocation(location); setSource(location?.name || ""); setJourneyPlan(null); setSelectedJourneyId(null); setError(""); }}/>
              <button type="button" className="rw-swap" onClick={swapLocations} aria-label="Swap origin and destination"><ArrowDownUp size={17}/></button>
              <LocationSearch label="YOUR DESTINATION" placeholder="Where do you want to go?" selectedLocation={destinationLocation} onSelect={(location) => { setDestinationLocation(location); setDestination(location?.name || ""); setResults(null); setError(""); }}/>
            </div>
            <div className="rw-planner-bottom"><div className="rw-plan-note"><ShieldCheck size={15}/> Real locations · Road graph · Configured GTFS metro</div><button type="submit" className="rw-submit" disabled={loading || !permittedModes.length}>{loading ? <><span className="rw-button-spinner"/> Calculating</> : <>Find my route <ArrowRight size={17}/></>}</button></div>
            <div className="rw-journey-controls"><label>OPTIMIZE <select value={preference} onChange={(event) => setPreference(event.target.value)}><option value="fastest">Fastest journey</option><option value="cheapest">Lowest modelled road cost</option><option value="least_walking">Least walking</option><option value="fewest_transfers">Fewest transfers</option><option value="balanced">Balanced</option></select></label><div className="rw-mode-toggles"><span>TRAVEL BY</span><label><input type="checkbox" checked={permittedModes.includes("car")} onChange={() => toggleMode("car")}/> Car</label><label><input type="checkbox" checked={permittedModes.includes("metro")} onChange={() => toggleMode("metro")}/> Metro</label></div></div>
            {error && <div className="rw-error"><X size={15}/>{error}</div>}
          </form>
        </section>

        <section className="rw-map-section" id="map">
          <div className="rw-section-head"><div><span className="rw-kicker">02 / SPATIAL OVERVIEW</span><h2>The city is your<br/><em>playing field.</em></h2></div><p>See your route in context. Switch between road options and metro connections as the journey takes shape.</p></div>
          <div className="rw-map-frame">
            <div className="rw-map-frame-head"><div><span className="rw-map-live"/><strong>NETWORK VIEW</strong><small>{activeMap ? "ROUTE GEOMETRY LOADED" : "AWAITING YOUR JOURNEY"}</small></div><span>OPENSTREETMAP <span>·</span> LEAFLET</span></div>
            <div className="rw-map-canvas">
              <MapView journeyAlternative={selectedJourney} journeyOrigin={sourceLocation} journeyDestination={destinationLocation}/>
              {!activeMap && <div className="rw-map-empty"><div className="rw-map-empty-icon"><Compass size={25}/></div><span>YOUR MAP STARTS HERE</span><strong>Choose a destination.<br/>We'll take it from there.</strong><small>Real map geometry appears after a route is calculated.</small></div>}
              
            </div>
            <div className="rw-map-frame-foot"><span><i className="rw-legend-road"/> ROAD ROUTE</span><span><i className="rw-legend-metro"/> METRO LINE</span><span><i className="rw-legend-walk"/> WALKING ESTIMATE</span><span className="rw-map-disclaimer">Geometry shown only when supplied by routing data</span></div>
          </div>
        </section>

        {journeyPlan && <section className="rw-results" id="results">
          <div className="rw-section-head compact"><div><span className="rw-kicker">03 / UNIFIED JOURNEY OPTIONS</span><h2>Choose your <em>way through.</em></h2></div><p>{source} <ArrowRight size={13}/> {destination}</p></div>
          <div className="rw-result-grid">{journeyPlan.alternatives.map((item) => <button key={item.id} type="button" className={`rw-route-option ${selectedJourney?.id === item.id ? "selected" : ""}`} onClick={() => setSelectedJourneyId(item.id)}>
            <div className="rw-option-top"><span className={`rw-option-icon ${item.mode === "metro" ? "blue" : "lime"}`}>{item.mode === "metro" ? <TrainFront size={17}/> : <Route size={17}/>}</span><span>{item.label}</span>{selectedJourney?.id === item.id && <b>SELECTED</b>}</div>
            <strong className="rw-option-time">{formatDuration(item.estimated_duration_seconds)}</strong>
            <div className="rw-option-meta"><span>{formatDistance(item.total_distance_m)}</span><span>{item.mode === "metro" ? "Fare unavailable" : "Modelled road cost"}</span></div>
            <small>{item.transfer_count} transfers · {formatDistance(item.walking_distance_m)} walking</small>
          </button>)}</div>
          <div className="rw-selected-route"><div className="rw-selected-head"><div><span className="rw-kicker">JOURNEY BREAKDOWN</span><h3>{selectedJourney?.label || "Selected journey"} <span>· {journeyPlan.preference} preference</span></h3></div><span className="rw-route-status"><i/> INDICATIVE</span></div>
            <div className="rw-metric-row"><div><span>TOTAL DISTANCE</span><strong>{formatDistance(selectedJourney?.total_distance_m)}</strong></div><div><span>ESTIMATED TIME</span><strong>{formatDuration(selectedJourney?.estimated_duration_seconds)}</strong></div><div><span>WALKING</span><strong>{formatDistance(selectedJourney?.walking_distance_m)}</strong></div><div><span>TRANSFERS</span><strong>{selectedJourney?.transfer_count ?? 0}</strong></div></div>
            <div className="rw-journey-legs">{(selectedJourney?.legs || []).map((leg, index) => <article key={`${selectedJourney.id}-${index}`}><span className={`rw-leg-icon ${leg.mode}`}>{leg.mode === "metro" ? <TrainFront size={16}/> : leg.mode === "walk" ? <Footprints size={16}/> : <Route size={16}/>}</span><div><strong>{leg.mode.toUpperCase()} · {leg.start?.name} → {leg.end?.name}</strong><small>{formatDuration(leg.duration_seconds)} · {formatDistance(leg.distance_m)}</small><p>{leg.instructions?.[0]}</p></div></article>)}</div>
            <p className="rw-journey-warning">{(journeyPlan.warnings || []).join(" ")}</p>
          </div>
          <div className="rw-traffic-row"><div><Activity size={17}/><span><strong>Road scenario modelling</strong><small>Simulated conditions · Not live traffic</small></span></div><select value={trafficScenario} onChange={(event) => changeTraffic(event.target.value)} disabled={trafficLoading}><option value="normal">Normal</option><option value="moderate">Moderate</option><option value="heavy">Heavy</option></select>{trafficLoading && <small>Updating…</small>}</div>
        </section>}

        <section className="rw-network-section" id="network"><div className="rw-network-title"><div><span className="rw-kicker">04 / NETWORK INTELLIGENCE</span><h2>Clarity over<br/><em>assumptions.</em></h2></div><p>We show what the data supports — and make the gaps visible.</p></div><div className="rw-network-grid"><article><span className="rw-network-icon"><Route size={18}/></span><small>ROAD ROUTING</small><strong>C++ Dijkstra</strong><p>OpenStreetMap-derived road graph and route comparison.</p><b><i/> ENGINE INTEGRATED</b></article><article><span className="rw-network-icon"><TrainFront size={18}/></span><small>METRO NETWORK</small><strong>GTFS topology</strong><p>Configured feed supports station connectivity and indicative line paths.</p><b><i/> STATIC FEED</b></article><article><span className="rw-network-icon"><Footprints size={18}/></span><small>WALKING ACCESS</small><strong>Estimate only</strong><p>First and last-mile distances are not pedestrian-routed paths.</p><b className="muted"><i/> NOT ROUTED</b></article><article><span className="rw-network-icon"><Clock3 size={18}/></span><small>TIMETABLES</small><strong>Not connected</strong><p>Metro durations are distance-derived, not scheduled departures.</p><b className="muted"><i/> NO LIVE TIMES</b></article></div></section>
      </main>
      <footer className="rw-footer"><a className="rw-brand" href="#top"><span className="rw-brand-mark"><Route size={17}/></span><span>route<span>wise</span></span></a><p>Intelligent journeys. Transparent data.</p><small>© 2027 ROUTEWISE · BUILT FOR THE WAY CITIES MOVE</small></footer>
    </div>
  );
}
