from .base import GraphBase
from .io import GraphIOMixin
from .algorithms import GraphAlgorithmsMixin
from .classification import GraphClassificationMixin


class Graph(GraphIOMixin, GraphAlgorithmsMixin, GraphClassificationMixin, GraphBase):
    """
    Класс для работы с графами.
    Собран из базового класса и примесей (Mixins) для логического разделения кода.
    """

    def info(self) -> str:
        """Переопределение info для добавления данных об изолированных вершинах из примеси."""
        base_info = super().info()
        isolated = self.get_isolated_vertices()

        info_lines = [base_info]
        info_lines.append(f"Изолированных вершин: {len(isolated)}")
        if isolated:
            info_lines.append(f"Изолированные: {isolated}")

        return "\n".join(info_lines)