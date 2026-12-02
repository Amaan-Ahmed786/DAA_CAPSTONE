import heapq
from typing import Dict, List, Optional, Tuple
from models import DynamicCityGraph, Parcel


# =====================================================================
# 1. MERGE SORT — Parcel Prioritization (Deadline Asc, Priority Desc)
# =====================================================================

def _is_higher_priority(p1: Parcel, p2: Parcel) -> bool:
    """Earlier deadline comes first; ties broken by higher priority score."""
    if p1.deadline != p2.deadline:
        return p1.deadline < p2.deadline
    return p1.priority >= p2.priority


def _merge(left: List[Parcel], right: List[Parcel]) -> List[Parcel]:
    merged: List[Parcel] = []
    i = j = 0
    while i < len(left) and j < len(right):
        if _is_higher_priority(left[i], right[j]):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def merge_sort_parcels(parcels: List[Parcel]) -> List[Parcel]:
    """
    Stable Merge Sort for Parcel objects.
    Time Complexity: O(n log n) | Space Complexity: O(n)
    """
    if len(parcels) <= 1:
        return list(parcels)

    mid = len(parcels) // 2
    left_half = merge_sort_parcels(parcels[:mid])
    right_half = merge_sort_parcels(parcels[mid:])
    return _merge(left_half, right_half)


# =====================================================================
# 2. 0/1 KNAPSACK (DYNAMIC PROGRAMMING) — Optimal Box Filling
# =====================================================================

def knapsack_01(
    parcels: List[Parcel], capacity: int
) -> Tuple[int, List[Parcel], List[List[int]]]:
    """
    Bottom-Up 0/1 Knapsack DP maximizing total priority within `capacity`.
    Time Complexity: O(n * W) | Space Complexity: O(n * W)
    """
    n = len(parcels)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        parcel = parcels[i - 1]
        for w in range(capacity + 1):
            if parcel.weight <= w:
                include_val = parcel.priority + dp[i - 1][w - parcel.weight]
                exclude_val = dp[i - 1][w]
                dp[i][w] = max(include_val, exclude_val)
            else:
                dp[i][w] = dp[i - 1][w]

    # Backtrack to recover selected parcels
    selected: List[Parcel] = []
    w = capacity
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            chosen = parcels[i - 1]
            selected.append(chosen)
            w -= chosen.weight

    selected.reverse()
    return dp[n][capacity], selected, dp


def print_dp_table(dp: List[List[int]], parcels: List[Parcel], capacity: int) -> None:
    """Prints the 2D DP table cleanly (best for capacity <= 25)."""
    if capacity > 25 or len(parcels) > 15:
        print(f"\n[DP Table omitted: {len(parcels)} parcels x {capacity} kg is too wide for terminal]")
        return

    print("\n--- 0/1 Knapsack DP Table (Rows: Parcels, Cols: Capacity 0..W) ---")
    header = "Parcel \\ Cap | " + " ".join(f"{w:>3}" for w in range(capacity + 1))
    print(header)
    print("-" * len(header))

    for i in range(len(dp)):
        label = "0 (None)" if i == 0 else f"{parcels[i - 1].parcel_id} (w={parcels[i - 1].weight})"
        row_vals = " ".join(f"{val:>3}" for val in dp[i])
        print(f"{label:<12} | {row_vals}")


# =====================================================================
# 3. DIJKSTRA'S ALGORITHM — Shortest Paths on DynamicCityGraph
# =====================================================================

def dijkstra(
    graph: DynamicCityGraph, start: str
) -> Tuple[Dict[str, float], Dict[str, Optional[str]]]:
    """
    Computes shortest paths from `start` using a binary min-heap.
    Time Complexity: O((V + E) log V) | Space Complexity: O(V)
    """
    distances: Dict[str, float] = {node: float("inf") for node in graph.nodes()}
    previous: Dict[str, Optional[str]] = {node: None for node in graph.nodes()}

    if start not in distances:
        raise ValueError(f"Start node '{start}' does not exist in the city graph.")

    distances[start] = 0.0
    pq: List[Tuple[float, str]] = [(0.0, start)]

    while pq:
        current_dist, current_node = heapq.heappop(pq)
        if current_dist > distances[current_node]:
            continue

        for neighbor, weight in graph.get_neighbors(current_node):
            new_dist = current_dist + weight
            if new_dist < distances[neighbor]:
                distances[neighbor] = new_dist
                previous[neighbor] = current_node
                heapq.heappush(pq, (new_dist, neighbor))

    return distances, previous


def reconstruct_path(
    previous: Dict[str, Optional[str]], start: str, target: str
) -> List[str]:
    """Reconstructs the exact node-by-node path from `start` to `target`."""
    path: List[str] = []
    curr: Optional[str] = target
    while curr is not None:
        path.append(curr)
        if curr == start:
            break
        curr = previous[curr]
    path.reverse()
    return path if path and path[0] == start else []


# =====================================================================
# 4. NEAREST-NEIGHBOR TSP — Dynamic Route Ordering & Re-Planning
# =====================================================================

def nearest_neighbor_tsp(
    graph: DynamicCityGraph,
    start_node: str,
    destinations: List[str],
    return_node: Optional[str] = None,
) -> Tuple[List[str], float, List[Tuple[str, str, float, List[str]]]]:
    """
    Orders delivery stops using Nearest-Neighbor TSP starting at `start_node`
    and finishing at `return_node` (defaults to `start_node`).
    Supports mid-route re-planning when `start_node` != `return_node`.
    """
    final_destination = return_node if return_node is not None else start_node
    unvisited = set(destinations)
    unvisited.discard(start_node)

    current = start_node
    route_sequence: List[str] = [start_node]
    legs: List[Tuple[str, str, float, List[str]]] = []
    total_distance: float = 0.0

    while unvisited:
        distances, previous = dijkstra(graph, current)
        nearest_stop = min(unvisited, key=lambda node: distances.get(node, float("inf")))
        leg_dist = distances.get(nearest_stop, float("inf"))

        if leg_dist == float("inf"):
            raise ValueError(
                f"Destination '{nearest_stop}' is unreachable from '{current}' "
                f"(possible road blockage)."
            )

        path = reconstruct_path(previous, current, nearest_stop)
        legs.append((current, nearest_stop, leg_dist, path))
        total_distance += leg_dist
        route_sequence.append(nearest_stop)
        unvisited.remove(nearest_stop)
        current = nearest_stop

    # Return to the Depot (or specified return_node)
    if current != final_destination:
        distances, previous = dijkstra(graph, current)
        return_dist = distances.get(final_destination, float("inf"))
        if return_dist == float("inf"):
            raise ValueError(
                f"Return node '{final_destination}' is unreachable from '{current}'."
            )
        return_path = reconstruct_path(previous, current, final_destination)
        legs.append((current, final_destination, return_dist, return_path))
        total_distance += return_dist
        route_sequence.append(final_destination)

    return route_sequence, total_distance, legs