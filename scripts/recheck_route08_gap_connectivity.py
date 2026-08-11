from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import networkx as nx
import pandas as pd
from shapely.geometry import Point
from shapely.ops import substring


REPO = Path("/Users/kimeunchan/Desktop/Distance-Calculator/EMV-Bus-Distance-Calculator")
SRC = REPO / "src"
sys.path.insert(0, str(SRC))

from route_geometry_loader import load_shape_points, project_and_resample  # noqa: E402


SHAPE_POINTS = REPO / "data/regions/uiwang_village_08/gbis_official/route_shape_points.csv"
MASTER = REPO / "output/regions/uiwang_village_08/hybrid_master_full_shp/hybrid_master_route_links.csv"
FULL_SHP = REPO / "data/ktdb/[2026-07-01]NODELINKDATA/MOCT_LINK.shp"
LINK_CSV = Path("/Users/kimeunchan/Downloads/moct_link_kr.csv")
OUT = Path("/Users/kimeunchan/Documents/codex-pdf-ppt/output/analysis/route08_gap_recheck")


def first_id(value: object) -> str:
    values = [item for item in str(value).split("|") if item and item != "nan"]
    return values[0] if values else ""


def last_id(value: object) -> str:
    values = [item for item in str(value).split("|") if item and item != "nan"]
    return values[-1] if values else ""


def make_graph(links: gpd.GeoDataFrame, directed: bool) -> nx.Graph:
    graph = nx.DiGraph() if directed else nx.Graph()
    for row in links.itertuples(index=False):
        f_node, t_node = str(row.F_NODE), str(row.T_NODE)
        length = float(row.LENGTH) if pd.notna(row.LENGTH) and float(row.LENGTH) > 0 else float(row.geometry.length)
        link_id = str(row.LINK_ID)
        previous = graph.get_edge_data(f_node, t_node)
        if previous is None or (length, link_id) < (float(previous["length_m"]), str(previous["link_id"])):
            graph.add_edge(f_node, t_node, length_m=length, link_id=link_id)
    return graph


def path_links(graph: nx.Graph, source: str, target: str) -> tuple[float | None, list[str]]:
    if not source or not target or source not in graph or target not in graph:
        return None, []
    try:
        nodes = nx.shortest_path(graph, source, target, weight="length_m")
    except nx.NetworkXNoPath:
        return None, []
    links = [str(graph[a][b]["link_id"]) for a, b in zip(nodes, nodes[1:])]
    length = sum(float(graph[a][b]["length_m"]) for a, b in zip(nodes, nodes[1:]))
    return length, links


def main() -> None:
    points = load_shape_points(SHAPE_POINTS)
    shp_probe = gpd.read_file(FULL_SHP, rows=1)
    projected, _ = project_and_resample(points, shp_probe.crs, 10)
    route = projected.geometry.iloc[0]
    occurrences = pd.read_csv(MASTER, dtype={"ktdb_link_id": "string"})
    gaps = occurrences[occurrences.source.eq("GBIS_SHAPE_SUPPLEMENT")].copy()

    bounds = route.buffer(1000).bounds
    full = gpd.read_file(FULL_SHP, bbox=bounds)
    for column in ("LINK_ID", "F_NODE", "T_NODE"):
        full[column] = full[column].astype("string")
    full = full.drop_duplicates("LINK_ID").reset_index(drop=True)
    lookup = full.set_index("LINK_ID")

    csv_links = pd.read_csv(
        LINK_CSV,
        usecols=["LINK_ID", "F_NODE", "T_NODE", "LENGTH"],
        dtype={"LINK_ID": "string", "F_NODE": "string", "T_NODE": "string"},
        low_memory=False,
        encoding="cp949",
    )
    csv_ids = set(csv_links.LINK_ID)
    full["in_doctor_csv"] = full.LINK_ID.isin(csv_ids)

    directed = make_graph(full, directed=True)
    undirected = make_graph(full, directed=False)
    rows: list[dict[str, object]] = []
    candidate_rows: list[dict[str, object]] = []

    for gap in gaps.itertuples(index=False):
        start_m, end_m = float(gap.shape_start_chainage_m), float(gap.shape_end_chainage_m)
        gap_line = substring(route, start_m, end_m)
        previous = occurrences[occurrences.shape_end_chainage_m <= start_m].tail(1)
        following = occurrences[occurrences.shape_start_chainage_m >= end_m].head(1)
        previous_id = last_id(previous.iloc[0].ktdb_link_id) if not previous.empty else ""
        next_id = first_id(following.iloc[0].ktdb_link_id) if not following.empty else ""
        previous_t = str(lookup.loc[previous_id].T_NODE) if previous_id in lookup.index else ""
        next_f = str(lookup.loc[next_id].F_NODE) if next_id in lookup.index else ""

        local = full[full.geometry.intersects(gap_line.buffer(250))].copy()
        local["distance_to_gap_m"] = local.geometry.distance(gap_line)
        local["overlap_20m_m"] = local.geometry.intersection(gap_line.buffer(20)).length
        local = local.sort_values(["distance_to_gap_m", "LINK_ID"]).head(80)
        for rank, link in enumerate(local.itertuples(index=False), start=1):
            candidate_rows.append(
                {
                    "gap_path_order": int(gap.path_order),
                    "candidate_rank_by_distance": rank,
                    "LINK_ID": str(link.LINK_ID),
                    "F_NODE": str(link.F_NODE),
                    "T_NODE": str(link.T_NODE),
                    "LENGTH_M": float(link.LENGTH),
                    "distance_to_gap_m": float(link.distance_to_gap_m),
                    "overlap_20m_m": float(link.overlap_20m_m),
                    "in_doctor_csv": bool(link.in_doctor_csv),
                    "connects_previous": bool(previous_t and str(link.F_NODE) == previous_t),
                    "connects_next": bool(next_f and str(link.T_NODE) == next_f),
                }
            )

        directed_length, directed_ids = path_links(directed, previous_t, next_f)
        undirected_length, undirected_ids = path_links(undirected, previous_t, next_f)
        rows.append(
            {
                "gap_path_order": int(gap.path_order),
                "gap_start_m": start_m,
                "gap_end_m": end_m,
                "gap_length_m": end_m - start_m,
                "reason": str(gap.reason),
                "previous_link_id": previous_id,
                "previous_t_node": previous_t,
                "next_link_id": next_id,
                "next_f_node": next_f,
                "nearest_link_distance_m": float(local.distance_to_gap_m.min()) if not local.empty else None,
                "links_within_20m": int((local.distance_to_gap_m <= 20).sum()),
                "links_within_50m": int((local.distance_to_gap_m <= 50).sum()),
                "links_within_100m": int((local.distance_to_gap_m <= 100).sum()),
                "directed_path_length_m": directed_length,
                "directed_path_link_ids": "|".join(directed_ids),
                "directed_path_all_in_doctor_csv": bool(directed_ids and all(item in csv_ids for item in directed_ids)),
                "undirected_path_length_m": undirected_length,
                "undirected_path_link_ids": "|".join(undirected_ids),
                "undirected_path_all_in_doctor_csv": bool(undirected_ids and all(item in csv_ids for item in undirected_ids)),
            }
        )

    result = pd.DataFrame(rows)
    candidates = pd.DataFrame(candidate_rows)
    path_ids: set[str] = set()
    for column in ("directed_path_link_ids", "undirected_path_link_ids"):
        for value in result[column].fillna(""):
            path_ids.update(item for item in str(value).split("|") if item)
    history_columns = [
        "LINK_ID", "F_NODE", "T_NODE", "ROAD_NAME", "LENGTH",
        "HIST_TYPE", "HISTREMARK", "in_doctor_csv",
    ]
    path_history = full[full.LINK_ID.isin(path_ids)][history_columns].copy()
    path_history["history_target_in_doctor_csv"] = path_history.HISTREMARK.astype("string").isin(csv_ids)
    path_history = path_history.sort_values("LINK_ID")
    OUT.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUT / "gap_connectivity_recheck.csv", index=False, encoding="utf-8-sig")
    candidates.to_csv(OUT / "gap_nearby_links_full.csv", index=False, encoding="utf-8-sig")
    path_history.to_csv(OUT / "gap_path_link_history.csv", index=False, encoding="utf-8-sig")
    summary = {
        "doctor_csv_link_rows": len(csv_links),
        "doctor_csv_unique_link_ids": int(csv_links.LINK_ID.nunique()),
        "full_shp_links_in_route_1km_bbox": len(full),
        "full_shp_bbox_links_in_doctor_csv": int(full.in_doctor_csv.sum()),
        "gap_count": len(result),
        "internal_gaps_with_directed_path": int(result.directed_path_length_m.notna().sum()),
        "internal_gaps_with_undirected_path": int(result.undirected_path_length_m.notna().sum()),
    }
    (OUT / "gap_connectivity_recheck_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
