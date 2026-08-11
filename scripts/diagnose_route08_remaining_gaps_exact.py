from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import networkx as nx
import pandas as pd
import pyogrio
from shapely.geometry import LineString
from shapely.ops import substring, unary_union


ROOT = Path("/Users/kimeunchan/Documents/codex-pdf-ppt/external/EMV-Bus-Distance-Calculator")
SHAPE_POINTS = Path("/Users/kimeunchan/Desktop/Distance-Calculator/EMV-Bus-Distance-Calculator/data/regions/uiwang_village_08/gbis_official/route_shape_points.csv")
RAW_LINK = ROOT / "data/ktdb/[2026-07-01]NODELINKDATA/MOCT_LINK.shp"
TEST = ROOT / "output/regions/uiwang_village_08/doctor_plus_raw_recovery_test"
OUT = TEST / "exact_gap_diagnosis"


def text_id(value: object) -> str | None:
    if pd.isna(value):
        return None
    return str(value).split(".")[0]


def edge_graph(frame: gpd.GeoDataFrame, directed: bool) -> nx.Graph:
    graph = nx.DiGraph() if directed else nx.Graph()
    for row in frame.itertuples(index=False):
        f_node, t_node = text_id(row.F_NODE), text_id(row.T_NODE)
        if not f_node or not t_node:
            continue
        length = float(row.geometry.length)
        link_id = text_id(row.LINK_ID)
        if graph.has_edge(f_node, t_node) and graph[f_node][t_node]["weight"] <= length:
            continue
        graph.add_edge(f_node, t_node, weight=length, link_id=link_id, geometry=row.geometry)
    return graph


def graph_path(graph: nx.Graph, start: str, end: str) -> dict[str, object] | None:
    try:
        nodes = nx.shortest_path(graph, start, end, weight="weight")
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None
    edges = [graph[a][b] for a, b in zip(nodes, nodes[1:])]
    return {
        "nodes": nodes,
        "link_ids": [edge["link_id"] for edge in edges],
        "length_m": round(sum(float(edge["weight"]) for edge in edges), 3),
        "geometry": unary_union([edge["geometry"] for edge in edges]) if edges else None,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    points = pd.read_csv(SHAPE_POINTS)
    route = gpd.GeoSeries(
        [LineString(zip(points.longitude, points.latitude))], crs=4326
    ).to_crs(5186).iloc[0]
    gaps = pd.read_csv(TEST / "hybrid_virtual_gaps.csv")
    master = pd.read_csv(TEST / "hybrid_master_route_links.csv", dtype={"ktdb_link_id": "string"})
    stops = pd.read_csv(TEST / "hybrid_stop_nodes.csv")
    raw_info = pyogrio.read_info(RAW_LINK)
    raw_crs = raw_info["crs"]
    route_crs = "EPSG:5186"
    results: list[dict[str, object]] = []
    layers: list[gpd.GeoDataFrame] = []

    for gap in gaps.itertuples(index=False):
        order = int(gap.path_order)
        gap_geom = substring(route, float(gap.shape_start_chainage_m), float(gap.shape_end_chainage_m))
        route_gap = gpd.GeoSeries([gap_geom], crs=route_crs)
        raw_gap = route_gap.to_crs(raw_crs).iloc[0]
        nearby = pyogrio.read_dataframe(RAW_LINK, bbox=raw_gap.buffer(800).bounds)
        nearby["LINK_ID"] = nearby.LINK_ID.map(text_id)
        nearby["F_NODE"] = nearby.F_NODE.map(text_id)
        nearby["T_NODE"] = nearby.T_NODE.map(text_id)
        nearby_route_crs = nearby.to_crs(route_crs)

        previous = master[master.path_order < order].tail(1).iloc[0] if order > 1 else None
        following_rows = master[master.path_order > order].head(1)
        following = following_rows.iloc[0] if not following_rows.empty else None
        previous_link = text_id(str(previous.ktdb_link_id).split("|")[-1]) if previous is not None else None
        next_link = text_id(str(following.ktdb_link_id).split("|")[0]) if following is not None else None
        previous_row = nearby[nearby.LINK_ID.eq(previous_link)].head(1) if previous_link else nearby.iloc[0:0]
        next_row = nearby[nearby.LINK_ID.eq(next_link)].head(1) if next_link else nearby.iloc[0:0]
        previous_t = text_id(previous_row.iloc[0].T_NODE) if not previous_row.empty else None
        next_f = text_id(next_row.iloc[0].F_NODE) if not next_row.empty else None

        directed = edge_graph(nearby, True)
        undirected = edge_graph(nearby, False)
        directed_result = graph_path(directed, previous_t, next_f) if previous_t and next_f else None
        undirected_result = graph_path(undirected, previous_t, next_f) if previous_t and next_f else None

        def summarize(path: dict[str, object] | None) -> dict[str, object] | None:
            if path is None:
                return None
            geometry = path.pop("geometry")
            route_geometry = gpd.GeoSeries([geometry], crs=raw_crs).to_crs(route_crs).iloc[0]
            path["minimum_distance_to_official_gap_m"] = round(float(route_geometry.distance(gap_geom)), 3)
            path["overlap_in_20m_gap_corridor_m"] = round(float(route_geometry.intersection(gap_geom.buffer(20)).length), 3)
            return path

        directed_summary = summarize(directed_result)
        undirected_summary = summarize(undirected_result)
        near_distances = nearby_route_crs.geometry.distance(gap_geom)
        nearest_index = near_distances.nsmallest(10).index
        nearest = nearby_route_crs.loc[nearest_index, ["LINK_ID", "F_NODE", "T_NODE", "geometry"]].copy()
        nearest["distance_to_gap_m"] = near_distances.loc[nearest_index].round(3)
        nearest_ids = nearest.drop(columns="geometry").to_dict("records")

        stop_window = stops[
            stops.chainage_m.between(
                float(gap.shape_start_chainage_m) - 300,
                float(gap.shape_end_chainage_m) + 300,
            )
        ][["stationSeq", "stationName", "chainage_m", "snap_distance_m"]].to_dict("records")

        result = {
            "gap_path_order": order,
            "gap_start_m": float(gap.shape_start_chainage_m),
            "gap_end_m": float(gap.shape_end_chainage_m),
            "gap_length_m": round(float(gap.length_m), 3),
            "reason": str(gap.reason),
            "previous_link_id": previous_link,
            "previous_link_t_node": previous_t,
            "next_link_id": next_link,
            "next_link_f_node": next_f,
            "directed_topology_path": directed_summary,
            "undirected_topology_path": undirected_summary,
            "nearest_raw_links": nearest_ids,
            "stops_within_300m_chainage": stop_window,
        }
        results.append(result)

        gap_layer = gpd.GeoDataFrame(
            [{"gap_path_order": order, "gap_length_m": float(gap.length_m)}],
            geometry=[gap_geom], crs=route_crs,
        )
        nearest["gap_path_order"] = order
        layers.extend([gap_layer, nearest])

    (OUT / "route08_exact_gap_diagnosis.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    summary_rows = []
    for item in results:
        directed_path = item["directed_topology_path"]
        undirected_path = item["undirected_topology_path"]
        summary_rows.append(
            {
                "gap_path_order": item["gap_path_order"],
                "gap_start_m": item["gap_start_m"],
                "gap_end_m": item["gap_end_m"],
                "gap_length_m": item["gap_length_m"],
                "previous_link_id": item["previous_link_id"],
                "previous_t_node": item["previous_link_t_node"],
                "next_link_id": item["next_link_id"],
                "next_f_node": item["next_link_f_node"],
                "directed_path_found": directed_path is not None,
                "directed_path_length_m": directed_path["length_m"] if directed_path else None,
                "directed_distance_to_gap_m": directed_path["minimum_distance_to_official_gap_m"] if directed_path else None,
                "directed_corridor_overlap_m": directed_path["overlap_in_20m_gap_corridor_m"] if directed_path else None,
                "undirected_path_found": undirected_path is not None,
                "undirected_path_length_m": undirected_path["length_m"] if undirected_path else None,
                "undirected_distance_to_gap_m": undirected_path["minimum_distance_to_official_gap_m"] if undirected_path else None,
            }
        )
    summary = pd.DataFrame(summary_rows)
    summary.to_csv(OUT / "route08_exact_gap_summary.csv", index=False, encoding="utf-8-sig")
    print(summary.to_json(orient="records", force_ascii=False, indent=2))


if __name__ == "__main__":
    main()
