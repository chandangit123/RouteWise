# RouteWise – Traffic-Aware Route Optimization System

RouteWise is a full-stack route optimization application that uses Dijkstra's shortest path algorithm and real-world road network data to calculate optimal routes between locations across Delhi NCR.

The application compares routes based on distance, estimated travel time, and cost, while supporting traffic-aware route recalculation and interactive map visualization.

## Key Features

- **Shortest Route:** Finds the route with minimum travel distance.
- **Fastest Route:** Optimizes estimated travel time using road speeds and traffic multipliers.
- **Cheapest Route:** Finds routes based on estimated travel cost.
- **Traffic Simulation:** Supports Normal, Moderate, and Heavy traffic scenarios.
- **Interactive Maps:** Displays road-level routes using Leaflet and OpenStreetMap.
- **Road Segment Analysis:** Visualizes traffic conditions, road types, distance, and estimated travel time for individual segments.
- **Route Comparison:** Compares multiple route optimization strategies.

## Technology Stack

- **Core Algorithm:** C++, Dijkstra's Algorithm
- **Backend:** Python, FastAPI, pybind11
- **Frontend:** React.js, Vite, JavaScript
- **Mapping:** Leaflet, OpenStreetMap
- **Build System:** CMake, MSVC
- **Traffic Integration:** Simulated traffic; TomTom Traffic API integration in progress

## Project Architecture

1. OpenStreetMap road network data is processed into nodes and directed edges.
2. The C++ routing engine constructs the graph and calculates optimal paths.
3. Python FastAPI exposes routing and traffic endpoints.
4. React communicates with the backend and displays route alternatives.
5. Leaflet renders route geometry and road-segment traffic conditions.

## Running Locally

### Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

**Note:** The C++ Python extension must be built using the provided CMake configuration before starting the backend. The road-network datasets are not included in this repository because of their size. Refer to the scripts in `backend/scripts/` to download and process the required data.

## Traffic Data Disclaimer

The current traffic scenarios use simulated traffic multipliers and do not represent live traffic conditions. TomTom live traffic integration is under development.

## Project Status

Core routing engine, backend APIs, frontend interface, route comparison, and simulated traffic visualization are implemented.