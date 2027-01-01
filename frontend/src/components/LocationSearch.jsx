
import { useState } from "react";
import {
  Search,
  MapPin,
  Loader2,
  X,
  CheckCircle2,
  AlertCircle,
  LocateFixed,
} from "lucide-react";

import { searchPlaces } from "../services/api";

export default function LocationSearch({
  label,
  placeholder,
  selectedLocation,
  onSelect,
  allowCurrentLocation = false,
}) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [locationLoading, setLocationLoading] = useState(false);

  async function handleSearch(event) {
    event?.preventDefault();

    if (query.trim().length < 2) {
      setError("Enter at least two characters.");
      return;
    }

    setLoading(true);
    setError("");
    setResults([]);

    try {
      const data = await searchPlaces(query.trim());
      setResults(data.results || []);

      if (!data.results?.length) {
        setError("No locations found. Try another search.");
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to search locations. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  function useCurrentLocation() {
    if (!navigator.geolocation) {
      setError("Your browser does not support location access.");
      return;
    }

    setLocationLoading(true);
    setError("");
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        onSelect({
          place_id: "device-location",
          name: "Current location",
          display_name: "Location provided by your device",
          latitude: coords.latitude,
          longitude: coords.longitude,
        });
        setLocationLoading(false);
        setQuery("");
        setResults([]);
      },
      (positionError) => {
        const messages = {
          1: "Location permission was denied. Allow location access in your browser and try again.",
          2: "Your current location could not be determined. Try searching for a place instead.",
          3: "Location request timed out. Please try again.",
        };
        setError(messages[positionError.code] || "Unable to access your location.");
        setLocationLoading(false);
      },
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 }
    );
  }

  function handleSelect(location) {
    onSelect(location);
    setQuery("");
    setResults([]);
    setError("");
  }

  function clearSelection() {
    onSelect(null);
    setQuery("");
    setResults([]);
    setError("");
  }

  return (
    <div className="location-search">
      <label className="location-label">{label}</label>

      {selectedLocation ? (
        <div className="selected-location">
          <div className="selected-location-icon">
            <CheckCircle2 size={19} />
          </div>

          <div className="selected-location-details">
            <strong>{selectedLocation.name}</strong>
            <span>{selectedLocation.display_name}</span>
            <small>
              {selectedLocation.latitude.toFixed(4)},{" "}
              {selectedLocation.longitude.toFixed(4)}
            </small>
          </div>

          <button
            type="button"
            className="clear-location"
            onClick={clearSelection}
            aria-label="Clear selected location"
          >
            <X size={18} />
          </button>
        </div>
      ) : (
        <>
          <div className="location-search-form">
            <MapPin size={19} className="location-search-pin" />

            <input
              type="text"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  event.preventDefault();
                  handleSearch();
                }
              }}
              placeholder={placeholder}
              aria-label={label}
            />

            <button
              type="button"
              onClick={handleSearch}
              disabled={loading || query.trim().length < 2}
              aria-label="Search locations"
            >
              {loading ? (
                <Loader2 className="spin" size={18} />
              ) : (
                <Search size={18} />
              )}
            </button>
          </div>

          {allowCurrentLocation && (
            <button
              type="button"
              className="current-location-button"
              onClick={useCurrentLocation}
              disabled={locationLoading}
            >
              {locationLoading ? <Loader2 className="spin" size={15} /> : <LocateFixed size={15} />}
              {locationLoading ? "Finding your location..." : "Use my current location"}
            </button>
          )}

          {error && (
            <div className="location-error">
              <AlertCircle size={15} />
              {error}
            </div>
          )}

          {results.length > 0 && (
            <div className="location-results">
              <div className="location-results-heading">
                SEARCH RESULTS
              </div>

              {results.map((location) => (
                <button
                  type="button"
                  className="location-result"
                  key={location.place_id}
                  onClick={() => handleSelect(location)}
                >
                  <div className="result-pin">
                    <MapPin size={17} />
                  </div>

                  <div className="result-details">
                    <strong>{location.name}</strong>
                    <span>{location.display_name}</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
