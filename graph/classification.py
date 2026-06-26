from typing import Any, Set


class GraphClassificationMixin:
    """
    Оптимизированная примесь для классификации графа.
    Использует соотношение V и E для быстрой фильтрации.
    """

    def is_tree(self) -> bool:
        """
        Условия дерева:
        1. E = V - 1
        2. Граф связан (все вершины достижимы)
        """
        if not self.adj_list:
            return False

        v_count = len(self.adj_list)
        e_count = len(self.get_edge_list())

        # Быстрая проверка: в дереве всегда на одно ребро меньше, чем вершин
        if e_count != v_count - 1:
            return False

        # Если ребер ровно V-1, нужно проверить только связность
        if not self.directed:
            # Для неориентированного: BFS из любой вершины должен найти все остальные
            start_v = next(iter(self.adj_list))     # Мы берем любую первую попавшуюся вершину из списка смежности
            visited = self._bfs_collect(start_v)    # Проходим алгоритмом в ширину, начиная с start_v
            return len(visited) == v_count          # Если кол-во посещенных вершин == общему количеству вершин => из начальной точки можно дойти до любой
        else:
            # Для ориентированного (Rooted Tree):
            # 1. Должен быть ровно 1 корень (in_degree = 0)
            # 2. Все остальные имеют in_degree = 1
            roots = [v for v in self.adj_list if self.get_in_degree(v) == 0]    # Ищем вершину, в которую ведут 0 дуг (корень)
            if len(roots) != 1:
                return False

            # 3. Проверка достижимости всех узлов из этого корня
            visited = self._dfs_directed(roots[0])
            return len(visited) == v_count

    def is_forest(self) -> bool:
        """
        Условия леса:
        1. E < V (если E >= V, цикл гарантирован)
        2. Граф ацикличен
        """
        v_count = len(self.adj_list)
        if v_count == 0:
            return True

        e_count = len(self.get_edge_list())

        # Если ребер столько же или больше, чем вершин — это точно не лес (есть циклы)
        if e_count >= v_count:
            return False

        # Если E < V, проверяем отсутствие циклов
        if not self.directed:
            visited = set()
            for vertex in self.adj_list:
                if vertex not in visited:
                    if self._has_cycle_undirected(vertex, -1, visited):
                        return False
            return True
        else:
            return not self._has_cycle_directed()

    def classify_graph(self) -> str:
        """
        Классификация на основе иерархии условий.
        """
        v_count = len(self.adj_list)
        e_count = len(self.get_edge_list())

        # 1. Если ребер слишком много, это гарантированно 'other' (есть циклы)
        if e_count >= v_count:
            return "other"

        # 2. Проверяем на дерево (требует E = V-1 и связность)
        if self.is_tree():
            return "tree"

        # 3. Проверяем на лес (требует E < V и ацикличность)
        if self.is_forest():
            return "forest"

        return "other"

    # --- Вспомогательные методы ---

    def _bfs_collect(self, start_vertex: Any) -> Set[Any]:
        """Простой BFS для сбора всех достижимых вершин."""
        visited = {start_vertex}
        queue = [start_vertex]
        while queue:
            current = queue.pop(0)
            for neighbor in self.adj_list[current]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)
        return visited

    def _has_cycle_undirected(self, vertex: Any, parent: Any, visited: Set[Any]) -> bool:
        visited.add(vertex)
        for neighbor in self.adj_list[vertex]:
            if neighbor not in visited:
                if self._has_cycle_undirected(neighbor, vertex, visited):
                    return True
            elif neighbor != parent:
                return True
        return False

    def _has_cycle_directed(self) -> bool:
        state = {v: 0 for v in self.adj_list}  # 0: белый, 1: серый, 2: черный
        for vertex in self.adj_list:
            if state[vertex] == 0:
                if self._has_cycle_directed_dfs(vertex, state):
                    return True
        return False

    def _has_cycle_directed_dfs(self, vertex: Any, state: dict) -> bool:
        state[vertex] = 1
        for neighbor in self.adj_list[vertex]:
            if state[neighbor] == 1: return True
            if state[neighbor] == 0:
                if self._has_cycle_directed_dfs(neighbor, state):
                    return True
        state[vertex] = 2
        return False