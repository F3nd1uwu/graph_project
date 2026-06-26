"""Графический интерфейс (NiceGUI): те же операции, что в консоли + визуализация."""
from __future__ import annotations

import glob
import os
import shutil
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple

from nicegui import ui, app

from graph.graph import Graph
from ui import viz_helpers

# Абсолютный путь к logo.gif (копия GIF из корня в ui/_brand_cache/) — для favicon и add_static_file
BRAND_LOGO_FILE: Optional[Path] = None
# URL вида /_nicegui/auto/static/.../logo.gif — для ui.image (надёжнее, чем только Path + QImg по умолчанию)
BRAND_LOGO_SRC: Optional[str] = None
_BRAND_MOUNT_DONE = False


def _root_dir() -> str:
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _list_data_files() -> List[str]:
    d = os.path.join(_root_dir(), "data")
    if not os.path.isdir(d):
        return []
    return sorted(
        f for f in os.listdir(d) if f.lower().endswith((".json", ".txt"))
    )


@dataclass
class GuiState:
    graph: Optional[Graph] = None
    filename: Optional[str] = None
    highlights: List[Tuple[Any, ...]] = field(default_factory=list)
    highlight_nodes: List[Any] = field(default_factory=list)
    log_text: str = ""
    floyd_data: Optional[Tuple[Any, Any]] = None  # (dist_matrix, vertices)
    bfs_data: Optional[Tuple[Any, Any]] = None  # (distances dict, start_vertex)
    playback_steps: List[dict] = field(default_factory=list)
    playback_index: int = -1
    playback_active: bool = False


state = GuiState()


def _graph_file_heading() -> str:
    if state.filename:
        return f"Загружен файл **{state.filename}**:"
    return "**Текущий граф** (не из файла — создан в сессии):"


def _adjacency_table_columns() -> List[dict]:
    return [
        {"name": "vertex", "label": "Вершина", "field": "vertex", "align": "left"},
        {"name": "neighbors", "label": "Соседи", "field": "neighbors", "align": "left"},
    ]


def _adjacency_table_rows(graph: Graph) -> List[dict]:
    rows: List[dict] = []
    for i, v in enumerate(sorted(graph.get_vertices(), key=str)):
        nbr = graph.adj_list[v]
        if nbr:
            parts = []
            for n, w in nbr.items():
                if graph.weighted:
                    ws = str(int(w)) if isinstance(w, float) and w == int(w) else str(w)
                    parts.append(f"{n}({ws})")
                else:
                    parts.append(str(n))
            cell = ", ".join(parts)
        else:
            cell = "— (изолирована)"
        rows.append({"id": f"{i}_{repr(v)}", "vertex": str(v), "neighbors": cell})
    return rows


def _append_log(text: str) -> None:
    state.log_text = (state.log_text + "\n\n" + text).strip()[-12000:]


def _clear_derived_plots() -> None:
    state.floyd_data = None
    state.bfs_data = None


def _reset_algorithm_visuals() -> None:
    state.highlights = []
    state.highlight_nodes = []
    state.playback_steps = []
    state.playback_index = -1
    state.playback_active = False


def _refresh_ui() -> None:
    _clear_derived_plots()
    right_panel.refresh()
    log_panel.refresh()
    header_card.refresh()


def _refresh_keep_plots() -> None:
    right_panel.refresh()
    log_panel.refresh()
    header_card.refresh()


def _set_playback_steps(steps: List[dict]) -> None:
    state.playback_steps = steps
    state.playback_index = 0 if steps else -1
    state.playback_active = False
    _apply_playback_step()


def _apply_playback_step() -> None:
    if not state.playback_steps or state.playback_index < 0:
        state.highlights = []
        state.highlight_nodes = []
        _refresh_keep_plots()
        return
    step = state.playback_steps[state.playback_index]
    state.highlights = list(step.get("edges", []))
    state.highlight_nodes = list(step.get("nodes", []))
    message = (step.get("message") or "").strip()
    if message:
        _append_log(f"[Шаг {state.playback_index + 1}/{len(state.playback_steps)}] {message}")
    _refresh_keep_plots()


def _playback_prev() -> None:
    if not state.playback_steps:
        ui.notify("Нет шагов для отображения", type="warning")
        return
    state.playback_active = False
    state.playback_index = max(0, state.playback_index - 1)
    _apply_playback_step()


def _playback_next() -> None:
    if not state.playback_steps:
        ui.notify("Нет шагов для отображения", type="warning")
        return
    state.playback_active = False
    if state.playback_index < len(state.playback_steps) - 1:
        state.playback_index += 1
    _apply_playback_step()


def _toggle_playback() -> None:
    if not state.playback_steps:
        ui.notify("Нет шагов для воспроизведения", type="warning")
        return
    if state.playback_index >= len(state.playback_steps) - 1:
        state.playback_index = 0
    state.playback_active = not state.playback_active
    _refresh_keep_plots()


def _playback_tick() -> None:
    if not state.playback_active or not state.playback_steps:
        return
    if state.playback_index >= len(state.playback_steps) - 1:
        state.playback_active = False
        _refresh_keep_plots()
        return
    state.playback_index += 1
    _apply_playback_step()


@ui.refreshable
def header_card() -> None:
    with ui.card().classes("w-full"):
        ui.label("КОНСОЛЬНОЕ ПРИЛОЖЕНИЕ ДЛЯ РАБОТЫ С ГРАФАМИ — графический режим").classes(
            "text-h6"
        )
        if state.graph:
            ui.label("Сводка, классификация и список смежности — в карточке под схемой справа.").classes(
                "text-caption opacity-80"
            )
        else:
            ui.label("Граф не создан — создайте новый или загрузите из data/.")


@ui.refreshable
def log_panel() -> None:
    with ui.card().classes("w-full"):
        ui.label("Журнал").classes("text-subtitle1")
        ui.markdown(state.log_text or "_Пока нет сообщений_")


@ui.refreshable
def right_panel() -> None:
    with ui.column().classes("w-full gap-2"):
        if not state.graph:
            ui.label("Схема графа появится после создания или загрузки.")
            return

        ui.label("Схема графа").classes("text-subtitle1")
        ui.html(
            viz_helpers.graph_iframe_markup(
                state.graph,
                highlight_edges=state.highlights or None,
                highlight_nodes=state.highlight_nodes or None,
            ),
            sanitize=False,
        ).classes("w-full")
        with ui.row().classes("w-full items-center gap-2"):
            ui.button("⏮ Предыдущий", on_click=_playback_prev).props("outline color=primary")
            ui.button("▶ Воспроизвести" if not state.playback_active else "⏸ Пауза", on_click=_toggle_playback).props("color=primary")
            ui.button("Следующий ⏭", on_click=_playback_next).props("outline color=primary")
            if state.playback_steps:
                ui.label(f"Шаг {state.playback_index + 1} из {len(state.playback_steps)}").classes("text-caption")
            else:
                ui.label("Шаги пока не подготовлены").classes("text-caption opacity-70")

        with ui.card().classes("w-full"):
            ui.markdown(_graph_file_heading())
            ui.markdown(f"```\n{state.graph.info()}\n```")
            ui.markdown(viz_helpers.graph_classification_markdown(state.graph))
            ui.separator()
            ui.label("Список смежности").classes("text-subtitle2 q-mt-sm")
            with ui.scroll_area().classes("w-full").style("max-height: 320px"):
                ui.table(
                    columns=_adjacency_table_columns(),
                    rows=_adjacency_table_rows(state.graph),
                    row_key="id",
                    pagination=20,
                ).classes("w-full")

        if state.bfs_data is not None:
            dist_map, start_v = state.bfs_data
            ui.label("Результат поиска по длине пути (BFS)").classes("text-subtitle1 mt-4")
            bfig = viz_helpers.bar_path_lengths(dist_map, start_v)
            ui.image(viz_helpers.figure_to_data_url(bfig)).props("fit=contain").classes(
                "w-full"
            ).style("max-height: 560px; min-height: 200px")

        if state.floyd_data is not None:
            dist_m, verts_f = state.floyd_data
            ui.label("Флойд — Уоршелл").classes("text-subtitle1 mt-4")
            ffig = viz_helpers.floyd_heatmap(dist_m, verts_f)
            ui.image(viz_helpers.figure_to_data_url(ffig)).props("fit=contain").classes(
                "w-full"
            ).style("max-height: 600px; min-height: 200px")


def _find_components() -> List[set]:
    if not state.graph or state.graph.directed:
        return []
    visited, components = set(), []
    for vertex in state.graph.adj_list:
        if vertex not in visited:
            comp = set()

            def dfs_collect(v: Any, c: set) -> None:
                visited.add(v)
                c.add(v)
                for n in state.graph.adj_list[v]:
                    if n not in visited:
                        dfs_collect(n, c)

            dfs_collect(vertex, comp)
            components.append(comp)
    return components


def _analysis_soft_separator() -> None:
    """Тонкая полупрозрачная линия не на всю ширину — между заданиями в «Анализ»."""
    with ui.row().classes("w-full justify-start py-2"):
        ui.element("div").style(
            "width: 78%; max-width: 380px; height: 1px; "
            "background: rgba(214, 51, 132, 0.35); border-radius: 1px;"
        )


def _register_brand_logo() -> Optional[Path]:
    """
    GIF из корня → ui/_brand_cache/logo.gif.
    Приоритет: de5c9bbc320f1d3d711a17d5c87d5d31.gif, иначе первый *.gif по имени.
    Путь — favicon; URL (BRAND_LOGO_SRC) — шапка: нативный <img> + заранее add_static_file.
    """
    global BRAND_LOGO_FILE, BRAND_LOGO_SRC, _BRAND_MOUNT_DONE
    if _BRAND_MOUNT_DONE:
        return BRAND_LOGO_FILE
    _BRAND_MOUNT_DONE = True
    BRAND_LOGO_SRC = None
    root = Path(_root_dir())
    preferred = root / "de5c9bbc320f1d3d711a17d5c87d5d31.gif"
    if preferred.is_file():
        src_gif = str(preferred)
    else:
        gifs = sorted(glob.glob(str(root / "*.gif")))
        if not gifs:
            BRAND_LOGO_FILE = None
            return None
        src_gif = gifs[0]
    brand_dir = Path(__file__).resolve().parent / "_brand_cache"
    brand_dir.mkdir(exist_ok=True)
    dst = brand_dir / "logo.gif"
    try:
        shutil.copy2(src_gif, dst)
    except OSError:
        BRAND_LOGO_FILE = None
        return None
    BRAND_LOGO_FILE = dst.resolve()
    try:
        BRAND_LOGO_SRC = app.add_static_file(local_file=BRAND_LOGO_FILE)
    except Exception:
        BRAND_LOGO_SRC = None
    return BRAND_LOGO_FILE


def _pink_white_theme_head() -> None:
    ui.add_head_html(
        """
<style>
  :root {
    --q-primary: #e91e8c;
    --q-secondary: #fce4ec;
    --q-accent: #ad1457;
    --q-dark: #4a1942;
  }
  body.body--light, .nicegui-content {
    background: linear-gradient(180deg, #fff8fc 0%, #ffffff 45%, #fff5f9 100%) !important;
    color: #4a1942 !important;
  }
  .q-header {
    background: linear-gradient(90deg, #ffb7d5 0%, #fff0f6 55%, #ffffff 100%) !important;
    color: #4a1942 !important;
    border-bottom: 1px solid rgba(233, 30, 140, 0.18) !important;
    box-shadow: 0 2px 14px rgba(233, 30, 140, 0.08);
  }
  .q-card {
    background: #ffffff !important;
    color: #4a1942 !important;
    border: 1px solid rgba(233, 30, 140, 0.12) !important;
    box-shadow: 0 2px 12px rgba(233, 30, 140, 0.08) !important;
  }
  .q-expansion-item__container {
    border-radius: 10px;
  }
  .q-field__control {
    background: rgba(255, 255, 255, 0.95) !important;
  }
  .q-table thead tr, .q-table tbody td {
    color: #4a1942 !important;
  }
  .q-table thead th {
    background: #fff0f6 !important;
  }
  .q-scrollarea__content {
    color: #4a1942;
  }
</style>
"""
    )


def _build_left_controls() -> None:
    with ui.column().classes("gap-3 w-full max-w-md min-h-full"):
        header_card()

        with ui.expansion(
            "Создать / загрузить граф",
            icon="add_circle",
            value=True,
            caption="Открыто по умолчанию — выберите тип и нажмите кнопку; результат справа и в журнале",
        ).classes("w-full"):
            with ui.column().classes(
                "w-full gap-4 py-2 min-h-[calc(100vh-11rem)] justify-start"
            ):
                ui.markdown(
                    "**Новый граф:** в списке ниже выберите тип (1–4, как в консоли), "
                    "затем нажмите **«Создать новый граф»**. "
                    "Если всё в порядке, справа появится схема, а внизу — запись в журнале."
                ).classes("text-body2 opacity-90")
                ui.label("Тип нового графа").classes("text-subtitle2")
                gtype = ui.select(
                    {
                        "1": "Неориентированный невзвешенный",
                        "2": "Ориентированный невзвешенный",
                        "3": "Неориентированный взвешенный",
                        "4": "Ориентированный взвешенный",
                    },
                    value="1",
                    label="Тип",
                ).classes("w-full")

                def create_new() -> None:
                    c = gtype.value or "1"
                    directed = c in ("2", "4")
                    weighted = c in ("3", "4")
                    state.graph = Graph(directed=directed, weighted=weighted)
                    state.filename = None
                    _reset_algorithm_visuals()
                    _append_log("Создан новый граф.")
                    _refresh_ui()
                    ui.notify(
                        "Граф создан — смотрите схему справа и журнал ниже.",
                        type="positive",
                        position="top",
                        timeout=4000,
                    )

                ui.button("Создать новый граф", on_click=create_new).classes("w-full")

                ui.separator()
                ui.markdown(
                    "**Загрузка:** выберите файл из `data/` и нажмите **«Загрузить выбранный файл»**."
                ).classes("text-body2 opacity-90")
                files = _list_data_files()
                load_sel = ui.select(
                    {f: f for f in files} if files else {"": "(нет файлов в data/)"},
                    label="Файл в каталоге data/",
                    value=files[0] if files else "",
                ).classes("w-full")

                def do_load() -> None:
                    fn = load_sel.value
                    if not fn or not files:
                        ui.notify("Нет файлов в data/", type="warning")
                        return
                    path = viz_helpers.data_path(fn)
                    try:
                        state.graph = Graph.from_file(path)
                        state.filename = fn
                        _reset_algorithm_visuals()
                        _append_log(f"Загружен файл `{fn}`.")
                        _refresh_ui()
                        ui.notify(
                            f"Файл «{fn}» загружен — схема справа обновлена.",
                            type="positive",
                            position="top",
                            timeout=4000,
                        )
                    except Exception as e:
                        ui.notify(str(e), type="negative")
                        _append_log(f"Ошибка загрузки `{fn}`: {e}")

                ui.button("Загрузить выбранный файл", on_click=do_load).classes("w-full")

        with ui.expansion("Вершины и рёбра", icon="hub").classes("w-full"):
            v_add = ui.input("ID новой вершины")

            def add_v() -> None:
                if not state.graph:
                    ui.notify("Сначала создайте граф", type="warning")
                    return
                vid = (v_add.value or "").strip()
                if not vid:
                    ui.notify("Пустой ID", type="warning")
                    return
                if state.graph.add_vertex(vid):
                    _append_log(f"Вершина {vid} добавлена.")
                    _clear_derived_plots()
                    _reset_algorithm_visuals()
                    _refresh_keep_plots()
                else:
                    ui.notify(f"Вершина {vid} уже есть", type="warning")

            ui.button("Добавить вершину", on_click=add_v).classes("w-full")

            v_rm = ui.input("ID вершины для удаления")

            def rm_v() -> None:
                if not state.graph:
                    return
                vid = (v_rm.value or "").strip()
                if state.graph.remove_vertex(vid):
                    _append_log(f"Вершина {vid} удалена.")
                    _refresh_ui()
                else:
                    ui.notify("Вершина не найдена", type="warning")

            ui.button("Удалить вершину", on_click=rm_v).classes("w-full")

            ui.separator()
            e_u = ui.input("Ребро: от (u)")
            e_v = ui.input("Ребро: к (v)")
            e_w = ui.input("Вес (для взвешенного)", value="1.0")
            auto_v = ui.checkbox("Создавать отсутствующие вершины", value=True)
            replace_w = ui.checkbox("Заменить вес, если ребро уже есть", value=True)

            def add_e() -> None:
                if not state.graph:
                    ui.notify("Сначала создайте граф", type="warning")
                    return
                u = (e_u.value or "").strip()
                v = (e_v.value or "").strip()
                if not u or not v:
                    ui.notify("Укажите u и v", type="warning")
                    return
                g = state.graph
                for vertex in (u, v):
                    if not g.has_vertex(vertex):
                        if auto_v.value:
                            g.add_vertex(vertex)
                            _append_log(f"Вершина '{vertex}' создана.")
                        else:
                            ui.notify(f"Вершина '{vertex}' не существует", type="warning")
                            return
                if g.has_edge(u, v):
                    if g.weighted and replace_w.value:
                        try:
                            nw = float((e_w.value or "1.0").strip() or "1.0")
                        except ValueError:
                            ui.notify("Неверный вес", type="negative")
                            return
                        g.remove_edge(u, v)
                        g.add_edge(u, v, nw)
                        _append_log(f"Вес ребра {u}-{v} обновлён до {nw}.")
                        _refresh_ui()
                        return
                    ui.notify("Ребро уже существует", type="warning")
                    return
                weight = 1.0
                if g.weighted:
                    try:
                        weight = float((e_w.value or "1.0").strip() or "1.0")
                    except ValueError:
                        weight = 1.0
                if g.add_edge(u, v, weight):
                    t = "дуга" if g.directed else "ребро"
                    ws = f" с весом {weight}" if g.weighted else ""
                    _append_log(f"{t.capitalize()} {u}-{v}{ws} добавлена.")
                    _refresh_ui()
                else:
                    ui.notify("Не удалось добавить ребро", type="negative")

            ui.button("Добавить ребро", on_click=add_e).classes("w-full")

            r_u = ui.input("Удалить ребро: u")
            r_v = ui.input("Удалить ребро: v")

            def rm_e() -> None:
                if not state.graph:
                    return
                u = (r_u.value or "").strip()
                v = (r_v.value or "").strip()
                if state.graph.remove_edge(u, v):
                    _append_log(f"Ребро {u}-{v} удалено.")
                    _refresh_ui()
                else:
                    ui.notify("Ребро не найдено", type="warning")

            ui.button("Удалить ребро", on_click=rm_e).classes("w-full")

        with ui.expansion("Файл", icon="save").classes("w-full"):
            sv_name = ui.input("Имя файла", value="graph.json")
            sv_fmt = ui.select(
                {"json": "JSON", "edge_list": "Список рёбер (txt)", "adj_list": "Список смежности"},
                value="json",
                label="Формат",
            ).classes("w-full")

            def save_g() -> None:
                if not state.graph:
                    ui.notify("Нет графа", type="warning")
                    return
                fn = (sv_name.value or "graph.json").strip()
                path = viz_helpers.data_path(fn)
                if state.graph.save_to_file(path, sv_fmt.value or "json"):
                    state.filename = fn
                    _append_log(f"Сохранено: data/{fn}")
                    ui.notify("Сохранено", type="positive")
                    right_panel.refresh()
                    header_card.refresh()
                else:
                    ui.notify("Ошибка сохранения", type="negative")

            ui.button("Сохранить в data/", on_click=save_g).classes("w-full")

        with ui.expansion("Анализ", icon="analytics").classes("w-full"):

            def show_adj() -> None:
                if not state.graph:
                    return
                _append_log(
                    "Список смежности отображается в **таблице под схемой графа** (обновляется при изменении графа)."
                )
                log_panel.refresh()

            ui.button("8. Список смежности", on_click=show_adj).classes("w-full")

            _analysis_soft_separator()
            u9 = ui.input("9. u v (через пробел в одном поле или два поля)")
            v9 = ui.input("v (если пусто — второе слово из первого поля)")

            def unique_n() -> None:
                if not state.graph:
                    return
                parts = (u9.value or "").split()
                if len(parts) >= 2:
                    u, v = parts[0], parts[1]
                else:
                    u = (u9.value or "").strip()
                    v = (v9.value or "").strip()
                if not u or not v:
                    ui.notify("Нужны две вершины", type="warning")
                    return
                if not state.graph.has_vertex(u):
                    ui.notify(f"Вершина {u} не найдена", type="negative")
                    return
                r = state.graph.find_unique_neighbor(u, v)
                u_out = [(u, to) for to in state.graph.adj_list.get(u, {}).keys()]
                steps = [
                    {"message": f"Проверяем вершины u={u}, v={v}.", "nodes": [u, v], "edges": []},
                    {"message": f"Смотрим исходящие из {u}.", "nodes": [u], "edges": u_out},
                ]
                if r is not None:
                    steps.append(
                        {
                            "message": f"Найдена вершина {r}: есть ребро {u}->{r}, но нет {v}->{r}.",
                            "nodes": [u, v, r],
                            "edges": [(u, r)],
                        }
                    )
                _set_playback_steps(steps)
                _append_log(
                    f"Уникальный сосед u→X, v↛X: **{r}**" if r is not None else "Такая вершина не найдена."
                )
                _refresh_keep_plots()

            ui.button("9. Уникальный сосед", on_click=unique_n).classes("w-full")

            _analysis_soft_separator()
            t10 = ui.input("10. Эталонная вершина (ID)")

            def less_in() -> None:
                if not state.graph:
                    return
                t = (t10.value or "").strip()
                if not state.graph.has_vertex(t):
                    ui.notify("Вершина не найдена", type="negative")
                    return
                td = state.graph.get_in_degree(t)
                res = state.graph.find_vertices_with_less_in_degree(t)
                sorted_res = sorted(res, key=lambda x: x[1])
                steps = [
                    {"message": f"Эталонная вершина {t}, полустепень захода {td}.", "nodes": [t], "edges": []}
                ]
                cumulative_nodes: List[Any] = [t]
                for vx, deg in sorted_res:
                    cumulative_nodes.append(vx)
                    steps.append(
                        {
                            "message": f"Вершина {vx} подходит: полустепень захода {deg} < {td}.",
                            "nodes": list(cumulative_nodes),
                            "edges": [],
                        }
                    )
                _set_playback_steps(steps)
                if not res:
                    msg = "Вершин с меньшей полустепенью захода нет."
                else:
                    msg = "\n".join(f"- {v} (заход: {d})" for v, d in sorted_res)
                    msg = f"Эталон `{t}`, полустепень захода: {td}\n\n{msg}"
                _append_log(msg)
                _refresh_keep_plots()

            ui.button("10. Меньшая полустепень захода", on_click=less_in).classes("w-full")

            _analysis_soft_separator()
            cmp_files = _list_data_files()
            cmp_sel = ui.select(
                {f: f for f in cmp_files} if cmp_files else {"": "(нет файлов)"},
                label="11. Второй граф (файл из data/)",
                value=cmp_files[0] if cmp_files else "",
            ).classes("w-full")

            def cmp_g() -> None:
                if not state.graph:
                    return
                fn = cmp_sel.value
                if not fn or not cmp_files:
                    ui.notify("Нет файла", type="warning")
                    return
                try:
                    other = Graph.from_file(viz_helpers.data_path(fn))
                except Exception as e:
                    ui.notify(str(e), type="negative")
                    return
                if state.graph.equals(other):
                    _append_log("Графы **совпадают**.")
                else:
                    lines = ["Графы **различаются**."]
                    if state.graph.directed != other.directed:
                        lines.append("- Разная ориентированность")
                    if state.graph.weighted != other.weighted:
                        lines.append("- Разная взвешенность")
                    v1, v2 = set(state.graph.get_vertices()), set(other.get_vertices())
                    if v1 != v2:
                        if v1 - v2:
                            lines.append(f"- Во 2-м нет вершин: {v1 - v2}")
                        if v2 - v1:
                            lines.append(f"- Во 2-м лишние вершины: {v2 - v1}")
                    elif len(state.graph.get_edge_list()) != len(other.get_edge_list()):
                        lines.append("- Разное число рёбер")
                    _append_log("\n".join(lines))
                log_panel.refresh()

            ui.button("11. Сравнить с файлом", on_click=cmp_g).classes("w-full")

            _analysis_soft_separator()
            def classify() -> None:
                if not state.graph:
                    return
                c = state.graph.classify_graph()
                lines = [f"Тип по классификации: **{c}**"]
                if c == "forest":
                    comps = _find_components()
                    lines.append(f"\nКомпонент связности: {len(comps)}")
                    for i, comp in enumerate(comps[:10], 1):
                        lines.append(f"- {i}: {sorted(comp, key=str)}")
                    if len(comps) > 10:
                        lines.append("…")
                _append_log("\n".join(lines))
                log_panel.refresh()

            ui.button("12. Классифицировать", on_click=classify).classes("w-full")

            _analysis_soft_separator()
            p13s = ui.input("13. Начальная вершина")
            p13k = ui.input("13. Макс. длина пути k", value="2")

            def path_len() -> None:
                if not state.graph:
                    return
                s = (p13s.value or "").strip()
                if not state.graph.has_vertex(s):
                    ui.notify("Вершина не найдена", type="negative")
                    return
                try:
                    k = int((p13k.value or "0").strip())
                    if k < 0:
                        raise ValueError
                except ValueError:
                    ui.notify("k должно быть целым >= 0", type="negative")
                    return
                res = state.graph.find_vertices_by_path_length(s, k)
                steps = [{"message": f"Старт BFS из вершины {s}.", "nodes": [s], "edges": []}]
                by_level: dict[int, List[Any]] = {}
                for vx, dist in res.items():
                    by_level.setdefault(dist, []).append(vx)
                cumulative: List[Any] = []
                for dist in sorted(by_level):
                    level_nodes = sorted(by_level[dist], key=str)
                    cumulative.extend(level_nodes)
                    steps.append(
                        {
                            "message": f"Дистанция {dist}: {', '.join(map(str, level_nodes))}.",
                            "nodes": list(cumulative),
                            "edges": [],
                        }
                    )
                _set_playback_steps(steps)
                if not res:
                    _append_log("Ничего не найдено.")
                    state.bfs_data = None
                else:
                    rows = "\n".join(
                        f"| {vx} | {d} |"
                        for vx, d in sorted(res.items(), key=lambda x: (x[1], str(x[0])))
                    )
                    _append_log("Вершина | расстояние\n" + rows)
                    state.bfs_data = (res, s)
                _refresh_keep_plots()

            ui.button("13. Вершины по длине пути (BFS)", on_click=path_len).classes("w-full")

            _analysis_soft_separator()
            def mst() -> None:
                if not state.graph:
                    return
                result, err = state.graph.find_mst_kruskal()
                if err:
                    state.highlights = []
                    state.highlight_nodes = []
                    _set_playback_steps([])
                    _append_log(f"МОД: {err}")
                else:
                    mst_edges, total = result
                    state.highlights = list(mst_edges)
                    step_edges: List[Tuple[Any, Any, Any]] = []
                    steps = [{"message": "Начинаем построение минимального остова.", "nodes": [], "edges": []}]
                    for u, v, w in mst_edges:
                        step_edges.append((u, v, w))
                        steps.append(
                            {
                                "message": f"Добавляем ребро {u}-{v} с весом {w}.",
                                "nodes": [u, v],
                                "edges": list(step_edges),
                            }
                        )
                    _set_playback_steps(steps)
                    lines = [f"**МОД Краскала**, суммарный вес: {total}", ""]
                    for u, v, w in mst_edges:
                        lines.append(f"- {u} — {v} ({w})")
                    _append_log("\n".join(lines))
                _refresh_keep_plots()

            ui.button("14. МОД (Краскал)", on_click=mst).classes("w-full")

            _analysis_soft_separator()
            d_u = ui.input("15. Дейкстра: начало")
            d_v = ui.input("15. Дейкстра: конец")
            d_L = ui.input("15. Лимит L", value="100")

            def dijk() -> None:
                if not state.graph:
                    return
                u = viz_helpers.convert_vertex_id(state.graph, (d_u.value or "").strip())
                v = viz_helpers.convert_vertex_id(state.graph, (d_v.value or "").strip())
                try:
                    L = float((d_L.value or "0").strip())
                except ValueError:
                    ui.notify("L должно быть числом", type="negative")
                    return
                res, err = state.graph.find_shortest_path_dijkstra(u, v)
                if err:
                    state.highlights = []
                    state.highlight_nodes = []
                    _set_playback_steps([])
                    _append_log(f"Дейкстра: {err}")
                else:
                    dist = res["distance"]
                    path = res["path"]
                    parts = []
                    for i in range(len(path) - 1):
                        a, b = path[i], path[i + 1]
                        w = state.graph.get_edge_weight(a, b)
                        parts.append(f"{a} --({w})--> ")
                    parts.append(str(path[-1]))
                    verdict = (
                        f"Путь укладывается в лимит {L}"
                        if dist <= L
                        else f"Путь длиннее лимита {L}"
                    )
                    _append_log(
                        f"**Кратчайший путь**\n\n{''.join(parts)}\n\nДлина: **{dist}**\n\n{verdict}"
                    )
                    state.highlights = viz_helpers.path_to_edge_pairs(path)
                    steps = [{"message": f"Старт из вершины {path[0]}.", "nodes": [path[0]], "edges": []}]
                    cumulative_edges: List[Tuple[Any, Any]] = []
                    for i in range(len(path) - 1):
                        a, b = path[i], path[i + 1]
                        cumulative_edges.append((a, b))
                        steps.append(
                            {
                                "message": f"Переход {a} -> {b}.",
                                "nodes": [path[0], b],
                                "edges": list(cumulative_edges),
                            }
                        )
                    _set_playback_steps(steps)
                _refresh_keep_plots()

            ui.button("15. Дейкстра + лимит L", on_click=dijk).classes("w-full")

            _analysis_soft_separator()
            bf_u = ui.input("16. Беллман–Форд: вершина")
            bf_n = ui.input("16. Порог N", value="5")

            def bellman() -> None:
                if not state.graph:
                    return
                u = viz_helpers.convert_vertex_id(state.graph, (bf_u.value or "").strip())
                try:
                    N = float((bf_n.value or "0").strip())
                except ValueError:
                    ui.notify("N должно быть числом", type="negative")
                    return
                per, err = state.graph.find_n_periphery_bellman_ford(u, N)
                if err:
                    _set_playback_steps([])
                    _append_log(f"N-периферия: {err}")
                elif not per:
                    _set_playback_steps([{"message": f"Стартовая вершина: {u}. Подходящих вершин нет.", "nodes": [u], "edges": []}])
                    _append_log("N-периферия пуста.")
                else:
                    steps = [{"message": f"Стартовая вершина: {u}, порог N={N}.", "nodes": [u], "edges": []}]
                    marked = [u]
                    for vx in per:
                        marked.append(vx)
                        steps.append(
                            {
                                "message": f"Вершина {vx} входит в N-периферию (расстояние > {N}).",
                                "nodes": list(marked),
                                "edges": [],
                            }
                        )
                    _set_playback_steps(steps)
                    _append_log(
                        f"Вершины в N-периферии (>{N}): " + ", ".join(map(str, per)) + f"\n\nВсего: {len(per)}"
                    )
                _refresh_keep_plots()

            ui.button("16. N-периферия (Беллман–Форд)", on_click=bellman).classes("w-full")

            _analysis_soft_separator()
            def floyd() -> None:
                if not state.graph:
                    return
                dist, msg = state.graph.find_all_pairs_shortest_paths_floyd()
                verts = sorted(state.graph.adj_list.keys(), key=str)
                if msg:
                    _append_log(f"Флойд: {msg}")
                if not verts:
                    _append_log("Граф пуст.")
                    state.floyd_data = None
                    _set_playback_steps([])
                else:
                    state.floyd_data = (dist, verts)
                    _set_playback_steps(
                        [
                            {"message": "Инициализация матрицы расстояний.", "nodes": [], "edges": []},
                            {"message": "Выполнены итерации динамического программирования.", "nodes": [], "edges": []},
                            {"message": "Результат готов (см. теплокарту справа).", "nodes": [], "edges": []},
                        ]
                    )
                    _append_log("Построена матрица Флойда (см. теплокарту справа).")
                _refresh_keep_plots()

            ui.button("17. Флойд — Уоршелл", on_click=floyd).classes("w-full")

            _analysis_soft_separator()
            mf_s = ui.input("18. Источник")
            mf_t = ui.input("18. Сток")

            def maxflow() -> None:
                if not state.graph:
                    return
                s = viz_helpers.convert_vertex_id(state.graph, (mf_s.value or "").strip())
                t = viz_helpers.convert_vertex_id(state.graph, (mf_t.value or "").strip())
                result, err = state.graph.find_max_flow_edmonds_karp(s, t)
                if err:
                    state.highlights = []
                    state.highlight_nodes = []
                    _set_playback_steps([])
                    _append_log(f"Поток: {err}")
                else:
                    lines = [
                        f"**Макс. поток**: {result['max_flow']}",
                        f"Источник `{s}`, сток `{t}`",
                        "",
                        "Увеличивающие пути:",
                    ]
                    for i, it in enumerate(result["augmenting_paths"], 1):
                        p = " -> ".join(map(str, it["path"]))
                        lines.append(f"{i}. {p} | +{it['flow']}")
                    lines.append("\nРёбра с потоком:")
                    for e in result["edge_flows"]:
                        if e["capacity"] > 0 and e["flow"] > 1e-9:
                            lines.append(f"- {e['from']} → {e['to']}: {e['flow']} / {e['capacity']}")
                    _append_log("\n".join(lines))
                    state.highlights = [
                        (e["from"], e["to"], e["flow"])
                        for e in result["edge_flows"]
                        if e["capacity"] > 0 and e["flow"] > 1e-9
                    ]
                    steps = [{"message": f"Источник {s}, сток {t}.", "nodes": [s, t], "edges": []}]
                    cumulative_flow_edges: List[Tuple[Any, Any]] = []
                    for item in result["augmenting_paths"]:
                        p = item["path"]
                        path_edges = [(p[i], p[i + 1]) for i in range(len(p) - 1)]
                        cumulative_flow_edges.extend(path_edges)
                        steps.append(
                            {
                                "message": f"Увеличивающий путь {' -> '.join(map(str, p))}, добавлен поток {item['flow']}.",
                                "nodes": [s, t],
                                "edges": list(cumulative_flow_edges),
                            }
                        )
                    _set_playback_steps(steps)
                _refresh_keep_plots()

            ui.button("18. Макс. поток (Эдмондс–Карп)", on_click=maxflow).classes("w-full")

        ui.button("Сбросить подсветку узлов/рёбер", on_click=lambda: _clear_highlights()).classes(
            "w-full mt-4"
        )


def _clear_highlights() -> None:
    _reset_algorithm_visuals()
    _refresh_keep_plots()


@ui.page("/")
def main_page() -> None:
    _pink_white_theme_head()
    _register_brand_logo()
    with ui.header().classes("items-center justify-between q-px-md"):
        with ui.row().classes("items-center no-wrap gap-3").style(
            "flex: 1 1 auto; min-width: 0; align-items: center;"
        ):
            _logo: str | Path | None = BRAND_LOGO_SRC
            if _logo is None and BRAND_LOGO_FILE is not None and BRAND_LOGO_FILE.is_file():
                _logo = BRAND_LOGO_FILE
            if _logo:
                # QImg по умолчанию плохо дружит с GIF + flex (часто 0×0); нативный img стабильнее.
                ui.image(_logo).props("tag=img").classes("shrink-0 rounded-borders").style(
                    "height: 48px; width: auto; min-width: 32px; max-width: 160px; "
                    "max-height: 48px; object-fit: contain; display: block;"
                )
            ui.label("Графы — GUI").classes("text-h5 text-weight-medium").style(
                "color: #4a1942; line-height: 1.2;"
            )
        ui.button("Выход", on_click=lambda: app.shutdown()).props("flat color=primary")

    with ui.row().classes("w-full no-wrap items-stretch gap-4 p-4 flex-grow").style(
        "min-height: calc(100vh - 64px);"
    ):
        with ui.scroll_area().classes("w-1/3 min-w-80").style("height: calc(100vh - 72px);"):
            _build_left_controls()
        with ui.column().classes("flex-grow gap-2 min-w-0").style("min-height: calc(100vh - 72px);"):
            right_panel()
            log_panel()
    ui.timer(1.1, _playback_tick)


def run_gui() -> None:
    """Запуск NiceGUI (блокирует до остановки сервера)."""
    viz_helpers.register_pyvis_static_files()
    _register_brand_logo()
    # favicon: только путь к файлу, emoji, data:, http(s) или SVG — не URL вида /_brand/...
    fav: str | Path
    if BRAND_LOGO_FILE is not None and BRAND_LOGO_FILE.is_file():
        fav = BRAND_LOGO_FILE
    else:
        fav = "🌸"
    ui.run(
        title="Работа с графами",
        port=8080,
        reload=False,
        show=True,
        favicon=fav,
        dark=False,
    )
