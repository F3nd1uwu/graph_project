import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from graph.graph import Graph
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "report_assets" / "images"
RESULTS_FILE = ROOT / "report_assets" / "results.json"


def to_nx(graph: Graph):
    g = nx.DiGraph() if graph.directed else nx.Graph()
    for v in graph.get_vertices():
        g.add_node(v)
    for edge in graph.get_edge_list():
        if len(edge) == 3:
            u, v, w = edge
        else:
            u, v = edge
            w = 1.0
        g.add_edge(u, v, weight=w)
    return g


def draw_graph(
    graph: Graph,
    filename: str,
    title: str,
    highlight_edges=None,
    highlight_nodes=None,
    seed: int = 42,
):
    highlight_edges = set(highlight_edges or [])
    highlight_nodes = set(highlight_nodes or [])
    G = to_nx(graph)
    pos = nx.spring_layout(G, seed=seed)

    plt.figure(figsize=(8, 5))
    node_colors = ["#ffecb3" if n in highlight_nodes else "#f5f5f5" for n in G.nodes()]
    nx.draw_networkx_nodes(G, pos, node_color=node_colors, edgecolors="#333333", linewidths=1.2)
    nx.draw_networkx_labels(G, pos, font_size=10)

    normal_edges = []
    marked_edges = []
    for u, v in G.edges():
        key = (u, v) if graph.directed else tuple(sorted((u, v), key=str))
        if key in highlight_edges:
            marked_edges.append((u, v))
        else:
            normal_edges.append((u, v))

    nx.draw_networkx_edges(
        G,
        pos,
        edgelist=normal_edges,
        arrows=graph.directed,
        edge_color="#666666",
        width=1.6,
        arrowstyle="-|>" if graph.directed else "-",
        arrowsize=14,
        connectionstyle="arc3,rad=0.08" if graph.directed else "arc3,rad=0.0",
    )
    nx.draw_networkx_edges(
        G,
        pos,
        edgelist=marked_edges,
        arrows=graph.directed,
        edge_color="#d32f2f",
        width=2.8,
        arrowstyle="-|>" if graph.directed else "-",
        arrowsize=16,
        connectionstyle="arc3,rad=0.08" if graph.directed else "arc3,rad=0.0",
    )

    if graph.weighted:
        labels = nx.get_edge_attributes(G, "weight")
        nx.draw_networkx_edge_labels(G, pos, edge_labels=labels, font_size=9)

    plt.title(title, fontsize=11)
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(OUT_DIR / filename, dpi=180)
    plt.close()


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    results = {}

    # IA 10 / IA 17
    g2 = Graph.from_file(str(DATA_DIR / "test2_directed_unweighted.json"))
    target = 5
    less_in = sorted(g2.find_vertices_with_less_in_degree(target), key=lambda x: str(x[0]))
    u, v = 1, 5
    mids = sorted([x for x in g2.adj_list[u] if v in g2.adj_list.get(x, {})], key=str)
    path2_edges = {(u, m) for m in mids} | {(m, v) for m in mids}
    draw_graph(g2, "ia_tasks_graph.png", "Ориентированный граф для задач IA (test2)", highlight_edges=path2_edges, highlight_nodes={u, v, *mids})
    less_nodes = {str(x[0]) for x in less_in}
    draw_graph(
        g2,
        "ia10_in_degree.png",
        "Ia-10: вершины с меньшей полустепенью захода (эталон v=5)",
        highlight_nodes=less_nodes | {str(target)},
    )
    results["ia10"] = {"target_vertex": target, "vertices_with_less_in_degree": less_in}
    results["ia17"] = {"u": u, "v": v, "intermediate_vertices": mids}

    tree_cmp = Graph.from_file(str(DATA_DIR / "tree1.json"))
    forest_cmp = Graph.from_file(str(DATA_DIR / "forest2.json"))
    draw_graph(tree_cmp, "ib17_tree1.png", "Iб-17: первый граф (tree1.json)")
    draw_graph(forest_cmp, "ib17_forest2.png", "Iб-17: второй граф (forest2.json)")

    # IB 18
    g1 = Graph.from_file(str(DATA_DIR / "test1_undirected_unweighted.json"))
    degrees = {str(v): g1.get_degree(v) for v in g1.get_vertices()}
    odd_vertices = sorted([v for v in g1.get_vertices() if g1.get_degree(v) % 2 == 1], key=str)
    g1_filtered = Graph.copy(g1)
    for ov in odd_vertices:
        g1_filtered.remove_vertex(ov)
    draw_graph(g1, "ib18_before.png", "Исходный граф для IB-18 (до удаления нечётных вершин)")
    draw_graph(g1_filtered, "ib18_after.png", "Граф после однократного удаления нечётных вершин")
    results["ib18"] = {
        "degrees": degrees,
        "odd_vertices": [str(x) for x in odd_vertices],
        "remaining_vertices": [str(x) for x in g1_filtered.get_vertices()],
        "remaining_edges": [list(edge) for edge in g1_filtered.get_edge_list()],
    }

    # II 18
    tree = Graph.from_file(str(DATA_DIR / "tree1.json"))
    forest = Graph.from_file(str(DATA_DIR / "forest2.json"))
    other = Graph.from_file(str(DATA_DIR / "other3.json"))
    draw_graph(tree, "ii18_tree.png", "Классификация: дерево (tree1)")
    draw_graph(forest, "ii18_forest.png", "Классификация: лес (forest2)")
    draw_graph(other, "ii18_other.png", "Классификация: другой граф (other3)")
    results["ii18"] = {
        "tree1": tree.classify_graph(),
        "forest2": forest.classify_graph(),
        "other3": other.classify_graph(),
    }

    # II 35 (BFS distances by path length)
    g6 = Graph.from_file(str(DATA_DIR / "6.json"))
    start, k = "A", 2
    distances = g6.find_vertices_by_path_length(start, k)
    near_nodes = sorted([str(v) for v, d in distances.items() if d <= k], key=str)
    draw_graph(g6, "ii35_bfs.png", "Граф для задачи II-35 (поиск вершин в пределах k рёбер)", highlight_nodes=set(distances.keys()))
    results["ii35"] = {"start": start, "k": k, "distances": {str(a): b for a, b in distances.items()}, "reachable_within_k": near_nodes}

    # III (Kruskal)
    gk = Graph.from_file(str(DATA_DIR / "kraskal.json"))
    mst_result, _ = gk.find_mst_kruskal()
    mst_edges, total_w = mst_result
    mst_norm = {tuple(sorted((u, v), key=str)) for (u, v, _) in mst_edges}
    draw_graph(gk, "iii_kruskal_source.png", "Исходный взвешенный граф (kraskal.json)")
    draw_graph(gk, "iii_kruskal_mst.png", "Минимальный остов (Краскал): выделенные рёбра", highlight_edges=mst_norm)
    results["iii"] = {"mst_edges": [list(x) for x in mst_edges], "total_weight": total_w}

    # IVa 1 (Dijkstra + limit)
    g4 = Graph.from_file(str(DATA_DIR / "test4_directed_weighted.json"))
    dij, _ = g4.find_shortest_path_dijkstra("S", "T")
    path_edges = {(dij["path"][i], dij["path"][i + 1]) for i in range(len(dij["path"]) - 1)}
    draw_graph(g4, "iva_dijkstra.png", "Кратчайший путь S->T (IVa-1)", highlight_edges=path_edges, highlight_nodes=set(dij["path"]))
    results["iva1"] = {"source": "S", "target": "T", "distance": dij["distance"], "path": dij["path"], "checks": {"L=5": dij["distance"] <= 5, "L=6": dij["distance"] <= 6}}

    # IVb 7 (N-periphery)
    gf = Graph.from_file(str(DATA_DIR / "floyd_bez_otric.json"))
    per_4, _ = gf.find_n_periphery_bellman_ford("A", 4)
    per_5, _ = gf.find_n_periphery_bellman_ford("A", 5)
    draw_graph(gf, "ivb_periphery.png", "Граф для IVb-7 (N-периферия от вершины A)")
    results["ivb7"] = {"start": "A", "N=4": [str(x) for x in per_4], "N=5": [str(x) for x in per_5]}

    # IVc 9 (vertices with dist to target <= N using Floyd)
    gb = Graph.from_file(str(DATA_DIR / "belman_ford_A5_DEF.json"))
    dist, msg = gb.find_all_pairs_shortest_paths_floyd()
    target_c, n_c = "E", 3
    selected = sorted(
        [str(vtx) for vtx in gb.get_vertices() if dist[vtx][target_c] <= n_c],
        key=str,
    )
    highlight_nodes_c = set(selected) | {target_c}
    draw_graph(gb, "ivc_vertices_to_target.png", "IVc-9: вершины, из которых до E можно дойти с весом <= 3", highlight_nodes=highlight_nodes_c)
    results["ivc9"] = {"target": target_c, "N": n_c, "selected_vertices": selected, "floyd_message": msg}

    # V (max flow)
    gm = Graph.from_file(str(DATA_DIR / "max_flow_parallel_routes.json"))
    meta = json.loads((DATA_DIR / "max_flow_parallel_routes.json").read_text(encoding="utf-8"))
    flow, _ = gm.find_max_flow_edmonds_karp(meta["source"], meta["sink"])
    used_edges = {(e["from"], e["to"]) for e in flow["edge_flows"] if e["flow"] > 0}
    draw_graph(gm, "v_maxflow.png", "Сеть max_flow_parallel_routes (ненулевые дуги потока выделены)", highlight_edges=used_edges)
    results["v"] = {
        "source": meta["source"],
        "sink": meta["sink"],
        "max_flow": flow["max_flow"],
        "augmenting_paths": flow["augmenting_paths"],
    }

    RESULTS_FILE.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Saved images to: {OUT_DIR}")
    print(f"[OK] Saved results to: {RESULTS_FILE}")


if __name__ == "__main__":
    main()
