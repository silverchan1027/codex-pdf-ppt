from __future__ import annotations

import csv
import heapq
import json
from collections import defaultdict
from pathlib import Path

import pyogrio


GPKG = Path("/Users/kimeunchan/Desktop/Distance-Calculator/EMV-Bus-Distance-Calculator/output/road_network/ktdb_road_network_full.gpkg")
OUT = Path("/Users/kimeunchan/Documents/codex-pdf-ppt/output/analysis/route08_gap_recheck")
PAIRS = [
    (72, "2260001702", "2260094600"),
    (133, "2250011002", "2250002902"),
    (227, "2250002901", "2250121600"),
]


def dijkstra(adjacency, source: str, target: str):
    queue = [(0.0, source)]
    distances = {source: 0.0}
    parent: dict[str, tuple[str, str]] = {}
    while queue:
        distance, node = heapq.heappop(queue)
        if distance != distances.get(node):
            continue
        if node == target:
            nodes = [target]
            links = []
            while nodes[-1] != source:
                previous, link_id = parent[nodes[-1]]
                links.append(link_id)
                nodes.append(previous)
            return distance, list(reversed(links)), len(distances)
        for next_node, length, link_id in adjacency.get(node, []):
            new_distance = distance + length
            if new_distance < distances.get(next_node, float("inf")):
                distances[next_node] = new_distance
                parent[next_node] = (node, link_id)
                heapq.heappush(queue, (new_distance, next_node))
    return None, [], len(distances)


def main() -> None:
    frame = pyogrio.read_dataframe(
        GPKG,
        layer="links",
        columns=["LINK_ID", "F_NODE", "T_NODE", "LENGTH_SOURCE_M"],
        read_geometry=False,
    )
    directed = defaultdict(list)
    undirected = defaultdict(list)
    for row in frame.itertuples(index=False):
        link_id = str(row.LINK_ID)
        first, second = str(row.F_NODE), str(row.T_NODE)
        length = float(row.LENGTH_SOURCE_M)
        directed[first].append((second, length, link_id))
        undirected[first].append((second, length, link_id))
        undirected[second].append((first, length, link_id))

    rows = []
    for gap, source, target in PAIRS:
        directed_length, directed_links, directed_visited = dijkstra(directed, source, target)
        undirected_length, undirected_links, undirected_visited = dijkstra(undirected, source, target)
        rows.append(
            {
                "gap_path_order": gap,
                "source_node": source,
                "target_node": target,
                "directed_path_length_m": directed_length,
                "directed_link_count": len(directed_links),
                "directed_link_ids": "|".join(directed_links),
                "directed_visited_nodes": directed_visited,
                "undirected_path_length_m": undirected_length,
                "undirected_link_count": len(undirected_links),
                "undirected_link_ids": "|".join(undirected_links),
                "undirected_visited_nodes": undirected_visited,
            }
        )
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "gap_national_graph_recheck.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = {"current_csv_links": len(frame), "results": rows}
    (OUT / "gap_national_graph_recheck.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
