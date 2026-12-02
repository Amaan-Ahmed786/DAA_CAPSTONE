from typing import List, Set, Tuple
from models import CourierSystem, Parcel
from algorithms import (
    merge_sort_parcels,
    knapsack_01,
    print_dp_table,
    nearest_neighbor_tsp,
)


def run_full_plan(
    system: CourierSystem, show_dp: bool = True
) -> Tuple[List[Parcel], List[str], float]:
    """
    Runs the full 4-algorithm pipeline on the current live CourierSystem state.
    Returns (selected_parcels, route_sequence, total_distance).
    """
    if not system.parcels:
        print("\n[!] No parcels available to plan.")
        return [], [], 0.0

    print("\n" + "=" * 68)
    print("         DYNAMIC MINI-COURIER PLANNER — LIVE EXECUTION TRACE")
    print("=" * 68)

    # 1. Merge Sort
    sorted_parcels = merge_sort_parcels(system.parcels)
    print(f"\n[1] Merge Sort — {len(sorted_parcels)} Parcels Prioritized (Deadline Asc, Priority Desc):")
    for p in sorted_parcels:
        print(f"    {p}")

    # 2. 0/1 Knapsack DP
    max_priority, selected_parcels, dp_table = knapsack_01(
        sorted_parcels, system.vehicle_capacity
    )
    if show_dp:
        print_dp_table(dp_table, sorted_parcels, system.vehicle_capacity)

    total_weight = sum(p.weight for p in selected_parcels)
    print(
        f"\n[2] 0/1 Knapsack DP — Optimal Packing Plan "
        f"(Weight: {total_weight}/{system.vehicle_capacity} kg | Max Priority: {max_priority}):"
    )
    for p in selected_parcels:
        print(f"    + {p}")

    if not selected_parcels:
        print("\n[!] No parcels fit within the current vehicle capacity.")
        return [], [], 0.0

    # 3. Dijkstra + Nearest-Neighbor TSP
    destinations = [p.destination for p in selected_parcels]
    try:
        route_seq, total_dist, legs = nearest_neighbor_tsp(
            system.graph, system.depot, destinations, return_node=system.depot
        )
    except ValueError as err:
        print(f"\n[!] Routing Error: {err}")
        return selected_parcels, [], 0.0

    print("\n[3] Dijkstra's Algorithm — Shortest-Path Legs:")
    for src, dst, dist, path in legs:
        print(f"    {src:<8} -> {dst:<8} | {dist:>5.1f} km | Path: {' -> '.join(path)}")

    print("\n[4] Nearest-Neighbor TSP — Final Delivery Route:")
    print("    Sequence: " + " -> ".join(route_seq))
    print(f"    Total Route Distance: {total_dist:.1f} km")
    print("=" * 68)

    return selected_parcels, route_seq, total_dist


def run_dynamic_delivery_simulation(system: CourierSystem) -> None:
    """
    Simulates a live delivery trip stop-by-stop.
    Allows injecting real-time traffic delays, road blockages, or new urgent
    deliveries mid-route, triggering instant Dijkstra + TSP re-routing.
    """
    selected_parcels, route_seq, _ = run_full_plan(system, show_dp=False)
    if not selected_parcels or not route_seq:
        return

    current_location = system.depot
    remaining_stops: Set[str] = {p.destination for p in selected_parcels}
    remaining_stops.discard(system.depot)
    distance_traveled = 0.0
    visited_history = [system.depot]

    print("\n" + "=" * 68)
    print("             LIVE MID-ROUTE DYNAMIC SIMULATION STARTED")
    print("=" * 68)

    while remaining_stops:
        # Dynamically compute best remaining route from current_location back to Depot
        try:
            sub_route, est_remaining, legs = nearest_neighbor_tsp(
                system.graph,
                current_location,
                list(remaining_stops),
                return_node=system.depot,
            )
        except ValueError as err:
            print(f"\n[CRITICAL] Cannot continue route: {err}")
            print("Tip: Re-open a blocked road or add an alternate road to recover.")
            return

        next_stop = sub_route[1]
        next_leg = legs[0]

        print(f"\nCurrent Location   : {current_location}")
        print(f"Remaining Stops    : {sorted(remaining_stops)}")
        print(f"Planned Next Leg   : {next_leg[0]} -> {next_leg[1]} ({next_leg[2]:.1f} km via {' -> '.join(next_leg[3])})")
        print(f"Est. Remaining Dist: {est_remaining:.1f} km")

        print("\nLive Event Options before departing:")
        print("  [1] Proceed to next stop")
        print("  [2] Inject traffic jam (increase road distance)")
        print("  [3] Block a road (road closure / accident)")
        print("  [4] Add a new urgent delivery stop mid-route")
        print("  [5] Abort simulation")

        choice = input("Select action (1-5): ").strip()

        if choice == "1":
            distance_traveled += next_leg[2]
            current_location = next_stop
            visited_history.append(current_location)
            remaining_stops.discard(current_location)
            print(f"  >> Arrived at {current_location}! Delivered parcels. (Traveled so far: {distance_traveled:.1f} km)")

        elif choice == "2":
            print(f"  Available nodes: {system.graph.nodes()}")
            u = input("  Road start node: ").strip()
            v = input("  Road end node: ").strip()
            try:
                new_dist = int(input("  New distance (km): ").strip())
                system.graph.add_or_update_road(u, v, new_dist)
                print(f"  >> Traffic updated: {u} <-> {v} is now {new_dist} km. Re-calculating route...")
            except ValueError as e:
                print(f"  [!] Invalid input: {e}")

        elif choice == "3":
            print(f"  Available nodes: {system.graph.nodes()}")
            u = input("  Road start node to block: ").strip()
            v = input("  Road end node to block: ").strip()
            if system.graph.block_road(u, v):
                print(f"  >> Road {u} <-> {v} BLOCKED! Re-calculating shortest paths...")
            else:
                print(f"  [!] Road {u} <-> {v} not found.")

        elif choice == "4":
            print(f"  Available nodes: {system.graph.nodes()}")
            dest = input("  New urgent stop node: ").strip()
            if dest in system.graph.adj and dest != current_location:
                remaining_stops.add(dest)
                print(f"  >> Urgent stop '{dest}' added! Re-optimizing delivery order...")
            else:
                print("  [!] Invalid or already-at destination node.")

        elif choice == "5":
            print("  >> Simulation aborted.")
            return
        else:
            print("  [!] Invalid choice. Please enter 1-5.")

    # Return to Depot
    try:
        _, return_dist, return_legs = nearest_neighbor_tsp(
            system.graph, current_location, [], return_node=system.depot
        )
        if return_legs:
            leg = return_legs[0]
            distance_traveled += return_dist
            visited_history.append(system.depot)
            print(f"\n  >> Returning to {system.depot}: {leg[0]} -> {leg[1]} ({leg[2]:.1f} km via {' -> '.join(leg[3])})")
    except ValueError as err:
        print(f"\n[!] Could not return to {system.depot}: {err}")
        return

    print("\n" + "=" * 68)
    print("                  SIMULATION COMPLETE")
    print("  Actual Path Visited : " + " -> ".join(visited_history))
    print(f"  Total Distance      : {distance_traveled:.1f} km")
    print("=" * 68)