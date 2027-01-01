import time
from threading import Lock
from fastapi import Query
from enum import Enum
from threading import RLock
from typing import Literal
import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from threading import RLock
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from .location_router import RealRoadRouter
from . import dijkstra_engine as engine


# Real road-network router
road_router = None
road_router_lock = RLock()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global road_router, metro_network, multimodal_router, journey_planner

    print("\nStarting RouteWise API...")
    print("Initializing real road network...")

    road_router = RealRoadRouter()

    print(f"Active network: {road_router.network_dir}")
    print(f"Road nodes: {len(road_router.nodes):,}")
    print(f"Directed edges: {road_router.edge_count:,}")
    print("Real-road routing is ready.")

    # Metro data is optional. Road routing remains available without it.
    if METRO_GTFS_PATH.exists():
        try:
            metro_network = MetroNetwork(METRO_GTFS_PATH)
            multimodal_router = MultimodalRouter(metro_network)
            journey_planner = JourneyPlanner(road_router, multimodal_router)
            print(f"Metro GTFS loaded: {metro_network.status()}")
            print(f"Unified mobility graph ready: {len(multimodal_router.graph.nodes)} nodes")
        except (ValueError, OSError) as error:
            metro_network = None
            multimodal_router = None
            journey_planner = JourneyPlanner(road_router, None)
            print(f"Metro GTFS could not be loaded: {error}")
    else:
        journey_planner = JourneyPlanner(road_router, None)
        print("Delhi Metro GTFS not configured; metro endpoints will report unavailable.")

    yield

    print("Shutting down RouteWise API...")
    road_router = None
    metro_network = None
    multimodal_router = None
    journey_planner = None

# --------------------------------------------------
# APPLICATION SETUP
# --------
# ------------------------------------------

app = FastAPI(
    title="Dijkstra Travel Planner API",
    version="2.0.0",
    lifespan=lifespan
)

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# ROUTE OPTIMIZATION MODES
# --------------------------------------------------

class OptimizationMode(str, Enum):
    SHORTEST = "shortest"
    CHEAPEST = "cheapest"
    FASTEST = "fastest"


MODE_MAPPING = {
    "shortest": engine.OptimizationMode.SHORTEST,
    "cheapest": engine.OptimizationMode.CHEAPEST,
    "fastest": engine.OptimizationMode.FASTEST,
}


# --------------------------------------------------
# SAMPLE TRANSPORTATION NETWORK
# --------------------------------------------------

graph = engine.Graph()

cities = [
    "Delhi",
    "Jaipur",
    "Lucknow",
    "Mumbai",
    "Ahmedabad",
]

CITY_COORDINATES = {
    "Delhi": (77.2090, 28.6139),
    "Jaipur": (75.7873, 26.9124),
    "Lucknow": (80.9462, 26.8467),
    "Mumbai": (72.8777, 19.0760),
    "Ahmedabad": (72.5714, 23.0225),
}

sample_routes = [
    ("Delhi", "Jaipur", 280, 500, 80, 1.2),
    ("Delhi", "Lucknow", 550, 900, 90, 1.3),
    ("Jaipur", "Mumbai", 1150, 1800, 85, 1.4),
    ("Lucknow", "Mumbai", 1350, 1600, 90, 1.2),
    ("Jaipur", "Ahmedabad", 660, 950, 85, 1.1),
    ("Ahmedabad", "Mumbai", 530, 800, 90, 1.2),
]

for source, destination, distance, cost, speed, traffic in sample_routes:
    graph.add_route(
        source,
        destination,
        distance,
        cost,
        speed,
        traffic
    )


# Prevent concurrent modifications while requests use the graph.
graph_lock = RLock()


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class RouteRequest(BaseModel):
    source: str = Field(min_length=1)
    destination: str = Field(min_length=1)
    mode: OptimizationMode = OptimizationMode.SHORTEST


class TrafficUpdateRequest(BaseModel):
    source: str = Field(min_length=1)
    destination: str = Field(min_length=1)
    traffic_multiplier: float = Field(ge=1.0)

from typing import Literal

class TrafficScenarioRequest(BaseModel):
    scenario: Literal["normal", "moderate", "heavy"]

class DirectConnectionRequest(BaseModel):
    source: str = Field(min_length=1)
    destination: str = Field(min_length=1)

class RouteGeometryRequest(BaseModel):
    path: list[str] = Field(min_length=2, max_length=20)

class LocationPoint(BaseModel):
    name: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class RealRouteRequest(BaseModel):
    source: LocationPoint
    destination: LocationPoint


class RealRouteCalculationRequest(RealRouteRequest):
    mode: str = "shortest"

class RoadRouteGeometryRequest(BaseModel):
    path: list[str] = Field(min_length=2, max_length=10000)
    mode: str = "shortest"
# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def calculate_route(source: str, destination: str, mode: str):

    if source not in cities:
        raise HTTPException(
            status_code=404,
            detail=f"Source city '{source}' does not exist."
        )

    if destination not in cities:
        raise HTTPException(
            status_code=404,
            detail=f"Destination city '{destination}' does not exist."
        )

    with graph_lock:
        result = graph.calculate_optimal_route(
            source,
            destination,
            MODE_MAPPING[mode]
        )

    if not result.found:
        raise HTTPException(
            status_code=404,
            detail="No route exists between the selected cities."
        )

    return {
        "found": result.found,
        "source": source,
        "destination": destination,
        "optimization": mode,
        "path": list(result.path),
        "total_distance_km": result.total_distance,
        "total_cost": result.total_cost,
        "total_time_hours": result.total_time,
        "total_weight": result.total_weight,
        "traversal_order": list(result.traversal_order),
        "number_of_stops": max(0, len(result.path) - 2),
    }


# --------------------------------------------------
# API ENDPOINTS
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to Dijkstra Travel Planner API",
        "status": "running",
        "engine": "C++ Dijkstra",
        "documentation": "/docs"
    }


@app.get("/api/cities")
def get_cities():
    return {
        "total_cities": len(cities),
        "cities": cities
    }


@app.post("/api/routes/calculate")
def calculate_route_endpoint(request: RouteRequest):

    return calculate_route(
        request.source.strip(),
        request.destination.strip(),
        request.mode.value
    )


@app.post("/api/routes/compare")
def compare_routes(request: DirectConnectionRequest):

    source = request.source.strip()
    destination = request.destination.strip()

    results = {}

    for mode in ["shortest", "cheapest", "fastest"]:
        try:
            results[mode] = calculate_route(
                source,
                destination,
                mode
            )
        except HTTPException as error:
            if error.status_code == 404:
                results[mode] = {
                    "found": False,
                    "message": error.detail
                }
            else:
                raise

    return {
        "source": source,
        "destination": destination,
        "comparisons": results
    }


@app.post("/api/traffic/update")
def update_traffic(request: TrafficUpdateRequest):

    source = request.source.strip()
    destination = request.destination.strip()

    if source not in cities or destination not in cities:
        raise HTTPException(
            status_code=404,
            detail="One or both cities do not exist."
        )

    with graph_lock:

        if not graph.has_direct_connection(source, destination):
            raise HTTPException(
                status_code=404,
                detail="No direct connection exists between these cities."
            )

        graph.update_traffic(
            source,
            destination,
            request.traffic_multiplier
        )

    return {
        "success": True,
        "source": source,
        "destination": destination,
        "new_traffic_multiplier": request.traffic_multiplier,
        "message": "Traffic updated successfully."
    }


@app.post("/api/routes/direct-connection")
def check_direct_connection(request: DirectConnectionRequest):

    source = request.source.strip()
    destination = request.destination.strip()

    if source not in cities or destination not in cities:
        raise HTTPException(
            status_code=404,
            detail="One or both cities do not exist."
        )

    with graph_lock:
        connected = graph.has_direct_connection(source, destination)

    return {
        "source": source,
        "destination": destination,
        "has_direct_connection": connected
    }


# --------------------------------------------------
# REAL ROAD GEOMETRY API
# --------------------------------------------------

@app.post("/api/routes/geometry")
def get_route_geometry(request: RouteGeometryRequest):

    path = request.path

    # Validate all cities
    for city in path:
        if city not in CITY_COORDINATES:
            raise HTTPException(
                status_code=404,
                detail=f"Coordinates unavailable for city: {city}"
            )

    # OSRM requires longitude,latitude
    coordinates = ";".join(
        f"{CITY_COORDINATES[city][0]},{CITY_COORDINATES[city][1]}"
        for city in path
    )

    url = (
        f"https://router.project-osrm.org/route/v1/driving/"
        f"{coordinates}"
    )

    params = {
        "overview": "full",
        "geometries": "geojson",
        "steps": "false"
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=25
        )
        response.raise_for_status()
        data = response.json()

    except requests.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Unable to connect to the road routing service."
        )

    if data.get("code") != "Ok" or not data.get("routes"):
        raise HTTPException(
            status_code=502,
            detail="No road route could be generated for the selected cities."
        )

    route = data["routes"][0]

    # OSRM GeoJSON uses [longitude, latitude].
    # Leaflet expects [latitude, longitude].
    coordinates = [
        [latitude, longitude]
        for longitude, latitude in route["geometry"]["coordinates"]
    ]

    return {
        "success": True,
        "path": path,
        "geometry": coordinates,
        "road_distance_km": round(route["distance"] / 1000, 2),
        "road_duration_hours": round(route["duration"] / 3600, 2),
        "geometry_source": "OSRM / OpenStreetMap"
    }


# --------------------------------------------------
# GEOCODING CONFIGURATION
# --------------------------------------------------

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

GEOCODING_HEADERS = {
    "User-Agent": "RouteWise/1.0 (Travel Planner Student Project)",
    "Accept-Language": "en"
}

geocoding_cache = {}
geocoding_lock = Lock()
last_geocoding_request = 0.0



# --------------------------------------------------
# DYNAMIC LOCATION SEARCH
# --------------------------------------------------

@app.get("/api/places/search")
def search_places(
    q: str = Query(..., min_length=2, max_length=120)
):
    global last_geocoding_request

    query = q.strip()

    if len(query) < 2:
        raise HTTPException(
            status_code=400,
            detail="Enter at least two characters."
        )

    cache_key = query.casefold()

    with geocoding_lock:

        # Return cached results without contacting Nominatim
        if cache_key in geocoding_cache:
            return {
                "query": query,
                "cached": True,
                "results": geocoding_cache[cache_key]
            }

        # Respect the public service's request interval
        elapsed = time.monotonic() - last_geocoding_request

        if elapsed < 1.0:
            time.sleep(1.0 - elapsed)

        try:
            response = requests.get(
                NOMINATIM_URL,
                params={
                    "q": query,
                    "format": "jsonv2",
                    "limit": 5,
                    "addressdetails": 1
                },
                headers=GEOCODING_HEADERS,
                timeout=15
            )

            last_geocoding_request = time.monotonic()
            response.raise_for_status()
            data = response.json()

        except requests.RequestException:
            raise HTTPException(
                status_code=502,
                detail="Location search service is temporarily unavailable."
            )

        results = []

        for item in data:
            results.append({
                "place_id": item.get("place_id"),
                "name": item.get("name") or item.get("display_name", "").split(",")[0],
                "display_name": item.get("display_name"),
                "latitude": float(item["lat"]),
                "longitude": float(item["lon"]),
                "type": item.get("type"),
                "category": item.get("category"),
                "address": item.get("address", {})
            })

        # Cache successful results, including empty searches
        geocoding_cache[cache_key] = results

        return {
            "query": query,
            "cached": False,
            "results": results
        }



@app.get("/api/road-network/status")
def road_network_status():

    if road_router is None:
        raise HTTPException(
            status_code=503,
            detail="Real road network is not initialized."
        )

    network_name = (
        "NCR OpenStreetMap Driving Network"
        if road_router.network_dir.name == "road_network_ncr"
        else "Delhi OpenStreetMap Driving Network"
    )

    return {
        "status": "ready",
        "network": network_name,
        "network_directory": str(road_router.network_dir),
        "nodes": len(road_router.nodes),
        "directed_edges": road_router.edge_count,
        "routing_engine": "C++ Dijkstra",
        "route_aware_snapping": True
    }

@app.post("/api/road-network/traffic/scenario")
def update_road_traffic_scenario(request: TrafficScenarioRequest):

    if road_router is None:
        raise HTTPException(
            status_code=503,
            detail="Real road network is not initialized."
        )

    try:
        with road_router_lock:
            result = road_router.apply_traffic_scenario(
                request.scenario
            )

        return {
            "status": "success",
            "message": "Traffic scenario applied successfully.",
            **result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.post("/api/road-routes/calculate")
def calculate_real_road_route(request: RealRouteCalculationRequest):
    if road_router is None:
        raise HTTPException(
            status_code=503,
            detail="Real road network is not initialized."
        )

    source = request.source.model_dump()
    destination = request.destination.model_dump()

    try:
        with road_router_lock:
            result = road_router.calculate_route(
                source,
                destination,
                request.mode.lower()
            )

        return {
            "source": source,
            "destination": destination,
            **result
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/api/road-routes/compare")
def compare_real_road_routes(request: RealRouteRequest):
    if road_router is None:
        raise HTTPException(
            status_code=503,
            detail="Real road network is not initialized."
        )

    source = request.source.model_dump()
    destination = request.destination.model_dump()

    try:
        with road_router_lock:
            results = road_router.compare_routes(
                source,
                destination
            )

        return {
            "source": source,
            "destination": destination,
            "routes": results
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

@app.post("/api/road-routes/geometry")
def get_real_road_geometry(request: RoadRouteGeometryRequest):
    if road_router is None:
        raise HTTPException(
            status_code=503,
            detail="Real road network is not initialized."
        )

    try:
        with road_router_lock:
            result = road_router.get_route_geometry(
                request.path,
                request.mode.lower()
            )

        return result

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


# --------------------------------------------------
# GTFS-BASED METRO NETWORK (INDICATIVE, NOT LIVE)
# --------------------------------------------------
from pathlib import Path as _Path
from .transit_router import MetroNetwork
from .multimodal_router import MultimodalRouter
from .journey_planner import JourneyPlanner

TRANSIT_DATA_DIR = _Path(__file__).resolve().parents[2] / "data" / "transit"
METRO_GTFS_PATH = TRANSIT_DATA_DIR / "delhi_metro_gtfs.zip"
metro_network = None
multimodal_router = None
journey_planner = None
metro_network_lock = RLock()


class TransitJourneyRequest(BaseModel):
    origin: LocationPoint
    destination: LocationPoint
    strategy: Literal["fastest", "cheapest", "fewest_transfers", "balanced"] = "fastest"
    alternatives: int = Field(default=3, ge=1, le=5)


@app.get("/api/transit/metro/status")
def metro_status():
    if metro_network is None:
        return {
            "status": "not_configured",
            "message": "Add a validated Delhi Metro GTFS ZIP at data/transit/delhi_metro_gtfs.zip.",
            "live_departures": False,
            "fare_available": False,
        }
    return metro_network.status()


@app.get("/api/transit/metro/stations/nearby")
def nearby_metro_stations(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    limit: int = Query(5, ge=1, le=20),
):
    if metro_network is None:
        raise HTTPException(
            status_code=503,
            detail="Delhi Metro GTFS data is not configured. Add a validated feed first.",
        )
    return {
        "stations": metro_network.nearby_stations(latitude, longitude, limit),
        "source": "configured static GTFS feed",
        "live_status": False,
    }


@app.post("/api/transit/metro/plan")
def plan_metro_journey(request: TransitJourneyRequest):
    if metro_network is None:
        raise HTTPException(
            status_code=503,
            detail="Delhi Metro GTFS data is not configured. Metro routing is unavailable until a validated feed is supplied.",
        )
    try:
        if multimodal_router is None:
            raise HTTPException(status_code=503, detail="Unified multimodal graph is not initialized.")
        with metro_network_lock:
            return multimodal_router.plan(
                request.origin.model_dump(),
                request.destination.model_dump(),
                strategy=request.strategy,
                alternatives=request.alternatives,
            )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

class JourneyPlanRequest(BaseModel):
    origin: LocationPoint
    destination: LocationPoint
    preference: Literal['fastest', 'cheapest', 'least_walking', 'fewest_transfers', 'balanced'] = 'fastest'
    permitted_modes: list[Literal['car', 'metro', 'walk']] = Field(default_factory=lambda: ['car', 'metro'], min_length=1)
    alternatives: int = Field(default=5, ge=1, le=8)
    departure_time: str | None = None
    constraints: dict = Field(default_factory=dict)


@app.post('/api/journeys/plan')
def plan_unified_journey(request: JourneyPlanRequest):
    if road_router is None or journey_planner is None:
        raise HTTPException(status_code=503, detail='Journey routing services are not initialized.')
    if request.departure_time:
        raise HTTPException(status_code=422, detail='Scheduled departure-time routing is not supported by the configured data.')
    if request.constraints:
        raise HTTPException(status_code=422, detail='Journey constraints are not yet supported; remove constraints and retry.')
    try:
        with road_router_lock, metro_network_lock:
            return journey_planner.plan(request.origin.model_dump(), request.destination.model_dump(),
                preference=request.preference, modes=request.permitted_modes, alternatives=request.alternatives)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
