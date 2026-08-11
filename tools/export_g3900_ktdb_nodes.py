from __future__ import annotations

import io
import subprocess
from pathlib import Path

import geopandas as gpd
import pandas as pd


REPO = Path("/Users/kimeunchan/Desktop/Distance-Calculator/EMV-Bus-Distance-Calculator")
NODE_SHP = REPO / "data/ktdb/[2026-07-01]NODELINKDATA/MOCT_NODE.shp"
GIT_OBJECT = (
    "codex/g3900-full-24:output/regions/uiwang_station/226000022/"
    "full_24_baseline/selected_path_links.csv"
)
OUTPUT = Path("outputs/g3900_ktdb_nodes_used.csv")
LINK_OUTPUT = Path("outputs/g3900_ktdb_links_used.csv")


def main() -> None:
    raw = subprocess.check_output(["git", "show", GIT_OBJECT], cwd=REPO)
    links = pd.read_csv(io.BytesIO(raw), encoding="utf-8-sig", dtype=str)

    ordered_rows: list[dict[str, str | int]] = []
    seen: set[str] = set()
    for row in links.itertuples(index=False):
        for position, node_id in (
            ("구간출발노드", row.PATH_FROM_NODE),
            ("구간도착노드", row.PATH_TO_NODE),
        ):
            node_id = str(node_id)
            if node_id in seen:
                continue
            seen.add(node_id)
            ordered_rows.append(
                {
                    "노선내최초등장순서": len(ordered_rows) + 1,
                    "NODE_ID": node_id,
                    "최초등장구간번호": row.구간번호,
                    "출발정류장": row.출발정류장,
                    "도착정류장": row.도착정류장,
                    "경로내위치": position,
                }
            )

    order = pd.DataFrame(ordered_rows)
    nodes = gpd.read_file(NODE_SHP)
    nodes["NODE_ID"] = nodes["NODE_ID"].astype(str)
    selected = nodes[nodes["NODE_ID"].isin(seen)].copy()
    selected["KTDB_X"] = selected.geometry.x
    selected["KTDB_Y"] = selected.geometry.y
    wgs84 = selected.to_crs(epsg=4326)
    selected["경도"] = wgs84.geometry.x
    selected["위도"] = wgs84.geometry.y

    columns = [
        "NODE_ID",
        "NODE_TYPE",
        "NODE_NAME",
        "TURN_P",
        "UPDATEDATE",
        "HIST_TYPE",
        "KTDB_X",
        "KTDB_Y",
        "경도",
        "위도",
    ]
    result = order.merge(selected[columns], on="NODE_ID", how="left")
    result["원본일치여부"] = result["KTDB_X"].notna().map({True: "일치", False: "미일치"})
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    link_columns = [
        "구간번호",
        "출발정류장",
        "도착정류장",
        "PATH_ORDER",
        "LINK_ID",
        "PATH_FROM_NODE",
        "PATH_TO_NODE",
        "F_NODE",
        "T_NODE",
        "LENGTH",
        "ROAD_NAME",
        "ROAD_TYPE",
        "ROAD_USE",
        "ROAD_RANK",
        "LANES",
        "MAX_SPD",
        "경로유형",
    ]
    link_result = links[link_columns].copy()
    link_result.insert(0, "전체경로순번", range(1, len(link_result) + 1))
    link_result.to_csv(LINK_OUTPUT, index=False, encoding="utf-8-sig")
    print(f"output={OUTPUT.resolve()}")
    print(f"rows={len(result)} matched={(result['원본일치여부'] == '일치').sum()}")
    print(f"link_output={LINK_OUTPUT.resolve()}")
    print(f"link_rows={len(link_result)} unique_links={link_result['LINK_ID'].nunique()}")


if __name__ == "__main__":
    main()
