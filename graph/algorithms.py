from typing import Dict, List, Tuple, Optional, Any, Union
import heapq
from collections import deque

class GraphAlgorithmsMixin:
    """Примесь с алгоритмами обхода, поиска путей и метрик."""

    def get_degree(self, vertex_id: Any) -> int:
        if vertex_id not in self.adj_list: return -1
        if self.directed:
            return len(self.adj_list[vertex_id]) + sum(1 for v in self.adj_list if vertex_id in self.adj_list[v])
        return len(self.adj_list[vertex_id])

    def get_in_degree(self, vertex_id: Any) -> int:
        if vertex_id not in self.adj_list: return -1
        return sum(1 for v in self.adj_list if vertex_id in self.adj_list[v])

    def get_isolated_vertices(self) -> List[Any]:
        return [v for v in self.adj_list if self.get_degree(v) == 0]

    def find_unique_neighbor(self, u: Any, v: Any) -> Optional[Any]:
        if u not in self.adj_list: return None
        neighbors_v = set(self.adj_list[v].keys()) if v in self.adj_list else set()
        unique_to_u = set(self.adj_list[u].keys()) - neighbors_v
        return list(unique_to_u)[0] if unique_to_u else None

    def find_vertices_with_less_in_degree(self, target_v: Any) -> List[Tuple[Any, int]]:
        if target_v not in self.adj_list: return []
        target_degree = self.get_in_degree(target_v)
        return [(v, self.get_in_degree(v)) for v in self.adj_list if v != target_v and self.get_in_degree(v) < target_degree]

    # Это основная функция для быстрого поиска вершины по длине пути (через bfs)
    def find_vertices_by_path_length(self, start_node: Any, max_k: int) -> dict:
        if start_node not in self.adj_list:
            return {}

        distances = {start_node: 0}
        queue = [(start_node, 0)]
        head = 0

        while head < len(queue):
            current_node, current_dist = queue[head]
            head += 1

            # УСЛОВИЕ СТОПА: если достигли лимита, не лезем к соседям
            if current_dist >= max_k:
                continue

            neighbors = self.adj_list[current_node]
            for neighbor in neighbors:
                if neighbor not in distances:
                    distances[neighbor] = current_dist + 1
                    queue.append((neighbor, current_dist + 1))

        return distances

    def find_mst_kruskal(self):
        """
        Находит минимальное остовное дерево (MST) алгоритмом Краскала.
        Возвращает: ((list_of_edges, total_weight), error_message)
        """
        # 1. ПРОВЕРКИ ЛОГИКИ (Внутри самого графа self - это и есть граф)
        if self.directed:
            return None, "Алгоритм Краскала предназначен только для неориентированных графов."

        if not self.weighted:
            return None, "Алгоритм Краскала предназначен только для взвешенных графов."

        # 2. ПОДГОТОВКА ДАННЫХ
        edges = self.get_edge_list()  # [(u, v, weight), ...]
        if not edges:
            return None, "В графе нет ребер для построения остова."

        # Сортируем ребра по весу (третий элемент в кортеже)
        edges.sort(key=lambda x: x[2])

        # Инициализация DSU (Системы непересекающихся множеств)
        vertices = list(self.adj_list.keys())
        parent = {v: v for v in vertices}
        rank = {v: 0 for v in vertices}

        def find(v):
            """Поиск корня с оптимизацией сжатия пути."""
            if parent[v] == v:
                return v
            parent[v] = find(parent[v])
            return parent[v]

        def union(root1, root2):
            """Объединение множеств по рангу."""
            if rank[root1] > rank[root2]:
                parent[root2] = root1
            else:
                parent[root1] = root2
                if rank[root1] == rank[root2]:
                    rank[root2] += 1

        # 3. ОСНОВНОЙ ЦИКЛ КРАСКАЛА
        mst = []
        total_weight = 0

        for u, v, weight in edges:
            root_u = find(u)
            root_v = find(v)

            # Если вершины в разных компонентах — добавляем ребро
            if root_u != root_v:
                union(root_u, root_v)
                mst.append((u, v, weight))
                total_weight += weight

        return (mst, total_weight), None

    def find_max_flow_edmonds_karp(self, source: Any, sink: Any) -> Tuple[Optional[dict], str]:
        """
        Находит максимальный поток алгоритмом Эдмондса-Карпа.
        Веса ребер рассматриваются как пропускные способности.
        """
        if not self.directed:
            return None, "Алгоритм максимального потока предназначен только для ориентированных графов."

        if not self.weighted:
            return None, "Алгоритм максимального потока требует взвешенный граф: веса ребер задают пропускные способности."

        if source not in self.adj_list or sink not in self.adj_list:
            return None, "Источник или сток отсутствует в графе."

        if source == sink:
            return None, "Источник и сток должны быть разными вершинами."

        vertices = list(self.adj_list.keys())
        residual = {v: {} for v in vertices}        # Остаточная сеть, для отмены выбора ребра
        original_edges = []
        print(vertices)

        for u in vertices:
            for v, capacity in self.adj_list[u].items():
                if capacity < 0:
                    return None, "Пропускные способности не могут быть отрицательными."
                if u == v:
                    continue
                residual[u][v] = residual[u].get(v, 0) + capacity
                residual[v].setdefault(u, 0)
                original_edges.append((u, v, capacity))

        def bfs_find_path():
            parent = {source: None}
            path_capacity = {source: float('inf')}
            queue = deque([source])

            while queue:
                u = queue.popleft()
                for v, capacity in residual[u].items():
                    if v not in parent and capacity > 1e-10:
                        parent[v] = u
                        path_capacity[v] = min(path_capacity[u], capacity)
                        if v == sink:
                            return parent, path_capacity[v]
                        queue.append(v)

            return parent, 0

        max_flow = 0
        augmenting_paths = []

        while True:
            parent, path_flow = bfs_find_path()
            if path_flow == 0:
                break

            path = []
            current = sink
            while current is not None:
                path.append(current)
                current = parent[current]
            path.reverse()

            augmenting_paths.append({
                'path': path,
                'flow': path_flow
            })
            max_flow += path_flow

            current = sink
            while current != source:
                previous = parent[current]
                residual[previous][current] -= path_flow
                residual[current][previous] = residual[current].get(previous, 0) + path_flow
                current = previous

        edge_flows = []
        for u, v, capacity in original_edges:
            flow = capacity - residual[u].get(v, 0)
            edge_flows.append({
                'from': u,
                'to': v,
                'capacity': capacity,
                'flow': flow
            })

        return {
            'max_flow': max_flow,
            'edge_flows': edge_flows,
            'augmenting_paths': augmenting_paths
        }, ""

    def find_shortest_path_dijkstra(self, start_node: Any, target_node: Any) -> Tuple[Optional[dict], str]:
        """
        Находит кратчайший путь и сам маршрут.
        Возвращает: (словарь_с_результатом, сообщение_об_ошибке)
        """
        if start_node not in self.adj_list or target_node not in self.adj_list:
            return None, "Одна или обе вершины отсутствуют в графе."

        if self.weighted:
            for u in self.adj_list:
                for v, weight in self.adj_list[u].items():
                    if weight < 0:
                        return None, "Ошибка: Дейкстра не работает с отрицательными весами."
        else:
            return None, "Ошибка: Дейкстра не работает с невзвешенными графами."

        distances = {vertex: float('inf') for vertex in self.adj_list}
        distances[start_node] = 0
        # Словарь для хранения предков: {текущая: откуда_пришли}
        previous = {vertex: None for vertex in self.adj_list}

        pq = [(0.0, start_node)]

        while pq:
            current_dist, u = heapq.heappop(pq)

            if current_dist > distances[u]:
                continue

            if u == target_node:
                break

            for v, weight in self.adj_list[u].items():
                edge_weight = weight if self.weighted else 1.0
                new_dist = current_dist + edge_weight

                if new_dist < distances[v]:
                    distances[v] = new_dist
                    previous[v] = u  # Запоминаем, что в v мы пришли из u
                    heapq.heappush(pq, (new_dist, v))

        if distances[target_node] == float('inf'):
            return None, f"Путь между {start_node} и {target_node} не существует."

        # Восстановление пути
        path = []
        current = target_node
        while current is not None:
            path.append(current)
            current = previous[current]
        path.reverse()  # Разворачиваем, чтобы было от старта к цели

        return {
            'distance': distances[target_node],
            'path': path
        }, ""

    def find_n_periphery_bellman_ford(self, start_node: Any, n_threshold: float) -> Tuple[Optional[List[Any]], str]:
        """
        Находит N-периферию: вершины, расстояние до которых > n_threshold.
        Использует алгоритм Беллмана-Форда.
        """
        if start_node not in self.adj_list:
            return None, "Стартовая вершина отсутствует в графе."

        # 1. Инициализация расстояний
        distances = {vertex: float('inf') for vertex in self.adj_list}
        distances[start_node] = 0
        vertices = list(self.adj_list.keys())

        # Получаем все ребра один раз для оптимизации
        edges = []
        for u in self.adj_list:
            for v, weight in self.adj_list[u].items():
                edges.append((u, v, weight if self.weighted else 1.0))

        # 2. Релаксация ребер (V-1 раз)
        for _ in range(len(vertices) - 1):      # Проходим V-1 раз, что гарантирует нахождение кратчайшего пути
            changed = False
            for u, v, weight in edges:
                if distances[u] != float('inf') and distances[u] + weight < distances[v]:   #
                    distances[v] = distances[u] + weight                                    # Основной алгоритм, нахождение кратчайшего пути
                    changed = True                                                          #
            if not changed:  # Оптимизация: если за итерацию ничего не обновилось, выходим
                break

        # 3. Проверка на отрицательные циклы (на всякий случай)
        for u, v, weight in edges:
            if distances[u] != float('inf') and distances[u] + weight < distances[v]:
                return None, "В графе обнаружен отрицательный цикл. Расстояния не определены."

        # 4. Формирование N-периферии
        periphery = [v for v, dist in distances.items() if dist > n_threshold]

        return periphery, ""

    # В отличие от алгоритма Беллмана-Форда (который ищет пути от одной вершины), Флойд-Уоршелл строит полную матрицу расстояний.
    def find_all_pairs_shortest_paths_floyd(self) -> Tuple[Optional[Dict[Any, Dict[Any, float]]], str]:
        """
        Алгоритм Флойда-Уоршелла.
        Находит кратчайшие пути между всеми парами вершин.
        Обрабатывает отрицательные циклы, помечая бесконечно уменьшающиеся пути как -inf.
        """
        vertices = list(self.adj_list.keys())
        # 1. Инициализация матрицы расстояний
        # dist[u][v] - кратчайшее расстояние от u до v
        dist = {u: {v: float('inf') for v in vertices} for u in vertices}

        for v in vertices:
            dist[v][v] = 0

        # 2. Заполнение начальных данных из списка смежности
        for u in self.adj_list:
            for v, weight in self.adj_list[u].items():
                w = weight if self.weighted else 1.0
                dist[u][v] = min(dist[u][v], w)

        # 3. Основной цикл (динамическое программирование). Очень тяжелый цикл O(V**3). Тяжело для больших графов, но эффективен на маленьких
        for k in vertices:
            for i in vertices:
                for j in vertices:
                    if dist[i][k] != float('inf') and dist[k][j] != float('inf'):
                        if dist[i][k] + dist[k][j] < dist[i][j]:
                            dist[i][j] = dist[i][k] + dist[k][j]

        # 4. Поиск и маркировка отрицательных циклов
        # Если после V итераций путь можно улучшить, значит вершина в цикле
        has_negative_cycle = False
        for i in vertices:
            for j in vertices:
                for k in vertices:
                    # Если k находится в отрицательном цикле и достижима
                    if dist[k][k] < 0 and dist[i][k] != float('inf') and dist[k][j] != float('inf'):
                        dist[i][j] = float('-inf')
                        has_negative_cycle = True

        message = "В графе обнаружены циклы отрицательного веса (-inf)." if has_negative_cycle else ""
        return dist, message


    # --- Вспомогательные внутренние алгоритмы обхода ---
    def _bfs(self, start_vertex: Any) -> set:
     visited, queue = {start_vertex}, [start_vertex]
     while queue:
         vertex = queue.pop(0)
         for neighbor in self.adj_list[vertex]:
             if neighbor not in visited:
                 visited.add(neighbor)
                 queue.append(neighbor)
     return visited

    def _dfs_directed(self, start_vertex: Any, visited: set = None) -> set:
     visited = visited or set()
     visited.add(start_vertex)
     for neighbor in self.adj_list[start_vertex]:
         if neighbor not in visited:
             self._dfs_directed(neighbor, visited)
     return visited

    # def _collect_component_directed(self, vertex: Any, component: set):
    #     component.add(vertex)
    #     for neighbor in self.adj_list[vertex]:
    #         if neighbor not in component: self._collect_component_directed(neighbor, component)
    #     for v in self.adj_list:
    #         if vertex in self.adj_list[v] and v not in component:
    #             self._collect_component_directed(v, component)