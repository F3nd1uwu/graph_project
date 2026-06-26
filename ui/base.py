class ConsoleUIBase:
    """Базовый класс интерфейса: цикл, меню и маршрутизация."""

    def __init__(self):
        self.graph = None
        self.running = True
        self.filename = None

    def run(self):
        print("=" * 60)
        print("КОНСОЛЬНОЕ ПРИЛОЖЕНИЕ ДЛЯ РАБОТЫ С ГРАФАМИ")
        print("=" * 60)

        self._start_program()

        while self.running:
            self._show_menu()
            choice = input("\nВыберите действие: ").strip()
            self._handle_choice(choice)

    def _start_program(self):
        print("\nВыберите действие:")
        print("1. Создать новый граф")
        print("2. Загрузить существующий граф из файла")

        choice = input("Выберите ваше действие (1-2) [1]: ").strip() or "1"
        if choice == '1':
            self._create_default_graph()
        elif choice == '2':
            self._load_graph()

    def _show_menu(self):
        print("\n" + "-" * 60)
        print("ТЕКУЩИЙ ГРАФ:")
        if self.graph:
            print(self.graph.info())
            classification = self.graph.classify_graph()
            class_names = {'tree': 'ДЕРЕВО', 'forest': 'ЛЕС', 'other': 'ДРУГОЙ ТИП'}
            print(f"Классификация: {class_names[classification]}")
            self._show_current_graph()
        else:
            print("Граф не создан")

        print("\nМЕНЮ:")
        print(" 1. Добавить вершину\n 2. Удалить вершину\n 3. Добавить ребро\n 4. Удалить ребро")
        print(" 5. Сохранить граф в файл\n 6. Загрузить граф из файла\n 7. Создать новый граф")
        print(" 8. Показать список смежности\n 9. Определить уникального соседа (u -> X, v -/> X)")
        print("10. Вывести вершины с меньшей полустепенью захода\n11. Сравнить с другим графом")
        print("12. Классифицировать граф (дерево/лес/другое)\n13. Найти вершины по длине пути")
        print("14. Найти минимальный остов (Алгоритм Краскала)")
        print("15. Проверить существование пути длиной не более L (Дейкстра)")
        print("16. Найти N-периферию для вершины (Беллман-Форд)")
        print("17. Кратчайшие пути для всех пар вершин (Флойд)")
        print("18. Найти максимальный поток (Эдмондс-Карп)")
        print(" 0. Выход")
        print("-" * 60)

    def _show_current_graph(self):
        if not self.graph: return
        vertices = sorted(self.graph.get_vertices(), key=str)
        if not vertices:
            print("   Граф пуст")
            return

        print("\n   СПИСОК СМЕЖНОСТИ:")
        for v in vertices[:10]:
            neighbors = self.graph.adj_list[v]
            if neighbors:
                neigh_str = ", ".join(f"{n}({w})" if self.graph.weighted else str(n) for n, w in neighbors.items())
                print(f"   {v} -> {neigh_str}")
            else:
                print(f"   {v} -> (нет соседей)")

        if len(vertices) > 10:
            print(f"   ... и еще {len(vertices) - 10} вершин")

    def _handle_choice(self, choice: str):
        actions = {
            '0': lambda: setattr(self, 'running', False),
            '1': self._add_vertex, '2': self._remove_vertex,
            '3': self._add_edge, '4': self._remove_edge,
            '5': self._save_graph, '6': self._load_graph,
            '7': self._create_default_graph, '8': self._show_adjacency_list,
            '9': self._find_unique_neighbor, '10': self._find_less_in_degree,
            '11': self._compare_graphs, '12': self._classify_graph,
            '13': self._find_vertices_by_path_length,
            '14': self._find_mst,
            '15': self._run_dijkstra_check,
            '16': self._run_periphery_check,
            '17': self._run_floyd_all_pairs,
            '18': self._run_max_flow,
        }

        action = actions.get(choice)
        if action:
            action()
        else:
            print("Неверный выбор. Попробуйте снова.")