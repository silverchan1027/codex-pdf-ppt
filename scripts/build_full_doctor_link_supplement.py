from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import pyogrio


WORKSPACE = Path("/Users/kimeunchan/Documents/codex-pdf-ppt")
PROJECT = WORKSPACE / "external/EMV-Bus-Distance-Calculator"
DOCTOR = Path("/Users/kimeunchan/Downloads/moct_link_kr.csv")
DOCTOR_NODE = Path("/Users/kimeunchan/Downloads/moct_node_5186_4326.csv")
RAW = PROJECT / "data/ktdb/[2026-07-01]NODELINKDATA/MOCT_LINK.shp"
RAW_NODE = PROJECT / "data/ktdb/[2026-07-01]NODELINKDATA/MOCT_NODE.shp"
OUTPUT = PROJECT / "data/derived/full_doctor_link_supplement"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def clean_id(series: pd.Series) -> pd.Series:
    return series.astype("string").str.replace(r"\.0$", "", regex=True)


def normalized(series: pd.Series) -> pd.Series:
    return series.astype("string").fillna("").str.strip()


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    before = sha256(DOCTOR)
    doctor = pd.read_csv(DOCTOR, encoding="cp949", dtype="string")
    raw = pyogrio.read_dataframe(RAW, read_geometry=False)
    raw.columns = [str(column) for column in raw.columns]
    raw["LINK_ID"] = clean_id(raw["LINK_ID"])
    doctor["LINK_ID"] = clean_id(doctor["LINK_ID"])

    common_columns = [column for column in doctor.columns if column in raw.columns]
    if set(doctor.columns) != set(raw.columns):
        raise ValueError(
            f"컬럼 불일치 doctor_only={sorted(set(doctor.columns)-set(raw.columns))}, "
            f"raw_only={sorted(set(raw.columns)-set(doctor.columns))}"
        )
    raw = raw[doctor.columns].copy()
    doctor_ids = set(doctor.LINK_ID)
    raw_ids = set(raw.LINK_ID)
    doctor_not_in_raw = doctor_ids - raw_ids
    if doctor_not_in_raw:
        raise ValueError(f"박사님 CSV에만 존재하는 LINK_ID가 있습니다: {len(doctor_not_in_raw)}")

    audit_columns = ["F_NODE", "T_NODE", "ROAD_RANK", "ROAD_TYPE", "ROAD_NAME", "LENGTH", "UPDATEDATE", "HIST_TYPE"]
    shared_raw = raw[raw.LINK_ID.isin(doctor_ids)].set_index("LINK_ID")[audit_columns].sort_index()
    shared_doctor = doctor.set_index("LINK_ID")[audit_columns].sort_index()
    mismatch_by_column = {}
    for column in audit_columns:
        mismatch_by_column[column] = int(
            normalized(shared_raw[column]).ne(normalized(shared_doctor[column])).sum()
        )

    missing = raw[~raw.LINK_ID.isin(doctor_ids)].copy()
    supplemented = pd.concat([doctor, missing], ignore_index=True)
    if supplemented.LINK_ID.duplicated().any():
        raise ValueError("보완본에 LINK_ID 중복이 생겼습니다.")

    output_csv = OUTPUT / "moct_link_kr_full_supplemented.csv"
    missing_csv = OUTPUT / "moct_link_kr_missing_from_doctor.csv"
    supplemented.to_csv(output_csv, index=False, encoding="utf-8-sig")
    missing.to_csv(missing_csv, index=False, encoding="utf-8-sig")
    output_ids = set(supplemented.LINK_ID)

    node_before = sha256(DOCTOR_NODE)
    doctor_nodes = pd.read_csv(DOCTOR_NODE, encoding="cp949", dtype="string")
    raw_nodes = pyogrio.read_dataframe(RAW_NODE)
    raw_nodes["NODE_ID"] = clean_id(raw_nodes["NODE_ID"])
    raw_nodes_4326 = raw_nodes.to_crs(4326)
    raw_nodes["X_5186"] = raw_nodes.geometry.x
    raw_nodes["Y_5186"] = raw_nodes.geometry.y
    raw_nodes["X_4326"] = raw_nodes_4326.geometry.x
    raw_nodes["Y_4326"] = raw_nodes_4326.geometry.y
    raw_nodes = pd.DataFrame(raw_nodes.drop(columns="geometry"))[doctor_nodes.columns]
    doctor_nodes["NODE_ID"] = clean_id(doctor_nodes["NODE_ID"])
    doctor_node_ids = set(doctor_nodes.NODE_ID)
    raw_node_ids = set(raw_nodes.NODE_ID)
    missing_nodes = raw_nodes[~raw_nodes.NODE_ID.isin(doctor_node_ids)].copy()
    supplemented_nodes = pd.concat([doctor_nodes, missing_nodes], ignore_index=True)
    if supplemented_nodes.NODE_ID.duplicated().any():
        raise ValueError("노드 보완본에 NODE_ID 중복이 생겼습니다.")
    node_output_csv = OUTPUT / "moct_node_5186_4326_full_supplemented.csv"
    missing_node_csv = OUTPUT / "moct_node_missing_from_doctor.csv"
    supplemented_nodes.to_csv(node_output_csv, index=False, encoding="utf-8-sig")
    missing_nodes.to_csv(missing_node_csv, index=False, encoding="utf-8-sig")
    supplemented_node_ids = set(supplemented_nodes.NODE_ID)
    referenced_nodes = set(supplemented.F_NODE.dropna().astype("string")) | set(
        supplemented.T_NODE.dropna().astype("string")
    )
    manifest = {
        "doctor_source": str(DOCTOR),
        "doctor_source_sha256_before": before,
        "doctor_source_sha256_after": sha256(DOCTOR),
        "doctor_source_preserved": before == sha256(DOCTOR),
        "raw_source": str(RAW),
        "doctor_rows": len(doctor),
        "doctor_unique_link_ids": doctor.LINK_ID.nunique(),
        "raw_rows": len(raw),
        "raw_unique_link_ids": raw.LINK_ID.nunique(),
        "raw_duplicate_link_id_rows": int(raw.LINK_ID.duplicated().sum()),
        "missing_from_doctor_rows": len(missing),
        "supplemented_rows": len(supplemented),
        "supplemented_unique_link_ids": supplemented.LINK_ID.nunique(),
        "supplemented_duplicate_link_id_rows": int(supplemented.LINK_ID.duplicated().sum()),
        "raw_ids_missing_from_supplemented": len(raw_ids - output_ids),
        "supplemented_ids_not_in_raw": len(output_ids - raw_ids),
        "link_id_coverage_pct": round(len(output_ids & raw_ids) / len(raw_ids) * 100, 9),
        "shared_attribute_mismatch_by_column": mismatch_by_column,
        "column_count": len(common_columns),
        "output_csv": str(output_csv),
        "missing_rows_csv": str(missing_csv),
        "doctor_node_source": str(DOCTOR_NODE),
        "doctor_node_sha256_before": node_before,
        "doctor_node_sha256_after": sha256(DOCTOR_NODE),
        "doctor_node_source_preserved": node_before == sha256(DOCTOR_NODE),
        "doctor_node_rows": len(doctor_nodes),
        "raw_node_rows": len(raw_nodes),
        "raw_nodes_missing_from_doctor": len(missing_nodes),
        "supplemented_node_rows": len(supplemented_nodes),
        "supplemented_unique_node_ids": supplemented_nodes.NODE_ID.nunique(),
        "supplemented_duplicate_node_id_rows": int(supplemented_nodes.NODE_ID.duplicated().sum()),
        "link_referenced_nodes_missing_from_supplemented": len(referenced_nodes - supplemented_node_ids),
        "link_node_fk_coverage_pct": round(
            len(referenced_nodes & supplemented_node_ids) / len(referenced_nodes) * 100, 9
        ),
        "node_output_csv": str(node_output_csv),
        "missing_node_rows_csv": str(missing_node_csv),
        "status": "FULL_RAW_LINK_ID_COVERAGE_PASS",
    }
    (OUTPUT / "full_supplement_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
