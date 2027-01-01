import { useEffect, useState } from "react";
import { AlertCircle, Clock, Footprints, Loader2, TrainFront, Route } from "lucide-react";
import { getMetroStatus, planMetroJourney } from "../services/api";

function formatDuration(seconds) {
  const minutes = Math.max(0, Math.round(Number(seconds || 0) / 60));
  if (minutes < 60) return `${minutes} min`;
  return `${Math.floor(minutes / 60)} hr ${minutes % 60} min`;
}

function formatDistance(meters) {
  const value = Number(meters || 0);
  return value >= 1000 ? `${(value / 1000).toFixed(1)} km` : `${Math.round(value)} m`;
}

export default function MetroJourneyPanel({ origin, destination, onJourneyChange }) {
  const [status, setStatus] = useState(null);
  const [journey, setJourney] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function loadMetroJourney() {
      setLoading(true);
      setError("");
      setJourney(null);
      onJourneyChange?.(null);

      try {
        const networkStatus = await getMetroStatus();
        if (cancelled) return;
        setStatus(networkStatus);

        if (networkStatus.status !== "ready") {
          setLoading(false);
          return;
        }

        if (!origin || !destination) {
          setLoading(false);
          return;
        }

        const result = await planMetroJourney(origin, destination);
        if (!cancelled) {
          setJourney(result);
          onJourneyChange?.(result);
        }
      } catch (requestError) {
        if (!cancelled) {
          setError(
            requestError.response?.data?.detail ||
            "Metro journey information is temporarily unavailable."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadMetroJourney();
    return () => {
      cancelled = true;
    };
  }, [origin, destination, onJourneyChange]);

  return (
    <section className="metro-panel" aria-labelledby="metro-panel-title">
      <div className="metro-panel-heading">
        <div className="metro-panel-icon"><TrainFront size={20} /></div>
        <div>
          <span className="section-kicker">PUBLIC TRANSPORT</span>
          <h3 id="metro-panel-title">Metro journey</h3>
          <p>Station-to-station planning using a configured static transit feed.</p>
        </div>
      </div>

      {loading && (
        <div className="metro-state">
          <Loader2 className="spin" size={18} />
          Checking metro network and planning the journey...
        </div>
      )}

      {!loading && status?.status === "not_configured" && (
        <div className="metro-not-configured">
          <AlertCircle size={19} />
          <div>
            <strong>Metro data is not connected yet</strong>
            <p>{status.message || "A validated Delhi Metro GTFS feed is required before metro routes can be displayed."}</p>
          </div>
        </div>
      )}

      {!loading && error && (
        <div className="metro-not-configured">
          <AlertCircle size={19} />
          <div><strong>Metro route unavailable</strong><p>{error}</p></div>
        </div>
      )}

      {!loading && journey && (
        <>
          <div className="metro-summary">
            <div><span>Estimated total time</span><strong><Clock size={16} /> {formatDuration(journey.estimated_total_duration_seconds)}</strong></div>
            <div><span>Metro distance</span><strong><Route size={16} /> {formatDistance(journey.total_metro_distance_m)}</strong></div>
            <div><span>Line changes</span><strong>{journey.transfer_count}</strong></div>
          </div>
          <div className="metro-breakdown">
            <span>Metro legs <strong>{journey.legs.filter((leg) => leg.mode === "metro").length}</strong></span>
            <span>Transfer walks <strong>{journey.legs.filter((leg) => leg.mode === "walk").length}</strong></span>
          </div>

          <div className="metro-access-row">
            <Footprints size={17} />
            <span>Walk to <strong>{journey.origin_station.name}</strong></span>
            <strong>{formatDistance(journey.access_walk_m)}</strong>
          </div>

          <div className="metro-leg-summary" aria-label="Journey mode summary">
            {journey.legs.map((leg, index) => <span key={`mode-${index}`} className={leg.mode === "walk" ? "mode-chip walk" : "mode-chip metro"}>{leg.mode === "walk" ? "Walk" : leg.line}</span>)}
          </div>
          <div className="metro-legs">
            {journey.legs.map((leg, index) => (
              <div className="metro-leg" key={`${leg.from.stop_id}-${leg.to.stop_id}-${index}`}>
                <div className={`metro-leg-marker ${leg.mode === "walk" ? "walk" : ""}`}>
                  {leg.mode === "walk" ? <Footprints size={16} /> : <TrainFront size={16} />}
                </div>
                <div className="metro-leg-copy">
                  <strong>{leg.mode === "walk" ? "Station transfer" : leg.line}</strong>
                  <span>{leg.mode === "walk" ? `Change: ${leg.from.name} → ${leg.to.name}` : `${leg.from.name} → ${leg.to.name}`}</span>
                  <small>{formatDuration(leg.duration_seconds)} · {formatDistance(leg.distance_m)}</small>
                </div>
              </div>
            ))}
          </div>

          <div className="metro-access-row">
            <Footprints size={17} />
            <span>Walk from <strong>{journey.destination_station.name}</strong> to destination</span>
            <strong>{formatDistance(journey.egress_walk_m)}</strong>
          </div>

          <p className="metro-service-date">Service calendar checked for {journey.service_date}. Active service IDs: {(journey.active_service_ids || []).join(", ") || "not specified"}.</p>
          <p className="metro-disclaimer">{journey.data_quality?.warning || "Indicative estimate only. Confirm service details before travelling."}</p>
        </>
      )}
    </section>
  );
}
