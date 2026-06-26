from typing import List, Any
from graph.graph import Graph


class UIAnalysisMixin:
    """Примесь для аналитики, классификации и алгоритмов графа."""

    def _show_adjacency_list(self):
        if not self.graph: return print("Сначала создайте граф")
        print("\n" + "=" * 60 + "\nПОЛНЫЙ СПИСОК СМЕЖНОСТИ:\n" + "=" * 60)
        for v in sorted(self.graph.get_vertices(), key=str):
            neighbors = self.graph.adj_list[v]
            if neighbors:
                neigh_str = ", ".join(f"{n}({w})" if self.graph.weighted else str(n) for n, w in neighbors.items())
                print(f"{v} -> {neigh_str}")
            else:
                print(f"{v} -> (изолирована)")
        input("\nНажмите Enter для продолжения...")

    def _classify_graph(self):
        if not self.graph: return print("Сначала создайте или загрузите граф")
        print("\n" + "=" * 60 + "\nКЛАССИФИКАЦИЯ ГРАФА\n" + "=" * 60)
        classification = self.graph.classify_graph()

        print(f"\nТип графа: {'Ориентированный' if self.graph.directed else 'Неориентированный'}")
        print(f"Взвешенность: {'Взвешенный' if self.graph.weighted else 'Невзвешенный'}")
        print(f"Количество вершин: {len(self.graph.get_vertices())}")
        print(f"Количество ребер: {len(self.graph.get_edge_list())}\n" + "-" * 40)

        if classification == 'tree':
            print("РЕЗУЛЬТАТ: ГРАФ ЯВЛЯЕТСЯ ДЕРЕВОМ\n\nСвойства дерева:\n✓ Связный граф\n✓ Не содержит циклов")
            print(
                f"✓ Количество ребер = количество вершин - 1 ({len(self.graph.get_edge_list())} = {len(self.graph.get_vertices())} - 1)")
            if self.graph.directed:
                print("✓ Есть корень (вершина с нулевой степенью захода)\n✓ Из корня достижимы все вершины")

        elif classification == 'forest':
            print(
                "РЕЗУЛЬТАТ: ГРАФ ЯВЛЯЕТСЯ ЛЕСОМ\n\nСвойства леса:\n✓ Не содержит циклов\n✓ Состоит из нескольких компонент связности")
            components = self._find_components()
            print(f"✓ Количество компонент: {len(components)}")
            if len(components) <= 10:
                print("\nКомпоненты связности:")
                for i, comp in enumerate(components, 1):
                    print(f"  Компонента {i}: {sorted(comp, key=str)} (вершин: {len(comp)})")
            else:
                print(f"  Компонент слишком много ({len(components)}), подробный список не показывается")

        else:
            print("РЕЗУЛЬТАТ: ГРАФ НЕ ЯВЛЯЕТСЯ НИ ДЕРЕВОМ, НИ ЛЕСОМ\n\nПричины:")
            has_cycle = self.graph._has_cycle_directed() if self.graph.directed else any(
                self.graph._has_cycle_undirected(v, -1, set()) for v in self.graph.adj_list)
            if has_cycle: print("✗ Граф содержит циклы")

            if not self.graph.directed:
                components = self._find_components()
                if len(components) > 1:
                    print(f"✗ Граф несвязный (имеет {len(components)} компоненты связности)")
            else:
                roots = [v for v in self.graph.adj_list if self.graph.get_in_degree(v) == 0]
                if len(roots) != 1: print(f"✗ Количество корней = {len(roots)} (должно быть 1 для дерева)")
                if roots and len(self.graph._dfs_directed(roots[0])) != len(self.graph.adj_list):
                    print(f"✗ Из корня {roots[0]} достижимы не все вершины")

        print("\n" + "=" * 60)
        input("\nНажмите Enter для продолжения...")

    def _find_components(self) -> List[set]:
        if not self.graph or self.graph.directed: return []
        visited, components = set(), []
        for vertex in self.graph.adj_list:
            if vertex not in visited:
                component = set()
                self._dfs_collect_component(vertex, component, visited)
                components.append(component)
        return components

    def _dfs_collect_component(self, vertex: Any, component: set, visited: set):
        visited.add(vertex)
        component.add(vertex)
        for neighbor in self.graph.adj_list[vertex]:
            if neighbor not in visited: self._dfs_collect_component(neighbor, component, visited)

    def _find_unique_neighbor(self):
        line = input('Введите вершины u и v через пробел:\n').split()
        if len(line) < 2: return print("Ошибка: необходимо ввести две вершины.")
        u, v = line[0], line[1]

        if not self.graph.has_vertex(u): return print(f"Ошибка: Вершина '{u}' не найдена.")
        result = self.graph.find_unique_neighbor(u, v)
        if result:
            print(f"Найдена вершина: {result}\n(Существует дуга {u}->{result}, но нет дуги {v}->{result})")
        else:
            print("Такая вершина не найдена")

    def _find_less_in_degree(self):
        target = input("Введите ID эталонной вершины: ")
        if not self.graph.has_vertex(target): return print(f"Ошибка: Вершина '{target}' не найдена.")

        target_deg = self.graph.get_in_degree(target)
        results = self.graph.find_vertices_with_less_in_degree(target)

        print(f"\nРезультаты сравнения (эталон '{target}', полустепень захода: {target_deg}):")
        if not results:
            print("Вершин с меньшей полустепенью захода нет.")
        else:
            print(f"Найдено вершин: {len(results)}")
            for v, deg in sorted(results, key=lambda x: x[1]): print(f" - {v} (степень захода: {deg})")

    def _compare_graphs(self):
        if not self.graph: return print("Сначала создайте или загрузите граф")
        print("\n" + "=" * 60 + "\nСРАВНЕНИЕ ГРАФОВ\n" + "=" * 60)
        print("1. Загрузить из файла\n2. Создать новый граф\n3. Использовать текущий (самосравнение)")
        choice = input("Выберите действие (1-3): ").strip()

        other_graph = None
        if choice == '1':
            try:
                other_graph = Graph.from_file(input("Имя файла: ").strip())
            except Exception as e:
                return print(f"Ошибка: {e}")
        elif choice == '2':
            # Упрощенная логика создания для примера, можно вынести в отдельный метод
            other_graph = Graph()
            print("Для полного создания графа рекомендуется загрузить его из файла.")
            return
        elif choice == '3':
            other_graph = self.graph
        else:
            return print("Неверный выбор")

        print("\n" + "-" * 40 + "\nРЕЗУЛЬТАТЫ СРАВНЕНИЯ:\n" + "-" * 40)
        if self.graph.equals(other_graph):
            print("ГРАФЫ СОВПАДАЮТ\nГрафы идентичны по структуре и весам")
        else:
            print("ГРАФЫ РАЗЛИЧАЮТСЯ")
            # Основная аналитика расхождений
            if self.graph.directed != other_graph.directed: print(" Разные типы ориентированности")
            if self.graph.weighted != other_graph.weighted: print(" Разные типы взвешенности")
            v1, v2 = set(self.graph.get_vertices()), set(other_graph.get_vertices())
            if v1 != v2:
                if v1 - v2: print(f" Во 2-м графе нет вершин: {v1 - v2}")
                if v2 - v1: print(f" Во 2-м графе лишние вершины: {v2 - v1}")
            else:
                if len(self.graph.get_edge_list()) != len(other_graph.get_edge_list()):
                    print(" Разное количество ребер")

        input("\nНажмите Enter для продолжения...")

    def _find_vertices_by_path_length(self):
        if not self.graph: return print("Сначала создайте граф")

        start_vertex = input("Введите начальную вершину: ").strip()
        if not self.graph.has_vertex(start_vertex):
            return print(f"Ошибка: вершина '{start_vertex}' не найдена")

        try:
            max_length = int(input("Введите макс. длину пути (k): ").strip())
            if max_length < 0: raise ValueError
        except ValueError:
            return print("Ошибка: введите целое число >= 0")

        # Теперь вызываем только оптимизированный BFS
        result = self.graph.find_vertices_by_path_length(start_vertex, max_length)

        if not result:
            print("Ничего не найдено")
        else:
            print(f"\n{'Вершина':<15} {'Мин. расстояние':<20}")
            print("-" * 35)
            # Сортируем для красоты: сначала по расстоянию, потом по имени
            for vertex, dist in sorted(result.items(), key=lambda x: (x[1], x[0])):
                print(f"{str(vertex):<15} {dist:<20}")

        input("\nНажмите Enter...")

    def _find_mst(self):
        """Метод UI для вызова алгоритма Краскала с фильтрацией по деревьям"""
        if not self.graph:
            print("\n[!] Ошибка: Граф не инициализирован. Сначала создайте или откройте граф.")
            return

        # ВЫЗОВ АЛГОРИТМА
        result, error = self.graph.find_mst_kruskal()

        if error:
            print(f"\n[ОШИБКА]: {error}")
            input("\nНажмите Enter, чтобы вернуться в меню...")
            return

        mst_edges, total_weight = result
        num_vertices = len(self.graph.get_vertices())

        # ОПРЕДЕЛЕНИЕ ТИПА И СКЛОНЕНИЯ
        if len(mst_edges) == num_vertices - 1 and num_vertices > 0:
            label = "ДЕРЕВО"
            adjective = "МИНИМАЛЬНОЕ ОСТОВНОЕ"
        else:
            label = "ЛЕС"
            adjective = "МИНИМАЛЬНЫЙ ОСТОВНЫЙ"

        print("\n" + "=" * 60)
        print(f"{adjective} {label} (Алгоритм Краскала)")
        print("=" * 60)

        if not mst_edges:
            print(" Список ребер пуст (граф не содержит ребер или изолирован).")
        else:
            # ГРУППИРОВКА РЕБЕР ПО КОМПОНЕНТАМ
            # Используем существующий метод поиска компонент
            components = self._find_components()

            # Словарь, где ключ - индекс компоненты, значение - список ребер этой компоненты
            forest_structure = {i: [] for i in range(len(components))}

            for u, v, weight in mst_edges:
                # Находим, к какой компоненте относится ребро (по вершине u)
                for idx, comp in enumerate(components):
                    if u in comp:
                        forest_structure[idx].append((u, v, weight))
                        break

            # ВЫВОД ПО ДЕРЕВЬЯМ
            for idx, edges in forest_structure.items():
                if not edges: continue  # Пропускаем компоненты-одиночные вершины без ребер

                comp_weight = sum(e[2] for e in edges)
                print(f" Дерево №{idx + 1}:")
                for u, v, weight in sorted(edges):
                    print(f"   {u} -- {v}  (вес: {weight})")
                print(f" Итого по дереву: {comp_weight}")
                print("-" * 40)

        print(f"\nОБЩИЙ ВЕС ВСЕЙ КОНСТРУКЦИИ: {total_weight}")
        print(f"ОБЩЕЕ КОЛИЧЕСТВО РЕБЕР: {len(mst_edges)}")
        print("=" * 60)
        input("\nНажмите Enter для продолжения...")

    def _run_dijkstra_check(self):
        if not self.graph: return

        u_input = input("Введите начальную вершину: ").strip()
        v_input = input("Введите конечную вершину: ").strip()

        try:
            L = float(input("Введите ограничение по длине L: "))
        except ValueError:
            return

        start_node = self._convert_vertex_id(u_input)
        target_node = self._convert_vertex_id(v_input)

        result, error = self.graph.find_shortest_path_dijkstra(start_node, target_node)

        if error:
            print(f"\nРезультат: {error}")
        else:
            dist = result['distance']
            path = result['path']

            # Формируем красивую строку пути: 1 --(2)--> 2 --(3)--> 4
            path_str = ""
            for i in range(len(path) - 1):
                u, v = path[i], path[i + 1]
                w = self.graph.get_edge_weight(u, v)
                path_str += f"{u} --({w})--> "
            path_str += str(path[-1])

            print("\n" + "=" * 40)
            print(f"КРАТЧАЙШИЙ ПУТЬ: {path_str}")
            print(f"ОБЩАЯ ДЛИНА: {dist}")
            print("=" * 40)

            if dist <= L:
                print(f"ВЕРДИКТ: Путь существует и укладывается в лимит {L} (<= {L})")
            else:
                print(f"ВЕРДИКТ: Путь СЛИШКОМ ДЛИННЫЙ для лимита {L}")

    def _convert_vertex_id(self, val: str) -> Any:
        """Вспомогательный метод для приведения типов ввода к типам в графе."""
        if not self.graph: return val
        # Проверяем, есть ли такой ключ как число или как строка
        if val.isdigit() and int(val) in self.graph.adj_list:
            return int(val)
        return val

    def _run_periphery_check(self):
        if not self.graph: return

        u_input = input("Введите целевую вершину: ").strip()
        try:
            N = float(input("Введите пороговое расстояние N: "))
        except ValueError:
            print("Ошибка: N должно быть числом.")
            return

        start_node = self._convert_vertex_id(u_input)
        periphery, error = self.graph.find_n_periphery_bellman_ford(start_node, N)

        if error:
            print(f"Ошибка: {error}")
        else:
            print(f"\nРезультат для N = {N}:")
            if not periphery:
                print("N-периферия пуста (все вершины достижимы за меньшее расстояние).")
            else:
                print(f"Вершины в N-периферии: {', '.join(map(str, periphery))}")
                print(f"Всего: {len(periphery)} вершин.")

    def _run_floyd_all_pairs(self):
        if not self.graph:
            print("Ошибка: Граф не загружен.")
            return

        distances, info_msg = self.graph.find_all_pairs_shortest_paths_floyd()

        if info_msg:
            print(f"\n[ВНИМАНИЕ]: {info_msg}")

        vertices = sorted(list(self.graph.adj_list.keys()), key=str)
        if not vertices:
            print("Граф пуст.")
            return

        print("\nМАТРИЦА КРАТЧАЙШИХ РАССТОЯНИЙ (ФЛОЙД-УОРШЕЛЛ):")

        # Динамически вычисляем ширину колонки на основе имен вершин
        col_width = max(len(str(v)) for v in vertices)
        col_width = max(col_width, 6)  # Минимум 6 символов для красоты

        # Печать заголовка
        header = " " * (col_width + 2) + " ".join(f"{str(v):>{col_width}}" for v in vertices)
        print(header)
        print("-" * len(header))

        # Печать строк
        for u in vertices:
            row = f"{str(u):>{col_width}} |"
            for v in vertices:
                d = distances[u][v]
                if d == float('inf'):
                    val = "  inf"
                elif d == float('-inf'):
                    val = " -inf"
                else:
                    # Выводим целые числа без точки, дробные с одной цифрой
                    val = f"{d:>{col_width}.1f}" if d % 1 != 0 else f"{int(d):>{col_width}}"
                row += " " + val
            print(row)

        print("-" * len(header))
        print("Подсказка: 'inf' - пути нет, '-inf' - путь бесконечно уменьшается (цикл).")

    def _run_max_flow(self):
        if not self.graph:
            print("Ошибка: Граф не загружен.")
            return

        source_input = input("Введите источник: ").strip()
        sink_input = input("Введите сток: ").strip()

        source = self._convert_vertex_id(source_input)
        sink = self._convert_vertex_id(sink_input)

        result, error = self.graph.find_max_flow_edmonds_karp(source, sink)
        if error:
            print(f"\n[ОШИБКА]: {error}")
            input("\nНажмите Enter для продолжения...")
            return

        print("\n" + "=" * 60)
        print("МАКСИМАЛЬНЫЙ ПОТОК (Алгоритм Эдмондса-Карпа)")
        print("=" * 60)
        print(f"Источник: {source}")
        print(f"Сток: {sink}")
        print(f"Максимальный поток: {result['max_flow']}")

        # Пояснение, откуда берется итоговое число потока.
        source_out_capacity = sum(
            edge['capacity'] for edge in result['edge_flows'] if edge['from'] == source
        )
        sink_in_capacity = sum(
            edge['capacity'] for edge in result['edge_flows'] if edge['to'] == sink
        )
        upper_bound = min(source_out_capacity, sink_in_capacity)

        print("\nПочему такое значение:")
        print(f"  - Суммарная пропускная способность из источника {source}: {source_out_capacity}")
        print(f"  - Суммарная пропускная способность в сток {sink}: {sink_in_capacity}")
        print(f"  - Теоретическая верхняя граница потока: min({source_out_capacity}, {sink_in_capacity}) = {upper_bound}")
        if abs(result['max_flow'] - upper_bound) <= 1e-10:
            print("  - Найденный поток достигает верхней границы, значит это максимум.")
        else:
            print("  - Найденный поток меньше верхней границы: ограничение формируется внутренними ребрами сети.")

        print("\nУвеличивающие пути:")
        if not result['augmenting_paths']:
            print("  Путей из источника в сток с положительной пропускной способностью нет.")
        else:
            for i, item in enumerate(result['augmenting_paths'], 1):
                path = " -> ".join(map(str, item['path']))
                print(f"  {i}. {path} | добавленный поток: {item['flow']}")

        print("\nРаспределение потока по ребрам:")
        used_edges = [edge for edge in result['edge_flows'] if edge['capacity'] > 0]
        if not used_edges:
            print("  В графе нет ребер с положительной пропускной способностью.")
        else:
            for edge in used_edges:
                print(f"  {edge['from']} -> {edge['to']}: {edge['flow']} / {edge['capacity']}")

        print("=" * 60)
        input("\nНажмите Enter для продолжения...")