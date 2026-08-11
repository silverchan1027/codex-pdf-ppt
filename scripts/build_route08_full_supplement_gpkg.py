from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyogrio
from shapely.geometry import LineString


WORKSPACE = Path("/Users/kimeunchan/Documents/codex-pdf-ppt")
PROJECT = WORKSPACE / "external/EMV-Bus-Distance-Calculator"
FULL_LINK_CSV = PROJECT / "data/derived/full_doctor_link_supplement/moct_link_kr_full_supplemented.csv"
RAW_LINK_SHP = PROJECT / "data/ktdb/[2026-07-01]NODELINKDATA/MOCT_LINK.shp"
SHAPE_POINTS = Path("/Users/kimeunchan/Desktop/Distance-Calculator/EMV-Bus-Distance-Calculator/data/regions/uiwang_village_08/gbis_official/route_shape_points.csv")
OUTPUT = PROJECT / "data/derived/full_doctor_link_supplement/route08_full_supplement_corridor.gpkg"


def main() -> None:
    points = pd.read_csv(SHAPE_POINTS)
    raw_crs = pyogrio.read_info(RAW_LINK_SHP)["crs"]
    route = gpd.GeoSeries(
        [LineString(zip(points.longitude, points.latitude))], crs=4326
    ).to_crs(raw_crs).iloc[0]
    bounds = route.buffer(250).bounds
    geometry = pyogrio.read_dataframe(RAW_LINK_SHP, bbox=bounds)
    geometry["LINK_ID"] = geometry.LINK_ID.astype("string")
    geometry = geometry[geometry.geometry.intersects(route.buffer(200))].copy()
    full = pd.read_csv(FULL_LINK_CSV, encoding="utf-8-sig", dtype="string")
    full = full[full.LINK_ID.isin(set(geometry.LINK_ID))].copy()
    attributes = [column for column in full.columns if column != "LINK_ID"]
    geometry = geometry.drop(columns=[column for column in attributes if column in geometry.columns])
    merged = geometry.merge(full, on="LINK_ID", how="left", validate="one_to_one")
    if merged.F_NODE.isna().any() or merged.T_NODE.isna().any():
        raise ValueError("전체 보완 CSV와 도형을 결합하지 못한 링크가 있습니다.")
    merged = gpd.GeoDataFrame(merged, geometry="geometry", crs=raw_crs)
    merged["LENGTH_GEOM_M"] = merged.geometry.length
    merged["GEOM_DIRECTION"] = "F_TO_T"
    merged["VALIDATION_STATUS"] = "FULL_SUPPLEMENT_100PCT"
    merged["CATALOG_SOURCE"] = "DOCTOR_PRIORITY_RAW_COMPLETE"
    if OUTPUT.exists():
        OUTPUT.unlink()
    merged.to_file(OUTPUT, layer="links", driver="GPKG")
    summary = {
        "route_id": "241397007",
        "full_supplement_total_link_ids": 1_555_158,
        "route_corridor_links": len(merged),
        "route_corridor_unique_link_ids": merged.LINK_ID.nunique(),
        "route_corridor_duplicate_link_ids": int(merged.LINK_ID.duplicated().sum()),
        "missing_attributes": int(merged.F_NODE.isna().sum() + merged.T_NODE.isna().sum()),
        "output_gpkg": str(OUTPUT),
        "status": "ROUTE08_FULL_SUPPLEMENT_CORRIDOR_PASS",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
