from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import get_point


REPO = Path("/Users/kimeunchan/Desktop/Distance-Calculator/EMV-Bus-Distance-Calculator")
SRC = REPO / "src"
sys.path.insert(0, str(SRC))

from route_geometry_loader import load_shape_points, project_and_resample  # noqa: E402


SHAPE_POINTS = REPO / "data/regions/uiwang_village_08/gbis_official/route_shape_points.csv"
FULL_SHP = REPO / "data/ktdb/[2026-07-01]NODELINKDATA/MOCT_LINK.shp"
NODE_CSV = Path("/Users/kimeunchan/Downloads/moct_node_5186_4326.csv")
OUTPUT = Path("/Users/kimeunchan/Documents/codex-pdf-ppt/output/analysis/route08_full_shp_corridor.gpkg")


def main() -> None:
    points = load_shape_points(SHAPE_POINTS)
    probe = gpd.read_file(FULL_SHP, rows=1)
    projected, _ = project_and_resample(points, probe.crs, 10)
    route = projected.geometry.iloc[0]
    links = gpd.read_file(FULL_SHP, bbox=route.buffer(350).bounds).copy()
    for column in ("LINK_ID", "F_NODE", "T_NODE"):
        links[column] = links[column].astype("string")
    links = links.drop_duplicates("LINK_ID").reset_index(drop=True)

    required_nodes = set(links.F_NODE) | set(links.T_NODE)
    nodes = pd.read_csv(
        NODE_CSV,
        encoding="cp949",
        usecols=["NODE_ID", "X_5186", "Y_5186"],
        dtype={"NODE_ID": "string"},
        low_memory=False,
    )
    nodes = nodes[nodes.NODE_ID.isin(required_nodes)].drop_duplicates("NODE_ID").set_index("NODE_ID")
    if not required_nodes.issubset(set(nodes.index)):
        raise ValueError(f"링크 끝점 노드 누락: {len(required_nodes - set(nodes.index))}개")

    f_xy = nodes.loc[links.F_NODE, ["X_5186", "Y_5186"]].to_numpy(float)
    t_xy = nodes.loc[links.T_NODE, ["X_5186", "Y_5186"]].to_numpy(float)
    start = get_point(links.geometry.array, 0)
    end = get_point(links.geometry.array, -1)
    start_xy = np.column_stack((gpd.GeoSeries(start).x, gpd.GeoSeries(start).y))
    end_xy = np.column_stack((gpd.GeoSeries(end).x, gpd.GeoSeries(end).y))
    aligned = np.hypot(*(start_xy - f_xy).T) + np.hypot(*(end_xy - t_xy).T)
    reversed_ = np.hypot(*(start_xy - t_xy).T) + np.hypot(*(end_xy - f_xy).T)

    links["LENGTH_SOURCE_M"] = pd.to_numeric(links.LENGTH, errors="coerce")
    links["LENGTH_GEOM_M"] = links.geometry.length
    links["GEOM_DIRECTION"] = np.where(aligned <= reversed_, "F_TO_T", "T_TO_F")
    links["ENDPOINT_ERROR_M"] = np.minimum(aligned, reversed_) / 2
    links["LENGTH_ERROR_PCT"] = (
        (links.LENGTH_GEOM_M - links.LENGTH_SOURCE_M).abs() / links.LENGTH_SOURCE_M * 100
    )
    links["VALIDATION_STATUS"] = np.where(
        (links.ENDPOINT_ERROR_M <= 1.0) & (links.LENGTH_ERROR_PCT <= 1.0), "PASS", "REVIEW"
    )
    links["CATALOG_SOURCE"] = "FULL_SHP_LENGTH_AND_GEOMETRY"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if OUTPUT.exists():
        OUTPUT.unlink()
    links.to_file(OUTPUT, layer="links", driver="GPKG", engine="pyogrio")
    print(
        {
            "links": len(links),
            "pass": int(links.VALIDATION_STATUS.eq("PASS").sum()),
            "review": int(links.VALIDATION_STATUS.eq("REVIEW").sum()),
            "max_endpoint_error_m": float(links.ENDPOINT_ERROR_M.max()),
        }
    )


if __name__ == "__main__":
    main()
