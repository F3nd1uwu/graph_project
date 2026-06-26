"""Визуализация графа (PyVis + NetworkX)."""
from __future__ import annotations

import base64
import io
import json
import math
import os
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple, Union

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
from matplotlib.figure import Figure
from pyvis.network import Network

from graph.graph import Graph

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Интерактивная схема: HTML с vis-network (in_line) + отдача с того же origin, что и NiceGUI.
PYVIS_STATIC_DIR = Path(__file__).resolve().parent / "_pyvis_static"
PYVIS_HTML_FILE = PYVIS_STATIC_DIR / "graph.html"
_pyvis_static_registered = False


def register_pyvis_static_files() -> None:
    """Вызывать один раз перед ui.run()."""
    global _pyvis_static_registered
    if _pyvis_static_registered:
        return
    from nicegui import app

    PYVIS_STATIC_DIR.mkdir(parents=True, exist_ok=True)
    app.add_static_files("/pyvis_static", str(PYVIS_STATIC_DIR))
    _pyvis_static_registered = True


def data_path(filename: str) -> str:
    """Путь к файлу в каталоге data относительно корня проекта."""
    name = filename.strip().replace("\\", "/").split("/")[-1]
    return os.path.join(ROOT, "data", name)


def convert_vertex_id(graph: Graph, val: str) -> Any:
    """Как в ui.analysis.UIAnalysisMixin._convert_vertex_id."""
    s = str(val).strip()
    if s.isdigit():
        n = int(s)
        if n in graph.adj_list:
            return n
    return s


def _norm_edge(u: Any, v: Any, directed: bool) -> Tuple[Any, Any]:
    if directed:
        return (u, v)
    su, sv = str(u), str(v)
    if su < sv:
        return (u, v)
    if sv < su:
        return (v, u)
    return (u, v) if id(u) <= id(v) else (v, u)


def _edge_set(edges: Iterable[Tuple], directed: bool) -> Set[Tuple[Any, Any]]:
    out: Set[Tuple[Any, Any]] = set()
    for t in edges:
        if len(t) >= 2:
            u, v = t[0], t[1]
            out.add(_norm_edge(u, v, directed))
    return out


def _nx_graph(graph: Graph) -> Union[nx.Graph, nx.DiGraph]:
    G: Union[nx.Graph, nx.DiGraph] = nx.DiGraph() if graph.directed else nx.Graph()
    for v in graph.get_vertices():
        G.add_node(v)
    for edge in graph.get_edge_list():
        if len(edge) == 3:
            u, v, w = edge[0], edge[1], edge[2]
        else:
            u, v = edge[0], edge[1]
            w = 1.0
        G.add_edge(u, v, weight=float(w))
    return G


def graph_to_pyvis_html(
    graph: Graph,
    highlight_edges: Optional[Iterable[Tuple[Any, ...]]] = None,
    highlight_nodes: Optional[Iterable[Any]] = None,
    highlight_color: str = "#c2185b",
    default_edge_color: str = "#c9a0b8",
) -> str:
    """
    Полный HTML PyVis. cdn_resources='in_line' — vis-network встроен в страницу (без vis с CDN).
    Bootstrap по-прежнему с jsdelivr (в iframe с обычного http-origin загружается).
    """
    G = _nx_graph(graph)
    if len(G.nodes) == 0:
        return (
            "<!DOCTYPE html><html><body style='background:#fff8fc;color:#4a1942;padding:1rem'>"
            "Граф без вершин.</body></html>"
        )

    pos = nx.spring_layout(G, seed=42, k=2 / math.sqrt(max(len(G), 1)))
    high = _edge_set(
        ((e[0], e[1]) for e in (highlight_edges or ())),
        graph.directed,
    )
    high_nodes = set(highlight_nodes or ())

    net = Network(
        height="680px",
        width="100%",
        directed=graph.directed,
        bgcolor="#fff8fc",
        font_color="#4a1942",
        notebook=False,
        cdn_resources="in_line",
    )
    edges_opts: Dict[str, Any] = {"smooth": {"type": "continuous"}}
    if graph.directed:
        edges_opts["arrows"] = "to"
    opts = {
        "physics": {"enabled": False},
        "interaction": {
            "navigationButtons": True,
            "hover": True,
            "zoomView": True,
            "dragView": True,
            "dragNodes": True,
            "tooltipDelay": 120,
        },
        "nodes": {
            "font": {
                "size": 15,
                "color": "#4a1942",
                "align": "center",
                "vadjust": -40,
            },
            "margin": 12,
        },
        "edges": edges_opts,
    }
    net.set_options(json.dumps(opts))

    for n in G.nodes:
        x, y = pos[n]
        is_hi_node = n in high_nodes
        node_color = "#ffe082" if is_hi_node else "#ffffff"
        node_border = "#ff8f00" if is_hi_node else "#e91e8c"
        net.add_node(
            n,
            label=str(n),
            x=float(x * 900),
            y=float(y * 900),
            physics=False,
            color=node_color,
            borderWidth=4 if is_hi_node else 2,
            borderColor=node_border,
            font={"size": 15, "color": "#4a1942", "align": "center", "vadjust": -22},
        )

    for u, v, data in G.edges(data=True):
        w = data.get("weight", 1.0)
        label = f"{w}" if graph.weighted else ""
        key = _norm_edge(u, v, graph.directed)
        is_hi = key in high
        net.add_edge(
            u,
            v,
            title=label,
            label=label if label else None,
            color=highlight_color if is_hi else default_edge_color,
            width=4 if is_hi else 1.8,
        )

    return net.generate_html()


def graph_iframe_markup(
    graph: Graph,
    highlight_edges: Optional[Iterable[Tuple[Any, ...]]] = None,
    highlight_nodes: Optional[Iterable[Any]] = None,
) -> str:
    """Пишет HTML на диск и возвращает разметку iframe (тот же origin, что у NiceGUI)."""
    raw = graph_to_pyvis_html(
        graph,
        highlight_edges=highlight_edges,
        highlight_nodes=highlight_nodes,
    )
    PYVIS_STATIC_DIR.mkdir(parents=True, exist_ok=True)
    PYVIS_HTML_FILE.write_text(raw, encoding="utf-8")
    ts = int(time.time() * 1000)
    return (
        f'<iframe title="graph" src="/pyvis_static/graph.html?_={ts}" '
        'allowfullscreen="true" '
        'style="width:100%;height:72vh;max-height:820px;min-height:420px;'
        'border:0;border-radius:12px;background:#fff8fc;box-shadow:inset 0 0 0 1px rgba(233,30,140,0.12);"></iframe>'
    )


def graph_classification_markdown(graph: Graph) -> str:
    c = graph.classify_graph()
    names = {"tree": "ДЕРЕВО", "forest": "ЛЕС", "other": "ДРУГОЙ ТИП"}
    rus = names.get(c, str(c))
    return f"**Классификация графа:** {rus}"


def path_to_edge_pairs(path: List[Any]) -> List[Tuple[Any, Any]]:
    return [(path[i], path[i + 1]) for i in range(len(path) - 1)]


def floyd_heatmap(distances: Dict[Any, Dict[Any, float]], vertices: List[Any]) -> Figure:
    verts = sorted(vertices, key=str)
    n = len(verts)
    z = [[0.0] * n for _ in range(n)]
    text: List[List[str]] = []
    for i, u in enumerate(verts):
        trow: List[str] = []
        for j, v in enumerate(verts):
            d = distances[u][v]
            if d == float("inf"):
                z[i][j] = float("nan")
                trow.append("inf")
            elif d == float("-inf"):
                z[i][j] = float("nan")
                trow.append("-inf")
            else:
                z[i][j] = float(d)
                trow.append(str(int(d)) if d % 1 == 0 else f"{d:.2f}")
        text.append(trow)

    fig, ax = plt.subplots(figsize=(max(6, n * 0.45), max(5, n * 0.4)))
    fig.patch.set_facecolor("#fff8fc")
    ax.set_facecolor("#ffffff")
    im = ax.imshow(z, cmap="RdPu", aspect="auto")
    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels([str(x) for x in verts], rotation=45, ha="right", color="#4a1942")
    ax.set_yticklabels([str(y) for y in verts], color="#4a1942")
    ax.tick_params(colors="#4a1942")
    for i in range(n):
        for j in range(n):
            ax.text(j, i, text[i][j], ha="center", va="center", color="#2d0a24", fontsize=8)
    ax.set_title("Матрица кратчайших расстояний (Флойд — Уоршелл)", color="#4a1942")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04).ax.yaxis.set_tick_params(colors="#4a1942")
    fig.tight_layout()
    return fig


def bar_path_lengths(distances: Dict[Any, int], exclude_start: Any) -> Figure:
    """Столбчатая диаграмма: вершина -> расстояние от старта (BFS)."""
    items = [
        (str(k), v)
        for k, v in sorted(distances.items(), key=lambda x: (x[1], str(x[0])))
        if k != exclude_start
    ]
    fig, ax = plt.subplots(figsize=(max(7, len(items) * 0.35), 4))
    fig.patch.set_facecolor("#fff8fc")
    ax.set_facecolor("#ffffff")
    if not items:
        ax.text(0.5, 0.5, "Нет других вершин в пределах k", ha="center", va="center", color="#4a1942", transform=ax.transAxes)
        ax.axis("off")
        return fig
    labels, vals = zip(*items)
    ax.bar(labels, vals, color="#f48fb1", edgecolor="#e91e8c", linewidth=0.8)
    ax.set_title("Расстояния от начальной вершины (число рёбер)", color="#4a1942")
    ax.set_xlabel("Вершина", color="#4a1942")
    ax.set_ylabel("Мин. число рёбер", color="#4a1942")
    ax.tick_params(axis="x", rotation=45, colors="#4a1942")
    ax.tick_params(axis="y", colors="#4a1942")
    for spine in ax.spines.values():
        spine.set_color("#f8bbd0")
    fig.tight_layout()
    return fig


def figure_to_data_url(fig: Figure, dpi: int = 110) -> str:
    """PNG в data URL; закрывает фигуру."""
    buf = io.BytesIO()
    fig.savefig(
        buf,
        format="png",
        dpi=dpi,
        bbox_inches="tight",
        pad_inches=0.25,
        facecolor=fig.get_facecolor(),
    )
    plt.close(fig)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
