from typing import Dict, List, Tuple, Optional, Any
from copy import deepcopy


class GraphBase:
    """Базовый класс с хранением состояния и основными операциями."""

    def __init__(self, directed: bool = False, weighted: bool = False):
        self.directed = directed
        self.weighted = weighted
        self.adj_list: Dict[Any, Dict[Any, float]] = {}
        self.vertex_data: Dict[Any, Dict] = {}

    @classmethod
    def copy(cls, other: 'GraphBase'):
        graph = cls(directed=other.directed, weighted=other.weighted)
        graph.adj_list = deepcopy(other.adj_list)
        graph.vertex_data = deepcopy(other.vertex_data)
        return graph

    # === Методы для работы с вершинами ===
    def add_vertex(self, vertex_id: Any, **data) -> bool:
        if vertex_id in self.adj_list:
            return False
        self.adj_list[vertex_id] = {}
        self.vertex_data[vertex_id] = data
        return True

    def remove_vertex(self, vertex_id: Any) -> bool:
        if vertex_id not in self.adj_list:
            return False
        for v in list(self.adj_list.keys()):
            if vertex_id in self.adj_list[v]:
                del self.adj_list[v][vertex_id]
        del self.adj_list[vertex_id]
        if vertex_id in self.vertex_data:
            del self.vertex_data[vertex_id]
        return True

    def has_vertex(self, vertex_id: Any) -> bool:
        return vertex_id in self.adj_list

    def get_vertices(self) -> List[Any]:
        return list(self.adj_list.keys())

    # === Методы для работы с ребрами ===
    def add_edge(self, u: Any, v: Any, weight: float = 1.0) -> bool:
        if u not in self.adj_list or v not in self.adj_list:
            return False
        if v in self.adj_list[u]:
            return False
        if not self.weighted:
            weight = 1.0
        self.adj_list[u][v] = weight
        if not self.directed and u != v:
            self.adj_list[v][u] = weight
        return True

    def remove_edge(self, u: Any, v: Any) -> bool:
        if u not in self.adj_list or v not in self.adj_list[u]:
            return False
        del self.adj_list[u][v]
        if not self.directed and u != v and u in self.adj_list.get(v, {}):
            del self.adj_list[v][u]
        return True

    def has_edge(self, u: Any, v: Any) -> bool:
        return u in self.adj_list and v in self.adj_list[u]

    def get_edge_weight(self, u: Any, v: Any) -> Optional[float]:
        if self.has_edge(u, v):
            return self.adj_list[u][v]
        return None

    def get_adjacency_list(self) -> Dict:
        return deepcopy(self.adj_list)

    def get_edge_list(self) -> List[Tuple]:
        edges = []
        for u, neighbors in self.adj_list.items():
            for v, weight in neighbors.items():
                if not self.directed and u >= v:
                    continue
                if self.weighted:
                    edges.append((u, v, weight))
                else:
                    edges.append((u, v))
        return edges

    def equals(self, other: 'GraphBase') -> bool:
        if not isinstance(other, GraphBase) or self.directed != other.directed or self.weighted != other.weighted:
            return False
        if set(self.adj_list.keys()) != set(other.adj_list.keys()):
            return False
        for v in self.adj_list:
            self_neighbors = self.adj_list[v]
            other_neighbors = other.adj_list.get(v, {})
            if set(self_neighbors.keys()) != set(other_neighbors.keys()):
                return False
            if self.weighted:
                for neighbor, weight in self_neighbors.items():
                    if abs(weight - other_neighbors[neighbor]) > 1e-10:
                        return False
        return True

    def info(self) -> str:
        edges = self.get_edge_list()
        info_lines = [
            f"Тип: {'ориентированный' if self.directed else 'неориентированный'}",
            f"Веса: {'есть' if self.weighted else 'нет'}",
            f"Вершин: {len(self.adj_list)}",
            f"Ребер: {len(edges)}"
        ]
        # Изолированные вершины будут добавлены через метод примеси в итоговом классе,
        # но для базового info этого достаточно
        return "\n".join(info_lines)

    def __str__(self):
        return self.info()