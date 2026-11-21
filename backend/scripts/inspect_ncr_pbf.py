
from pathlib import Path
from pyrosm import OSM

PROJECT_ROOT = Path(__file__).resolve().parents[2]

PBF_FILE = (
    PROJECT_ROOT
    / "data"
    / "road_network_ncr"
    / "northern-zone-261109.osm.pbf"
)

# Approximate Delhi NCR extraction boundary
WEST = 76.75
SOUTH = 28.35
EAST = 77.55
NORTH = 28.90

def main():
    print("Opening Northern India PBF...")
    print(f"File: {PBF_FILE}")
    
    if not PBF_FILE.exists():
        raise FileNotFoundError(PBF_FILE)

    osm = OSM(
        str(PBF_FILE),
        bounding_box=[WEST, SOUTH, EAST, NORTH],
        keep_metadata=False
    )

    print("\nExtracting driving network...")
    nodes, edges = osm.get_network(
        network_type="driving",
        nodes=True
    )

    print("\n========== EXTRACTION SUMMARY ==========")
    print("Nodes:", len(nodes))
    print("Edges:", len(edges))

    print("\n========== NODE COLUMNS ==========")
    print(nodes.columns.tolist())
    print("\nSample nodes:")
    print(nodes.head(3).to_string())

    print("\n========== EDGE COLUMNS ==========")
    print(edges.columns.tolist())
    print("\nSample edges:")
    print(edges.head(3).to_string())

    print("\n========== NETWORK ATTRIBUTES ==========")
    print("CRS:", edges.crs)
    print("Bounds:", edges.total_bounds)

    print("\nInspection completed.")

if __name__ == "__main__":
    main()
