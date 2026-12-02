import os
import time
from typing import Dict, List

import matplotlib.pyplot as plt

from models import CourierSystem
from algorithms import merge_sort_parcels, knapsack_01, nearest_neighbor_tsp

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASETS_DIR = os.path.join(BASE_DIR, "datasets")


def run_benchmarks(show_plot: bool = True) -> None:
    """
    Generates 4 scaling datasets, saves them as JSON files in datasets/,
    times each algorithmic phase, and exports runtime_chart.png.
    """
    os.makedirs(DATASETS_DIR, exist_ok=True)

    # (Label, num_parcels, num_nodes, vehicle_capacity)
    configs = [
        ("Small", 20, 15, 50),
        ("Medium", 100, 40, 120),
        ("Large", 300, 80, 200),
        ("X-Large", 600, 150, 300),
    ]

    results: List[Dict[str, object]] = []

    print("\n" + "=" * 80)
    print("           DYNAMIC MINI-COURIER PLANNER — PERFORMANCE BENCHMARK")
    print("=" * 80)
    print(
        f"{'Dataset':<10} | {'Parcels':>7} | {'Nodes':>5} | {'Cap':>4} | "
        f"{'Sort (ms)':>10} | {'Knapsack (ms)':>13} | {'Routing (ms)':>12}"
    )
    print("-" * 80)

    for label, n_parcels, n_nodes, cap in configs:
        system = CourierSystem.generate_random(
            num_parcels=n_parcels, num_nodes=n_nodes, capacity=cap, seed=42
        )
        json_path = os.path.join(DATASETS_DIR, f"dataset_{label.lower()}.json")
        system.save_to_json(json_path)

        # 1. Time Merge Sort
        t0 = time.perf_counter()
        sorted_parcels = merge_sort_parcels(system.parcels)
        t_sort = (time.perf_counter() - t0) * 1000

        # 2. Time 0/1 Knapsack DP
        t0 = time.perf_counter()
        _, selected_parcels, _ = knapsack_01(sorted_parcels, system.vehicle_capacity)
        t_knapsack = (time.perf_counter() - t0) * 1000

        # 3. Time Dijkstra + Nearest-Neighbor TSP
        destinations = [p.destination for p in selected_parcels]
        t0 = time.perf_counter()
        nearest_neighbor_tsp(system.graph, system.depot, destinations, return_node=system.depot)
        t_routing = (time.perf_counter() - t0) * 1000

        print(
            f"{label:<10} | {n_parcels:>7} | {n_nodes:>5} | {cap:>4} | "
            f"{t_sort:>10.3f} | {t_knapsack:>13.3f} | {t_routing:>12.3f}"
        )

        results.append(
            {
                "label": f"{label}\n({n_parcels}p, {n_nodes}n)",
                "sort": t_sort,
                "knapsack": t_knapsack,
                "routing": t_routing,
            }
        )

    print("=" * 80)
    print(f"Saved 4 JSON datasets to: {DATASETS_DIR}")

    # Generate Matplotlib Runtime Comparison Chart
    labels = [str(r["label"]) for r in results]
    sort_times = [float(r["sort"]) for r in results]
    knapsack_times = [float(r["knapsack"]) for r in results]
    routing_times = [float(r["routing"]) for r in results]

    plt.figure(figsize=(10, 6))
    plt.plot(labels, sort_times, marker="o", linewidth=2, label="Merge Sort — O(n log n)")
    plt.plot(labels, knapsack_times, marker="s", linewidth=2, label="0/1 Knapsack DP — O(n * W)")
    plt.plot(labels, routing_times, marker="^", linewidth=2, label="Dijkstra + Nearest-Neighbor TSP")

    plt.title("Dynamic Mini-Courier Planner: Runtime Scaling Comparison", fontsize=13, fontweight="bold")
    plt.xlabel("Dataset Size (Parcels, City Graph Nodes)", fontsize=11)
    plt.ylabel("Execution Time (milliseconds)", fontsize=11)
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.legend()
    plt.tight_layout()

    chart_path = os.path.join(BASE_DIR, "runtime_chart.png")
    plt.savefig(chart_path, dpi=150)
    print(f"Saved runtime chart to: {chart_path}")

    if show_plot:
        plt.show()


if __name__ == "__main__":
    run_benchmarks(show_plot=True)