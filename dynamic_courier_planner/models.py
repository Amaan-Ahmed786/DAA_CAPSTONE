import json
import random
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple


@dataclass
class Parcel:
    parcel_id: str
    weight: int          # Weight in kg
    priority: int        # Importance score (1-100)
    deadline: int        # Hours remaining until due (lower = more urgent)
    destination: str     # Target city node

    def __repr__(self) -> str:
        return (
            f"[{self.parcel_id}] Wt:{self.weight}kg | Prio:{self.priority} | "
            f"Due:{self.deadline}h | Dest:{self.destination}"
        )


class DynamicCityGraph:
    """Undirected weighted graph supporting dynamic road updates and closures."""

    def __init__(self) -> None:
        # Adjacency list: {node: {neighbor: weight}}
        self.adj: Dict[str, Dict[str, int]] = {}

    def add_node(self, node: str) -> None:
        if node not in self.adj:
            self.adj[node] = {}

    def add_or_update_road(self, u: str, v: str, distance: int) -> None:
        """Dynamically adds a road or updates its weight (e.g., traffic delay)."""
        if distance <= 0:
            raise ValueError("Road distance must be a positive integer.")
        self.add_node(u)
        self.add_node(v)
        self.adj[u][v] = distance
        self.adj[v][u] = distance

    def block_road(self, u: str, v: str) -> bool:
        """Dynamically removes a road (e.g., accident or road closure)."""
        removed = False
        if u in self.adj and v in self.adj[u]:
            del self.adj[u][v]
            removed = True
        if v in self.adj and u in self.adj[v]:
            del self.adj[v][u]
            removed = True
        return removed

    def get_neighbors(self, node: str) -> List[Tuple[str, int]]:
        return list(self.adj.get(node, {}).items())

    def nodes(self) -> List[str]:
        return list(self.adj.keys())

    def to_dict(self) -> Dict[str, Dict[str, int]]:
        return self.adj

    @classmethod
    def from_dict(cls, data: Dict[str, Dict[str, int]]) -> "DynamicCityGraph":
        graph = cls()
        for u, neighbors in data.items():
            graph.add_node(u)
            for v, dist in neighbors.items():
                graph.add_or_update_road(u, v, int(dist))
        return graph


class CourierSystem:
    """Holds the live state of parcels, city graph, and vehicle capacity."""

    def __init__(self, vehicle_capacity: int = 15, depot: str = "Depot") -> None:
        self.vehicle_capacity = vehicle_capacity
        self.depot = depot
        self.parcels: List[Parcel] = []
        self.graph = DynamicCityGraph()
        self.graph.add_node(depot)

    def add_parcel(self, parcel: Parcel) -> None:
        if parcel.destination not in self.graph.adj:
            raise ValueError(f"Destination '{parcel.destination}' does not exist in the city graph.")
        self.parcels.append(parcel)

    def remove_parcel(self, parcel_id: str) -> bool:
        for i, p in enumerate(self.parcels):
            if p.parcel_id == parcel_id:
                self.parcels.pop(i)
                return True
        return False

    def save_to_json(self, filepath: str) -> None:
        payload = {
            "depot": self.depot,
            "vehicle_capacity": self.vehicle_capacity,
            "parcels": [asdict(p) for p in self.parcels],
            "city_graph": self.graph.to_dict(),
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

    @classmethod
    def load_from_json(cls, filepath: str) -> "CourierSystem":
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        system = cls(
            vehicle_capacity=int(data["vehicle_capacity"]),
            depot=data.get("depot", "Depot"),
        )
        system.graph = DynamicCityGraph.from_dict(data["city_graph"])
        system.parcels = [Parcel(**p) for p in data["parcels"]]
        return system

    @classmethod
    def generate_random(
        cls, num_parcels: int, num_nodes: int, capacity: int, seed: Optional[int] = None
    ) -> "CourierSystem":
        """Dynamically generates a connected random city and parcel set."""
        rng = random.Random(seed)
        system = cls(vehicle_capacity=capacity, depot="Depot")
        nodes = ["Depot"] + [f"Zone_{i}" for i in range(1, num_nodes)]

        # Spanning tree guarantees full connectivity
        for i in range(1, num_nodes):
            parent = nodes[rng.randint(0, i - 1)]
            system.graph.add_or_update_road(parent, nodes[i], rng.randint(2, 18))

        # Extra random roads for alternate paths
        for _ in range(num_nodes * 2):
            u, v = rng.sample(nodes, 2)
            if v not in system.graph.adj[u]:
                system.graph.add_or_update_road(u, v, rng.randint(3, 25))

        # Random parcels
        customer_nodes = nodes[1:]
        for i in range(1, num_parcels + 1):
            system.add_parcel(
                Parcel(
                    parcel_id=f"P{i:03d}",
                    weight=rng.randint(1, max(2, min(12, capacity // 2))),
                    priority=rng.randint(10, 100),
                    deadline=rng.randint(1, 24),
                    destination=rng.choice(customer_nodes),
                )
            )
        return system