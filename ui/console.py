from .base import ConsoleUIBase
from .crud import UICrudMixin
from .analysis import UIAnalysisMixin

class ConsoleUI(UICrudMixin, UIAnalysisMixin, ConsoleUIBase):
    """
    Полноценный консольный интерфейс.
    Собран из базового класса (маршрутизация), CRUD-операций и Аналитики.
    """
    pass