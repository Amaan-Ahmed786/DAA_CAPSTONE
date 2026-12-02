import os
import sys
from models import CourierSystem, Parcel
from simulator import run_full_plan, run_dynamic_delivery_simulation
from benchmark import run_benchmarks, DATASETS_DIR


def create_default_json_if_missing() -> str:
    """Creates a starter JSON file in datasets/ so the CLI works immediately."""
    os.makedirs(DATASETS_DIR, exist_ok=True)
    default_path = os.path.join(DATASETS_DIR, "starter_city.json")
    if not os.path.exists(default_path):
        system = CourierSystem(vehicle_capacity=15, depot="Depot")
        roads = [
            ("Depot", "Zone_A", 4),
            ("Depot", "Zone_B", 2),
            ("Zone_A", "Zone_B", 5),
            ("Zone_A", "Zone_C", 10),
            ("Zone_B", "Zone_D", 3),
            ("Zone_C", "Zone_D", 4),
            ("Zone_C", "Zone_E", 2),
            ("Zone_D", "Zone_E", 6),
        ]
        for u, v, d in roads:
            system.graph.add_or_update_road(u, v, d)

        starter_parcels = [
            Parcel("P101", 4, 60, 5, "Zone_A"),
            Parcel("P102", 6, 80, 2, "Zone_B"),
            Parcel("P103", 3, 40, 4, "Zone_C"),
            Parcel("P104", 5, 70, 2, "Zone_D"),
            Parcel("P105", 7, 95, 1, "Zone_E"),
            Parcel("P106", 2, 30, 6, "Zone_A"),
        ]
        for p in starter_parcels:
            system.add_parcel(p)
        system.save_to_json(default_path)
    return default_path


def display_state(system: CourierSystem) -> None:
    print(f"\n--- Live System State (Depot: {system.depot} | Capacity: {system.vehicle_capacity} kg) ---")
    print(f"City Nodes ({len(system.graph.nodes())}): {system.graph.nodes()}")
    print("Road Network:")
    for node, neighbors in system.graph.adj.items():
        links = ", ".join(f"{nbr}({dist}km)" for nbr, dist in neighbors.items())
        print(f"  {node:<8}: {links}")
    print(f"\nParcels ({len(system.parcels)}):")
    for p in system.parcels:
        print(f"  {p}")


def main() -> None:
    # Support passing an unseen JSON dataset directly via command line (great for viva!)
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        system = CourierSystem.load_from_json(sys.argv[1])
        print(f"[Loaded external dataset]: {sys.argv[1]}")
    else:
        starter_path = create_default_json_if_missing()
        system = CourierSystem.load_from_json(starter_path)
        print(f"[Loaded starter dataset]: {starter_path}")

    while True:
        print("\n" + "=" * 54)
        print("       DYNAMIC MINI-COURIER PLANNER — MAIN MENU")
        print("=" * 54)
        print("  [1] View live parcels, capacity & city graph")
        print("  [2] Run full planning pipeline (Sort + DP + Route)")
        print("  [3] Start LIVE mid-route dynamic simulation")
        print("  [4] Add / Remove parcel or change vehicle capacity")
        print("  [5] Update road traffic or block a road")
        print("  [6] Generate a new random city & parcel dataset")
        print("  [7] Load an external JSON dataset")
        print("  [8] Save current state to JSON")
        print("  [9] Run performance benchmarks & generate chart")
        print("  [0] Exit")

        choice = input("\nEnter choice (0-9): ").strip()

        if choice == "1":
            display_state(system)

        elif choice == "2":
            run_full_plan(system, show_dp=True)

        elif choice == "3":
            run_dynamic_delivery_simulation(system)

        elif choice == "4":
            print("  (a) Add parcel  |  (r) Remove parcel  |  (c) Change capacity")
            sub = input("  Choose (a/r/c): ").strip().lower()
            try:
                if sub == "a":
                    print(f"  Valid destinations: {[n for n in system.graph.nodes() if n != system.depot]}")
                    pid = input("  Parcel ID (e.g., P107): ").strip()
                    wt = int(input("  Weight (kg): ").strip())
                    prio = int(input("  Priority (1-100): ").strip())
                    due = int(input("  Deadline (hours): ").strip())
                    dest = input("  Destination node: ").strip()
                    system.add_parcel(Parcel(pid, wt, prio, due, dest))
                    print(f"  >> Added parcel {pid}.")
                elif sub == "r":
                    pid = input("  Parcel ID to remove: ").strip()
                    if system.remove_parcel(pid):
                        print(f"  >> Removed parcel {pid}.")
                    else:
                        print(f"  [!] Parcel {pid} not found.")
                elif sub == "c":
                    cap = int(input("  New vehicle capacity (kg): ").strip())
                    if cap <= 0:
                        raise ValueError("Capacity must be positive.")
                    system.vehicle_capacity = cap
                    print(f"  >> Vehicle capacity updated to {cap} kg.")
            except ValueError as e:
                print(f"  [!] Error: {e}")

        elif choice == "5":
            print(f"  Nodes: {system.graph.nodes()}")
            print("  (u) Add/Update road distance  |  (b) Block road")
            sub = input("  Choose (u/b): ").strip().lower()
            u = input("  Node 1: ").strip()
            v = input("  Node 2: ").strip()
            try:
                if sub == "u":
                    d = int(input("  Distance (km): ").strip())
                    system.graph.add_or_update_road(u, v, d)
                    print(f"  >> Road {u} <-> {v} set to {d} km.")
                elif sub == "b":
                    if system.graph.block_road(u, v):
                        print(f"  >> Road {u} <-> {v} blocked.")
                    else:
                        print(f"  [!] Road {u} <-> {v} does not exist.")
            except ValueError as e:
                print(f"  [!] Error: {e}")

        elif choice == "6":
            try:
                n_p = int(input("  Number of parcels (e.g., 10): ").strip())
                n_n = int(input("  Number of city nodes (e.g., 8): ").strip())
                cap = int(input("  Vehicle capacity in kg (e.g., 20): ").strip())
                system = CourierSystem.generate_random(n_p, n_n, cap)
                print(f"  >> Generated random city ({n_n} nodes) with {n_p} parcels.")
            except ValueError as e:
                print(f"  [!] Invalid number: {e}")

        elif choice == "7":
            if os.path.exists(DATASETS_DIR):
                print(f"  Available in datasets/: {os.listdir(DATASETS_DIR)}")
            path = input("  Enter JSON file path (or filename inside datasets/): ").strip()
            if not os.path.exists(path):
                path = os.path.join(DATASETS_DIR, path)
            try:
                system = CourierSystem.load_from_json(path)
                print(f"  >> Successfully loaded {path}.")
            except Exception as e:
                print(f"  [!] Failed to load JSON: {e}")

        elif choice == "8":
            os.makedirs(DATASETS_DIR, exist_ok=True)
            fname = input("  Filename to save (e.g., custom_case.json): ").strip()
            if not fname.endswith(".json"):
                fname += ".json"
            out_path = os.path.join(DATASETS_DIR, fname)
            system.save_to_json(out_path)
            print(f"  >> Saved current state to {out_path}.")

        elif choice == "9":
            run_benchmarks(show_plot=True)

        elif choice == "0":
            print("Exiting Dynamic Mini-Courier Planner.")
            break
        else:
            print("  [!] Invalid option. Choose 0-9.")


if __name__ == "__main__":
    main()