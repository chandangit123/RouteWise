
import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

export function getApiErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  if (error?.code === "ECONNABORTED") {
    return "The request took too long. Check that the backend is running and try again.";
  }
  if (!error?.response) {
    return error?.message === "Network Error"
      ? "Cannot reach RouteWise API. Make sure the backend is running."
      : fallback;
  }
  const detail = error.response.data?.detail;
  return typeof detail === "string" ? detail : fallback;
}

export const getCities = async () => {
  const response = await api.get("/api/cities");
  return response.data;
};

export const calculateRoute = async (source, destination, mode) => {
  const response = await api.post("/api/routes/calculate", {
    source,
    destination,
    mode,
  });

  return response.data;
};

export const compareRoutes = async (source, destination) => {
  const response = await api.post("/api/routes/compare", {
    source,
    destination,
  });

  return response.data;
};


export const getRouteGeometry = async (path) => {
  const response = await api.post("/api/routes/geometry", {
    path,
  });

  return response.data;
};


export const searchPlaces = async (query, signal) => {
  const response = await api.get("/api/places/search", {
    params: { q: query },
    signal,
    timeout: 18000,
  });

  return response.data;
};

export const calculateRoadRoute = async (
  source,
  destination,
  mode = "shortest"
) => {
  const response = await api.post("/api/road-routes/calculate", {
    source: {
      name: source.name,
      latitude: Number(source.lat),
      longitude: Number(source.lon),
    },
    destination: {
      name: destination.name,
      latitude: Number(destination.lat),
      longitude: Number(destination.lon),
    },
    mode,
  });

  return response.data;
};

export const compareRoadRoutes = async (source, destination, signal) => {
  const response = await api.post("/api/road-routes/compare", {
    source: {
      name: source.name,
      latitude: Number(source.lat),
      longitude: Number(source.lon),
    },
    destination: {
      name: destination.name,
      latitude: Number(destination.lat),
      longitude: Number(destination.lon),
    },
  }, { signal });

  return response.data;
};

export const updateTrafficScenario = async (scenario) => {
  const response = await api.post(
    "/api/road-network/traffic/scenario",
    { scenario }
  );

  return response.data;
};

export const getRoadRouteGeometry = async (path, mode) => {
  const response = await api.post("/api/road-routes/geometry", {
    path,
    mode,
  });

  return response.data;
};


export const getMetroStatus = async () => {
  const response = await api.get("/api/transit/metro/status");
  return response.data;
};

export const getNearbyMetroStations = async (latitude, longitude, limit = 5) => {
  const response = await api.get("/api/transit/metro/stations/nearby", {
    params: { latitude, longitude, limit },
  });
  return response.data;
};

export const planMetroJourney = async (origin, destination, options = {}) => {
  const response = await api.post("/api/transit/metro/plan", {
    origin: {
      name: origin.name,
      latitude: Number(origin.latitude ?? origin.lat),
      longitude: Number(origin.longitude ?? origin.lon ?? origin.lng),
    },
    destination: {
      name: destination.name,
      latitude: Number(destination.latitude ?? destination.lat),
      longitude: Number(destination.longitude ?? destination.lon ?? destination.lng),
    },
    strategy: options.strategy || "fastest",
    alternatives: options.alternatives || 3,
  });
  return response.data;
};

export default api;

export const planJourneys = async (origin, destination, options = {}) => {
  const response = await api.post("/api/journeys/plan", {
    origin: {
      name: origin.name,
      latitude: Number(origin.latitude ?? origin.lat),
      longitude: Number(origin.longitude ?? origin.lon ?? origin.lng),
    },
    destination: {
      name: destination.name,
      latitude: Number(destination.latitude ?? destination.lat),
      longitude: Number(destination.longitude ?? destination.lon ?? destination.lng),
    },
    preference: options.preference || "fastest",
    permitted_modes: options.permittedModes || ["car", "metro"],
    alternatives: options.alternatives || 8,
  });
  return response.data;
};
