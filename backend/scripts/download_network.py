
import osmnx as ox
from pathlib import Path

# -----------------------------------------
# CONFIGURATION
# -----------------------------------------

CENTER_POINT = (28.6139, 77.2090)  # Delhi
NETWORK_RADIUS = 10000             # 10 km in each direction
NETWORK_TYPE = "drive"

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "road_network"

DATA_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = DATA_DIR / "delhi_drive.graphml"


# -----------------------------------------
# DOWNLOAD ROAD NETWORK
# -----------------------------------------

def download_network():

    print("\nDownloading OpenStreetMap road network...")
    print("Area: Delhi")
    print("Network type: Driving")
    print("Bounding distance: 10 km")

    ox.settings.use_cache = True
    ox.settings.log_console = True

    graph = ox.graph.graph_from_point(
        center_point=CENTER_POINT,
        dist=NETWORK_RADIUS,
        dist_type="bbox",
        network_type=NETWORK_TYPE,
        simplify=True,
        retain_all=True
    )

    print("\nNetwork download completed!")

    print("--------------------------------")
    print("Total road intersections:", len(graph.nodes))
    print("Total directed road segments:", len(graph.edges))
    print("--------------------------------")

    # Save the original geographic graph
    ox.io.save_graphml(
        graph,
        filepath=OUTPUT_FILE
    )

    print("\nGraph saved successfully:")
    print(OUTPUT_FILE)

    return graph


if __name__ == "__main__":
    download_network()
