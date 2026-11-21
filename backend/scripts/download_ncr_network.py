
import osmnx as ox
import networkx as nx

from pathlib import Path


CENTER_LAT = 28.6139
CENTER_LON = 77.2090

# Four overlapping tiles, each with a 17 km half-width.
TILE_OFFSET_LAT = 0.135
TILE_OFFSET_LON = 0.151
TILE_RADIUS = 17000

PROJECT_ROOT = Path(__file__).resolve().parents[2]

NETWORK_DIR = PROJECT_ROOT / "data" / "road_network_ncr"
TILE_DIR = NETWORK_DIR / "tiles"

NETWORK_DIR.mkdir(parents=True, exist_ok=True)
TILE_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = NETWORK_DIR / "delhi_ncr_drive.graphml"

TILES = {
    "north_west": (
        CENTER_LAT + TILE_OFFSET_LAT,
        CENTER_LON - TILE_OFFSET_LON
    ),
    "north_east": (
        CENTER_LAT + TILE_OFFSET_LAT,
        CENTER_LON + TILE_OFFSET_LON
    ),
    "south_west": (
        CENTER_LAT - TILE_OFFSET_LAT,
        CENTER_LON - TILE_OFFSET_LON
    ),
    "south_east": (
        CENTER_LAT - TILE_OFFSET_LAT,
        CENTER_LON + TILE_OFFSET_LON
    )
}


def download_tile(name, center):
    tile_file = TILE_DIR / f"{name}.graphml"

    # Reuse successfully downloaded tiles.
    if tile_file.exists():
        print(f"\nLoading cached tile: {name}")
        return ox.io.load_graphml(filepath=tile_file)

    print(f"\nDownloading tile: {name}")
    print("Center:", center)
    print("Tile radius:", TILE_RADIUS)

    graph = ox.graph.graph_from_point(
        center_point=center,
        dist=TILE_RADIUS,
        dist_type="bbox",
        network_type="drive",
        simplify=False,
        retain_all=True
    )

    ox.io.save_graphml(graph, filepath=tile_file)

    print("Tile downloaded successfully.")
    print("Nodes:", len(graph.nodes))
    print("Edges:", len(graph.edges))

    return graph


def download_network():
    ox.settings.overpass_url = (
        "https://overpass.private.coffee/api"
    )
    ox.settings.requests_timeout = 300
    ox.settings.use_cache = True
    ox.settings.overpass_rate_limit = True
    ox.settings.log_console = True

    print("\nStarting tiled Delhi NCR download...")
    print("Overpass:", ox.settings.overpass_url)

    tile_graphs = []

    for name, center in TILES.items():
        graph = download_tile(name, center)
        tile_graphs.append(graph)

    print("\nMerging overlapping road-network tiles...")

    merged_graph = nx.compose_all(tile_graphs)

    print("Merged unsimplified nodes:", len(merged_graph.nodes))
    print("Merged unsimplified edges:", len(merged_graph.edges))

    print("\nSimplifying merged road network...")

    final_graph = ox.simplification.simplify_graph(
        merged_graph
    )

    print("\nDelhi NCR download completed!")
    print("--------------------------------")
    print("Road nodes:", len(final_graph.nodes))
    print("Directed road segments:", len(final_graph.edges))
    print("--------------------------------")

    ox.io.save_graphml(
        final_graph,
        filepath=OUTPUT_FILE
    )

    print("\nFinal network saved:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    download_network()
