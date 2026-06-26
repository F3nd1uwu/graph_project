from graph.graph import Graph


class UICrudMixin:
    """Примесь для создания, редактирования и сохранения графа."""

    def _create_default_graph(self):
        print("\nСоздание нового графа:")
        print("1. Неориентированный невзвешенный\n2. Ориентированный невзвешенный")
        print("3. Неориентированный взвешенный\n4. Ориентированный взвешенный")

        choice = input("Выберите тип (1-4) [1]: ").strip() or "1"
        directed = choice in ['2', '4']
        weighted = choice in ['3', '4']

        self.graph = Graph(directed=directed, weighted=weighted)
        print(f"Создан {'' if directed else 'не'}ориентированный {'' if weighted else 'не'}взвешенный граф")

    def _add_vertex(self):
        if not self.graph: return print("Сначала создайте граф")
        vertex = input("ID вершины: ").strip()
        if not vertex: return print("ID не может быть пустым")

        if self.graph.add_vertex(vertex):
            print(f"Вершина {vertex} добавлена")
        else:
            print(f"Вершина {vertex} уже существует")

    def _remove_vertex(self):
        if not self.graph: return print("Сначала создайте граф")
        vertex = input("ID вершины для удаления: ").strip()
        if self.graph.remove_vertex(vertex):
            print(f"Вершина {vertex} удалена")
        else:
            print(f"Вершина {vertex} не найдена")

    def _add_edge(self):
        if not self.graph: return print("Сначала создайте граф")
        u = input("Первая вершина (откуда): ").strip()
        v = input("Вторая вершина (куда): ").strip()
        if not u or not v: return print("Имена вершин не могут быть пустыми")

        for vertex in [u, v]:
            if not self.graph.has_vertex(vertex):
                if (input(f"Вершина '{vertex}' не существует. Создать? (y/n) [y]: ").lower().strip() or 'y') == 'y':
                    self.graph.add_vertex(vertex)
                    print(f"Вершина '{vertex}' создана")
                else:
                    return print("Операция отменена")

        if self.graph.has_edge(u, v):
            if self.graph.weighted:
                print(f"Ребро {u}-{v} уже существует. Текущий вес: {self.graph.get_edge_weight(u, v)}")
                if (input("Удалить старое ребро и установить новый вес? (y/n) [y]: ").lower().strip() or 'y') == 'y':
                    try:
                        new_weight = float(input(f"Введите новый вес [1.0]: ").strip() or "1.0")
                        self.graph.remove_edge(u, v)
                        self.graph.add_edge(u, v, new_weight)
                        print(f"Вес ребра {u}-{v} обновлен до {new_weight}")
                    except ValueError:
                        print("Ошибка: вес должен быть числом")
            else:
                print(f"Ребро {u}-{v} уже существует")
            return

        weight = 1.0
        if self.graph.weighted:
            try:
                weight = float(input("Введите вес ребра [1.0]: ").strip() or "1.0")
            except ValueError:
                print("Неверный формат веса, использовано 1.0")

        if self.graph.add_edge(u, v, weight):
            edge_type = "дуга" if self.graph.directed else "ребро"
            weight_str = f" с весом {weight}" if self.graph.weighted else ""
            print(f"{edge_type.capitalize()} {u}-{v}{weight_str} добавлена")
        else:
            print("Не удалось добавить ребро")

    def _remove_edge(self):
        if not self.graph: return print("Сначала создайте граф")
        u = input("Первая вершина: ").strip()
        v = input("Вторая вершина: ").strip()
        if self.graph.remove_edge(u, v):
            print(f"{'дуга' if self.graph.directed else 'ребро'} {u}-{v} удалено")
        else:
            print(f"Ребро {u}-{v} не найдено")

    def _save_graph(self):
        if not self.graph: return print("Нет графа для сохранения")
        filename = input("Имя файла для сохранения [graph.json]: ").strip() or "graph.json"

        print("\nФормат сохранения:\n1. JSON\n2. Список ребер (txt)\n3. Список смежности")
        fmt = {'1': 'json', '2': 'edge_list', '3': 'adj_list'}.get(input("Выберите формат (1-3) [1]: ").strip() or "1",
                                                                   'json')

        if self.graph.save_to_file(f'./data/{filename}', fmt):
            print(f"Граф сохранен в ./data/{filename}")
        else:
            print("Ошибка сохранения")

    def _load_graph(self):
        filename = input("Имя файла для загрузки: ").strip()
        try:
            self.graph = Graph.from_file(f'./data/{filename}')
            print(f"Граф загружен из ./data/{filename}\n{self.graph.info()}")
        except Exception as e:
            print(f"Ошибка загрузки: {e}")