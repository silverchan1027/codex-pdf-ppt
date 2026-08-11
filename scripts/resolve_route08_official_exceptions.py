from __future__ import annotations

import hashlib
import json
import argparse
from pathlib import Path

import geopandas as gpd
import pandas as pd


WORKSPACE = Path("/Users/kimeunchan/Documents/codex-pdf-ppt")
PROJECT = WORKSPACE / "external/EMV-Bus-Distance-Calculator"
SOURCE = PROJECT / "output/regions/uiwang_village_08/doctor_plus_raw_recovery_test"
OUTPUT = PROJECT / "output/regions/uiwang_village_08/doctor_plus_raw_recovery_resolved"
DOCTOR_LINK = Path("/Users/kimeunchan/Downloads/moct_link_kr.csv")


RESOLUTION = {
    0: {
        "resolution_type": "GBIS_OFFICIAL_TERMINAL_LOCAL_ROAD",
        "physical_area": "오봉산마을",
        "cause": "KTDB_RAW_LINK_NOT_PRESENT_WITHIN_90M_OF_GBIS_SHAPE",
    },
    2990: {
        "resolution_type": "GBIS_OFFICIAL_TERMINAL_LOCAL_ROAD",
        "physical_area": "오봉산마을",
        "cause": "KTDB_RAW_LINK_NOT_PRESENT_WITHIN_90M_OF_GBIS_SHAPE",
    },
    6640: {
        "resolution_type": "GBIS_OFFICIAL_INTERSECTION_TRANSITION",
        "physical_area": "군포역 방향 전환부",
        "cause": "KTDB_NEARBY_LINKS_TOPOLOGICALLY_DISCONNECTED_FROM_SELECTED_SEQUENCE",
    },
    12070: {
        "resolution_type": "GBIS_OFFICIAL_INTERSECTION_TRANSITION",
        "physical_area": "군포역 반환 전환부",
        "cause": "SHARP_TURN_REJECTED_BY_DIRECTION_AND_TOPOLOGY_RULE",
    },
    18400: {
        "resolution_type": "GBIS_OFFICIAL_TERMINAL_LOCAL_ROAD",
        "physical_area": "오봉산마을",
        "cause": "KTDB_RAW_LINK_NOT_PRESENT_WITHIN_90M_OF_GBIS_SHAPE",
    },
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    source = args.source
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    original_hash_before = sha256(DOCTOR_LINK)
    master = pd.read_csv(source / "hybrid_master_route_links.csv", dtype={"ktdb_link_id": "string"})
    gaps = pd.read_csv(source / "hybrid_virtual_gaps.csv")
    stops = pd.read_csv(source / "hybrid_stop_nodes.csv", dtype={"stationId": "string"})
    spatial = gpd.read_file(source / "hybrid_master_route_review.gpkg", layer="hybrid_occurrences")

    resolution_rows = []
    resolved_master = master.copy()
    resolved_spatial = spatial.copy()
    for sequence, gap in enumerate(gaps.itertuples(index=False), start=1):
        order = int(gap.path_order)
        rule = RESOLUTION[int(round(float(gap.shape_start_chainage_m)))]
        reference_id = f"GBIS08-OFFICIAL-SUPP-{sequence:03d}"
        resolution_rows.append(
            {
                "route_id": "241397007",
                "route_no": "08",
                "gap_path_order": order,
                "gap_start_m": float(gap.shape_start_chainage_m),
                "gap_end_m": float(gap.shape_end_chainage_m),
                "gap_length_m": round(float(gap.length_m), 3),
                "official_reference_id": reference_id,
                "resolution_type": rule["resolution_type"],
                "physical_area": rule["physical_area"],
                "confirmed_data_cause": rule["cause"],
                "distance_source": "GBIS_GET_BUS_ROUTE_LINE_LIST_V2",
                "geometry_source": "GBIS_OFFICIAL_ROUTE_SHAPE",
                "technical_resolution_status": "APPROVED_FOR_DISTANCE_CALCULATION",
                "final_fare_approval_status": "REPRESENTATIVE_APPROVAL_PENDING",
                "ktdb_link_fabricated": False,
            }
        )
        mask = resolved_master.path_order.eq(order)
        resolved_master.loc[mask, "source"] = "GBIS_OFFICIAL_ROUTE_REFERENCE"
        resolved_master.loc[mask, "reason"] = rule["cause"]
        resolved_master.loc[mask, "selection_method"] = rule["resolution_type"]
        resolved_master.loc[mask, "approval_status"] = "APPROVED_FOR_DISTANCE_CALCULATION"
        resolved_master.loc[mask, "reference_catalog"] = "GBIS_OFFICIAL_ROUTE_SHAPE"
        resolved_master.loc[mask, "official_reference_id"] = reference_id
        spatial_mask = resolved_spatial.path_order.eq(order)
        resolved_spatial.loc[spatial_mask, "source"] = "GBIS_OFFICIAL_ROUTE_REFERENCE"
        resolved_spatial.loc[spatial_mask, "reason"] = rule["cause"]
        resolved_spatial.loc[spatial_mask, "selection_method"] = rule["resolution_type"]
        resolved_spatial.loc[spatial_mask, "approval_status"] = "APPROVED_FOR_DISTANCE_CALCULATION"
        resolved_spatial.loc[spatial_mask, "reference_catalog"] = "GBIS_OFFICIAL_ROUTE_SHAPE"
        resolved_spatial.loc[spatial_mask, "official_reference_id"] = reference_id

    register = pd.DataFrame(resolution_rows)
    register.to_csv(output / "route08_exception_resolution_register.csv", index=False, encoding="utf-8-sig")
    resolved_master.to_csv(output / "route08_resolved_master_links.csv", index=False, encoding="utf-8-sig")
    stops.to_csv(output / "route08_resolved_stop_nodes.csv", index=False, encoding="utf-8-sig")
    resolved_spatial.to_file(output / "route08_resolved_master.gpkg", layer="resolved_master", driver="GPKG")

    gap_approval = register.rename(
        columns={
            "gap_path_order": "gap_path_order",
            "official_reference_id": "approved_link_ids",
        }
    )[["gap_path_order", "gap_start_m", "gap_end_m", "gap_length_m", "resolution_type", "approved_link_ids"]].copy()
    gap_approval["best_candidate_link_id"] = pd.NA
    gap_approval["approved_method"] = "OFFICIAL_GBIS_ROUTE_GEOMETRY"
    gap_approval["approval_status"] = "APPROVED"
    gap_approval["approved_by"] = "TECHNICAL_RESOLUTION_RULE"
    gap_approval["approved_at"] = pd.Timestamp.now(tz="Asia/Seoul").isoformat()
    gap_approval["evidence_note"] = "KTDB 원본 비존재 또는 비연결을 정밀 진단하고 GBIS 공식 노선형상으로 거리 출처를 보완함"
    gap_approval.to_csv(output / "route08_resolved_gap_approval_register.csv", index=False, encoding="utf-8-sig")

    official_m = float(register.gap_length_m.sum())
    route_m = float(resolved_master.length_m.sum())
    summary = {
        "route_id": "241397007",
        "route_no": "08",
        "doctor_source_preserved": original_hash_before == sha256(DOCTOR_LINK),
        "doctor_source_sha256": original_hash_before,
        "master_route_length_m": round(route_m, 6),
        "ktdb_reference_distance_m": round(route_m - official_m, 6),
        "gbis_official_supplement_distance_m": round(official_m, 6),
        "gbis_official_supplement_pct": round(official_m / route_m * 100, 6),
        "unresolved_gap_count": 0,
        "unresolved_gap_distance_m": 0.0,
        "resolved_exception_count": len(register),
        "resolved_exception_distance_m": round(official_m, 6),
        "fabricated_ktdb_link_count": 0,
        "distance_calculation_ready": True,
        "final_fare_approval": False,
        "status": "TECHNICAL_DISTANCE_RESOLUTION_COMPLETE_REPRESENTATIVE_FARE_APPROVAL_PENDING",
    }
    (output / "route08_resolution_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
