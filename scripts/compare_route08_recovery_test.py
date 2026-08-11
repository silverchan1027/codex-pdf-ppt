from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


WORKSPACE = Path(__file__).resolve().parents[1]
REPO = WORKSPACE / "external/EMV-Bus-Distance-Calculator"
BASELINE = REPO / "output/uiwang_village_08_hybrid_master/hybrid_master_quality_summary.json"
FULL_SHP = REPO / "output/uiwang_village_08_hybrid_master_full_shp/hybrid_master_quality_summary.json"
TEST_DIR = REPO / "output/regions/uiwang_village_08/doctor_plus_raw_recovery_test"
RECOVERED = TEST_DIR / "hybrid_master_quality_summary.json"
GAP = TEST_DIR / "gap_resolution/route08_gap_resolution_summary.json"
LEDGER = TEST_DIR / "distance_ledger/route08_distance_ledger_summary.json"
MANIFEST = REPO / "data/derived/route08_recovery/route08_recovery_manifest.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    baseline = load(BASELINE)
    full_shp = load(FULL_SHP)
    recovered = load(RECOVERED)
    gap = load(GAP)
    ledger = load(LEDGER)
    manifest = load(MANIFEST)

    checks = {
        "doctor_source_preserved": bool(manifest["doctor_source_preserved"]),
        "doctor_hash_unchanged": manifest["doctor_link_sha256_before"] == manifest["doctor_link_sha256_after"],
        "recovered_links_added": int(manifest["recovered_unique_link_ids"]) > 0,
        "node_fk_complete": int(manifest["node_fk_missing"]) == 0,
        "full_shp_gap_result_reproduced": (
            int(recovered["virtual_gap_occurrences"]) == int(full_shp["virtual_gap_occurrences"])
            and abs(float(recovered["virtual_gap_total_m"]) - float(full_shp["virtual_gap_total_m"])) < 0.001
        ),
        "stop_chain_complete": int(recovered["official_stops"]) == 56 and int(recovered["positive_legs"]) == 55,
        "od_matrix_complete": int(ledger["od_pairs"]) == 1540 and bool(ledger["all_leg_distances_positive"]),
        "fare_gate_still_closed": not bool(recovered["fare_ready"]) and not bool(ledger["fare_production_approved"]),
    }
    if not all(checks.values()):
        failed = [name for name, passed in checks.items() if not passed]
        raise AssertionError(f"복구 보완본 검증 실패: {failed}")

    result = {
        "route_id": "241397007",
        "route_no": "08",
        "doctor_link_rows": int(manifest["doctor_unique_link_ids"]),
        "recovered_link_rows": int(manifest["recovered_unique_link_ids"]),
        "supplemented_link_rows": int(manifest["supplemented_unique_link_ids"]),
        "baseline_virtual_gap_count": int(baseline["virtual_gap_occurrences"]),
        "baseline_virtual_gap_m": float(baseline["virtual_gap_total_m"]),
        "recovered_virtual_gap_count": int(recovered["virtual_gap_occurrences"]),
        "recovered_virtual_gap_m": float(recovered["virtual_gap_total_m"]),
        "gap_count_reduction": int(baseline["virtual_gap_occurrences"]) - int(recovered["virtual_gap_occurrences"]),
        "gap_m_reduction": round(float(baseline["virtual_gap_total_m"]) - float(recovered["virtual_gap_total_m"]), 6),
        "gap_m_reduction_pct": round(
            (float(baseline["virtual_gap_total_m"]) - float(recovered["virtual_gap_total_m"]))
            / float(baseline["virtual_gap_total_m"])
            * 100,
            6,
        ),
        "remaining_gap_types": {
            "topology_bridge_review": int(gap["topology_bridge_review"]),
            "terminal_boundary_review": int(gap["terminal_boundary_review"]),
            "missing_or_off_network_review": int(gap["missing_or_off_network_review"]),
        },
        "stops": int(ledger["stops"]),
        "legs": int(ledger["legs"]),
        "od_pairs": int(ledger["od_pairs"]),
        "stop_to_stop_distance_m": float(ledger["total_stop_to_stop_distance_m"]),
        "unapproved_exception_m_within_stop_legs": float(ledger["unapproved_exception_m_within_stop_legs"]),
        "fare_ready": False,
        "decision": "RECOVERY_EFFECT_CONFIRMED_REMAINING_5_GAPS_REQUIRE_MANUAL_TOPOLOGY_OR_TERMINAL_APPROVAL",
        "checks": checks,
    }
    TEST_DIR.mkdir(parents=True, exist_ok=True)
    (TEST_DIR / "recovery_test_comparison.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    pd.DataFrame(
        [
            {
                "test_case": "doctor_normalized_only",
                "link_rows": int(manifest["doctor_unique_link_ids"]),
                "virtual_gap_count": int(baseline["virtual_gap_occurrences"]),
                "virtual_gap_m": float(baseline["virtual_gap_total_m"]),
                "fare_ready": bool(baseline["fare_ready"]),
            },
            {
                "test_case": "doctor_plus_raw_shp_recovery",
                "link_rows": int(manifest["supplemented_unique_link_ids"]),
                "virtual_gap_count": int(recovered["virtual_gap_occurrences"]),
                "virtual_gap_m": float(recovered["virtual_gap_total_m"]),
                "fare_ready": bool(recovered["fare_ready"]),
            },
        ]
    ).to_csv(TEST_DIR / "recovery_test_comparison.csv", index=False, encoding="utf-8-sig")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
