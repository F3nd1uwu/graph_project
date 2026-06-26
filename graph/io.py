import json
import os
from typing import List, Tuple


class GraphIOMixin:
    """Примесь для загрузки и сохранения графа."""

    @classmethod
    def from_file(cls, filename: str):
        ext = os.path.splitext(filename)[1].lower()
        if ext == '.json':
            return cls._from_json(filename)
        return cls._from_edge_list(filename)

    @classmethod
    def _from_json(cls, filename: str):
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
        graph = cls(directed=data.get('directed', False), weighted=data.get('weighted', False))
        for vertex in data.get('vertices', []):
            if isinstance(vertex, dict):
                graph.add_vertex(vertex['id'], **vertex.get('data', {}))
            else:
                graph.add_vertex(vertex)
        for edge in data.get('edges', []):
            graph.add_edge(edge['from'], edge['to'], edge.get('weight', 1.0))
        return graph

    @classmethod
    def _from_edge_list(cls, filename: str):
        graph = cls()
        with open(filename, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        if lines:
            params = lines[0].strip().split()
            if len(params) >= 2:
                graph.directed = params[0].lower() == 'directed'
                graph.weighted = params[1].lower() == 'weighted'
        for line in lines[1:]:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split()
            if len(parts) >= 2:
                u, v = parts[0], parts[1]
                weight = float(parts[2]) if len(parts) > 2 and graph.weighted else 1.0
                if u not in graph.adj_list: graph.add_vertex(u)
                if v not in graph.adj_list: graph.add_vertex(v)
                graph.add_edge(u, v, weight)
        return graph

    @classmethod
    def from_edges(cls, edges: List[Tuple], directed: bool = False, weighted: bool = False):
        graph = cls(directed=directed, weighted=weighted)
        for edge in edges:
            u, v, w = edge if len(edge) == 3 else (*edge, 1.0)
            if u not in graph.adj_list: graph.add_vertex(u)
            if v not in graph.adj_list: graph.add_vertex(v)
            graph.add_edge(u, v, w)
        return graph

    def save_to_file(self, filename: str, format: str = 'json') -> bool:
        try:
            if format == 'json':
                self._save_json(filename)
            elif format == 'edge_list':
                self._save_edge_list(filename)
            elif format == 'adj_list':
                self._save_adj_list(filename)
            else:
                return False
            return True
        except Exception as e:
            print(f"Ошибка сохранения: {e}")
            return False

    def _save_json(self, filename: str):
        data = {
            'directed': self.directed,
            'weighted': self.weighted,
            'vertices': [{'id': v, 'data': self.vertex_data.get(v, {})} for v in self.adj_list],
            'edges': []
        }
        for u, neighbors in self.adj_list.items():
            for v, weight in neighbors.items():
                if not self.directed and u >= v: continue
                edge = {'from': u, 'to': v}
                if self.weighted: edge['weight'] = weight
                data['edges'].append(edge)
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def _save_edge_list(self, filename: str):
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(
                f"{'directed' if self.directed else 'undirected'} {'weighted' if self.weighted else 'unweighted'}\n")
            f.write("# source target [weight]\n")
            for u, neighbors in self.adj_list.items():
                for v, weight in neighbors.items():
                    if not self.directed and u >= v: continue
                    f.write(f"{u} {v} {weight}\n" if self.weighted else f"{u} {v}\n")

    def _save_adj_list(self, filename: str):
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"Directed: {self.directed}\nWeighted: {self.weighted}\n")
            f.write(f"Vertices: {len(self.adj_list)}\nEdges: {len(self.get_edge_list())}\n" + "-" * 50 + "\n")
            for v in sorted(self.adj_list.keys(), key=str):
                neighbors = self.adj_list[v]
                if neighbors:
                    neigh_str = ", ".join(f"{n}({w})" if self.weighted else str(n) for n, w in neighbors.items())
                    f.write(f"{v} -> {neigh_str}\n")
                else:
                    f.write(f"{v} -> (изолирована)\n")