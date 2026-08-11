from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import geopandas as gpd
import pandas as pd


LINK_COLUMNS = [
    "LINK_ID",
    "F_NODE",
    "T_NODE",
    "LANES",
    "ROAD_RANK",
    "ROAD_TYPE",
    "ROAD_NO",
    "ROAD_NAME",
    "ROAD_USE",
    "MULTI_LINK",
    "CONNECT",
    "MAX_SPD",
    "REST_VEH",
    "REST_W",
    "REST_H",
    "C-ITS",
    "LENGTH",
    "UPDATEDATE",
    "REMARK",
    "HIST_TYPE",
    "HISTREMARK",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_ids(path: Path, column: str, encoding: str = "cp949") -> set[str]:
    values: set[str] = set()
    for chunk in pd.read_csv(
        path,
        usecols=[column],
        dtype={column: "string"},
        encoding=encoding,
        chunksize=200_000,
        low_memory=False,
    ):
        values.update(chunk[column].dropna().astype(str))
    return values


def selected_link_ids(audit_path: Path) -> set[str]:
    audit = pd.read_csv(audit_path, dtype={"ktdb_link_id": "string"})
    result: set[str] = set()
    for value in audit["ktdb_link_id"].dropna():
        result.update(item for item in str(value).split("|") if item)
    return result


def normalize_string_ids(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    for column in ("LINK_ID", "F_NODE", "T_NODE"):
        result[column] = result[column].astype("string")
    return result


def append_recovered_rows(
    doctor_link_csv: Path,
    output_csv: Path,
    recovered: gpd.GeoDataFrame,
) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(doctor_link_csv, output_csv)
    with output_csv.open("rb+") as stream:
        stream.seek(0, 2)
        if stream.tell() and stream.read(0) == b"":
            stream.seek(-1, 2)
            if stream.read(1) not in {b"\n", b"\r"}:
                stream.write(b"\n")
    recovered[LINK_COLUMNS].to_csv(
        output_csv,
        mode="a",
        header=False,
        index=False,
        encoding="cp949",
        errors="replace",
        lineterminator="\n",
    )


def build_route_road_gpkg(
    doctor_road_gpkg: Path,
    full_corridor_gpkg: Path,
    recovery_ids: set[str],
    output_gpkg: Path,
) -> tuple[int, int]:
    corridor = gpd.read_file(full_corridor_gpkg, layer="links")
    bounds = tuple(float(value) for value in corridor.total_bounds)
    doctor = gpd.read_file(doctor_road_gpkg, layer="links", bbox=bounds)
    doctor = normalize_string_ids(doctor)
    recovered = normalize_string_ids(corridor[corridor["LINK_ID"].isin(recovery_ids)].copy())
    recovered = recovered.to_crs(doctor.crs)
    missing = sorted(recovery_ids - set(recovered["LINK_ID"]))
    if missing:
        raise ValueError(f"회랑 GPKG에서 복구 링크를 찾지 못했습니다: {missing[:10]}")

    for column in doctor.columns:
        if column not in recovered.columns:
            recovered[column] = pd.NA
    recovered = recovered[doctor.columns]
    combined = pd.concat([doctor, recovered], ignore_index=True)
    combined = gpd.GeoDataFrame(combined, geometry="geometry", crs=doctor.crs)
    combined = combined.drop_duplicates("LINK_ID", keep="first").reset_index(drop=True)
    output_gpkg.parent.mkdir(parents=True, exist_ok=True)
    if output_gpkg.exists():
        output_gpkg.unlink()
    combined.to_file(output_gpkg, layer="links", driver="GPKG", engine="pyogrio")
    return len(doctor), len(combined)


def write_test_stops(source: Path, output: Path) -> int:
    stops = pd.read_csv(source, encoding="utf-8-sig", dtype="string")
    if {"stationSeq", "stationId", "stationName", "x", "y"}.issubset(stops.columns):
        result = stops[["stationSeq", "stationId", "stationName", "x", "y"]].copy()
    elif {"stop_order", "ars_id", "stop_name", "longitude", "latitude"}.issubset(stops.columns):
        result = pd.DataFrame(
            {
                "stationSeq": stops["stop_order"],
                "stationId": stops["ars_id"],
                "stationName": stops["stop_name"],
                "x": stops["longitude"],
                "y": stops["latitude"],
            }
        )
    else:
        raise ValueError("정류장 입력에 stationSeq/stationId/x/y 또는 대응 원본 열이 없습니다.")
    result["stationSeq"] = pd.to_numeric(result["stationSeq"], errors="raise").astype(int)
    result["stationId"] = result["stationId"].astype("string")
    result["stationName"] = result["stationName"].astype("string")
    result["x"] = pd.to_numeric(result["x"], errors="raise")
    result["y"] = pd.to_numeric(result["y"], errors="raise")
    result = result.sort_values("stationSeq")
    output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output, index=False, encoding="utf-8-sig")
    return len(result)


def build(args: argparse.Namespace) -> dict[str, object]:
    original_hash_before = sha256(args.doctor_link_csv)
    doctor_ids = read_ids(args.doctor_link_csv, "LINK_ID")
    node_ids = read_ids(args.doctor_node_csv, "NODE_ID")
    selected_ids = selected_link_ids(args.full_shp_interval_audit)
    recovery_ids = selected_ids - doctor_ids
    if not recovery_ids:
        raise ValueError("복구할 링크가 없습니다.")

    corridor = gpd.read_file(args.full_corridor_gpkg, layer="links")
    raw = gpd.read_file(
        args.raw_link_shp,
        bbox=tuple(float(value) for value in corridor.total_bounds),
        columns=LINK_COLUMNS,
    )
    raw = normalize_string_ids(raw)
    recovered = raw[raw["LINK_ID"].isin(recovery_ids)].copy()
    recovered = recovered.drop_duplicates("LINK_ID").sort_values("LINK_ID").reset_index(drop=True)
    missing_from_raw = sorted(recovery_ids - set(recovered["LINK_ID"]))
    if missing_from_raw:
        raise ValueError(f"원본 SHP에서 복구 링크가 누락됐습니다: {missing_from_raw[:10]}")

    fk_missing = sorted(
        (set(recovered["F_NODE"].astype(str)) | set(recovered["T_NODE"].astype(str))) - node_ids
    )
    if fk_missing:
        raise ValueError(f"복구 링크의 노드 FK가 박사님 노드 CSV에 없습니다: {fk_missing[:10]}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    recovered.drop(columns="geometry").to_csv(
        args.output_dir / "route08_recovered_links.csv",
        index=False,
        encoding="utf-8-sig",
    )
    recovered.to_file(
        args.output_dir / "route08_recovered_links.gpkg",
        layer="recovered_links",
        driver="GPKG",
        engine="pyogrio",
    )
    supplemented_csv = args.output_dir / "moct_link_kr_route08_supplemented.csv"
    append_recovered_rows(args.doctor_link_csv, supplemented_csv, recovered)
    supplemented_ids = read_ids(supplemented_csv, "LINK_ID")
    expected_rows = len(doctor_ids) + len(recovery_ids)
    if len(supplemented_ids) != expected_rows:
        raise ValueError(
            f"보완본 LINK_ID 검증 실패: expected={expected_rows}, actual={len(supplemented_ids)}"
        )

    doctor_route_links, supplemented_route_links = build_route_road_gpkg(
        args.doctor_road_gpkg,
        args.full_corridor_gpkg,
        recovery_ids,
        args.output_dir / "route08_doctor_plus_recovered.gpkg",
    )
    stop_count = write_test_stops(
        args.route_stops,
        args.output_dir / "route08_test_official_stops.csv",
    )
    original_hash_after = sha256(args.doctor_link_csv)
    if original_hash_after != original_hash_before:
        raise ValueError("박사님 원본 링크 CSV 해시가 변경되었습니다.")

    priority_ids = {"2250085300", "2250031307", "2250085202", "2260050900", "2260050901"}
    manifest: dict[str, object] = {
        "route_id": "241397007",
        "route_no": "08",
        "doctor_source_preserved": True,
        "doctor_link_csv": str(args.doctor_link_csv),
        "doctor_link_sha256_before": original_hash_before,
        "doctor_link_sha256_after": original_hash_after,
        "doctor_unique_link_ids": len(doctor_ids),
        "full_shp_selected_unique_link_ids": len(selected_ids),
        "recovered_unique_link_ids": len(recovery_ids),
        "supplemented_unique_link_ids": len(supplemented_ids),
        "node_fk_missing": 0,
        "route_test_stop_count": stop_count,
        "doctor_route_corridor_links": doctor_route_links,
        "supplemented_route_corridor_links": supplemented_route_links,
        "priority_link_presence": {
            link_id: {
                "in_doctor_csv": link_id in doctor_ids,
                "in_recovered_set": link_id in recovery_ids,
                "in_supplemented_csv": link_id in supplemented_ids,
            }
            for link_id in sorted(priority_ids)
        },
        "status": "SUPPLEMENT_BUILD_PASS_ROUTE_RETEST_REQUIRED",
    }
    (args.output_dir / "route08_recovery_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return manifest


def parse_args() -> argparse.Namespace:
    workspace = Path(__file__).resolve().parents[1]
    repo = workspace / "external/EMV-Bus-Distance-Calculator"
    parser = argparse.ArgumentParser(
        description="박사님 원본 CSV를 보존하고 08번 원본 SHP 복구 링크를 별도 보완본으로 생성합니다."
    )
    parser.add_argument("--doctor-link-csv", type=Path, default=Path("/Users/kimeunchan/Downloads/moct_link_kr.csv"))
    parser.add_argument("--doctor-node-csv", type=Path, default=Path("/Users/kimeunchan/Downloads/moct_node_5186_4326.csv"))
    parser.add_argument("--raw-link-shp", type=Path, default=repo / "data/ktdb/[2026-07-01]NODELINKDATA/MOCT_LINK.shp")
    parser.add_argument("--doctor-road-gpkg", type=Path, default=repo / "output/road_network/ktdb_road_network_full.gpkg")
    parser.add_argument("--full-corridor-gpkg", type=Path, default=workspace / "output/analysis/route08_full_shp_corridor.gpkg")
    parser.add_argument(
        "--full-shp-interval-audit",
        type=Path,
        default=repo / "output/uiwang_village_08_hybrid_master_full_shp/hybrid_interval_audit.csv",
    )
    parser.add_argument(
        "--route-stops",
        type=Path,
        default=repo / "output/uiwang_village_08_hybrid_master_full_shp/hybrid_stop_nodes.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=repo / "data/derived/route08_recovery",
    )
    return parser.parse_args()


if __name__ == "__main__":
    print(json.dumps(build(parse_args()), ensure_ascii=False, indent=2))
