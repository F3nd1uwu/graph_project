import sys

from ui.console import ConsoleUI


def main() -> None:
    if "--gui" in sys.argv:
        from ui.gui_app import run_gui

        run_gui()
        return

    if len(sys.argv) == 1:
        print("Режим запуска:")
        print("  1 — консоль (как раньше)")
        print("  2 — графический интерфейс в браузере (NiceGUI)")
        choice = input("Выбор [1]: ").strip() or "1"
        if choice == "2":
            from ui.gui_app import run_gui

            run_gui()
            return

    app = ConsoleUI()
    app.run()


if __name__ == "__main__":
    main()


# Пошаговое отображение заданий, где возможно
# Отображение закрашивания узлов, где ответ требуется в виде списка узлов