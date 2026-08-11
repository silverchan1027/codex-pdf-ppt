from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import font_manager


ROOT = Path(__file__).resolve().parents[1]
REPO = Path("/Users/kimeunchan/Desktop/Distance-Calculator/EMV-Bus-Distance-Calculator")
BASE = REPO / "output/regions/uiwang_village_08"
OUT = ROOT / "tmp/pdfs/route08_report/result_figures"
FONT = "/System/Library/Fonts/Supplemental/AppleGothic.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = "AppleGothic"
plt.rcParams["axes.unicode_minus"] = False


def load_layers():
    gpkg = BASE / "hybrid_master_full_shp/hybrid_master_route_review.gpkg"
    return {
        "route": gpd.read_file(gpkg, layer="official_shape"),
        "occurrences": gpd.read_file(gpkg, layer="hybrid_occurrences"),
        "gaps": gpd.read_file(gpkg, layer="virtual_gaps_review"),
        "stops": gpd.read_file(gpkg, layer="official_stops"),
    }


def route_overview(layers) -> Path:
    path = OUT / "route08_result_overview.png"
    fig, ax = plt.subplots(figsize=(10.6, 5.7), dpi=180)
    layers["occurrences"].plot(ax=ax, color="#2563EB", linewidth=3.0, label="KTDB 링크 참조 구간")
    layers["route"].plot(ax=ax, color="#64748B", linewidth=1.0, linestyle="--", label="GBIS 공식 운행선")
    layers["gaps"].plot(ax=ax, color="#DC2626", linewidth=6.0, label="공식 보완 대상 5개 구간")
    layers["stops"].plot(ax=ax, color="#0F172A", edgecolor="white", linewidth=0.35, markersize=12, label="정류장 56개")
    ax.set_title("의왕 마을버스 08번 전체 노선 결과", fontsize=17, color="#12304A", pad=12)
    ax.text(0.01, 0.01, "공식 운행선 18.445km · 정류장 56개 · 인접구간 55개", transform=ax.transAxes,
            fontsize=10.5, color="#334155", bbox=dict(facecolor="white", edgecolor="#CBD5E1", pad=5))
    ax.legend(loc="upper right", fontsize=9.5, frameon=True)
    ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def gap_montage(layers) -> Path:
    path = OUT / "route08_gap_montage.png"
    shp = REPO / "data/ktdb/[2026-07-01]NODELINKDATA/MOCT_LINK.shp"
    gaps = layers["gaps"].sort_values("path_order").reset_index(drop=True)
    fig, axes = plt.subplots(2, 3, figsize=(12.6, 7.3), dpi=180)
    axes = axes.ravel()
    for index, gap in gaps.iterrows():
        ax = axes[index]
        minx, miny, maxx, maxy = gap.geometry.buffer(190).bounds
        nearby = gpd.read_file(shp, bbox=(minx, miny, maxx, maxy))
        nearby.plot(ax=ax, color="#CBD5E1", linewidth=1.0)
        layers["route"].clip((minx, miny, maxx, maxy)).plot(ax=ax, color="#64748B", linewidth=2.0, linestyle="--")
        gpd.GeoSeries([gap.geometry], crs=gaps.crs).plot(ax=ax, color="#DC2626", linewidth=6.0)
        ax.set_title(
            f"공백 {index + 1} · {gap.length_m:.2f}m\n{int(gap.shape_start_chainage_m)}-{int(gap.shape_end_chainage_m)}m",
            fontsize=10.5, color="#12304A",
        )
        ax.set_xlim(minx, maxx)
        ax.set_ylim(miny, maxy)
        ax.set_axis_off()
    axes[-1].set_axis_off()
    axes[-1].text(
        0.05, 0.78, "표시 기준", fontsize=13, color="#12304A", weight="bold",
        transform=axes[-1].transAxes,
    )
    axes[-1].text(0.05, 0.59, "회색  KTDB 전체 SHP 링크", fontsize=10.5, transform=axes[-1].transAxes)
    axes[-1].text(0.05, 0.43, "점선  GBIS 공식 운행선", fontsize=10.5, transform=axes[-1].transAxes)
    axes[-1].text(0.05, 0.27, "빨강  공식 보완 대상 구간", fontsize=10.5, color="#DC2626", transform=axes[-1].transAxes)
    fig.suptitle("공식 보완 대상 5개 구간", fontsize=17, color="#12304A", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def evidence_table() -> Path:
    path = OUT / "route08_gap_data_evidence.png"
    plan = pd.read_csv(BASE / "gap_resolution/route08_gap_resolution_plan.csv")
    csv_links = pd.read_csv(
        "/Users/kimeunchan/Downloads/moct_link_kr.csv", encoding="cp949", low_memory=False,
        usecols=["LINK_ID", "LENGTH"], dtype={"LINK_ID": "string"},
    )
    candidates = pd.read_csv(
        BASE / "gap_resolution/route08_gap_link_candidates.csv",
        dtype={"candidate_link_id": "string"},
    )
    csv_ids = set(csv_links.LINK_ID)
    counts = []
    for gap_order, group in candidates.groupby("gap_path_order"):
        unique_ids = group.candidate_link_id.drop_duplicates()
        counts.append((gap_order, len(unique_ids), int(unique_ids.isin(csv_ids).sum())))
    count_map = {a: (b, c) for a, b, c in counts}
    reason_map = {
        "ROUTE_TERMINAL_BOUNDARY_REVIEW": "노선 시작·끝 경계",
        "MISSING_OR_OFF_NETWORK_LINK_REVIEW": "공식선-도로망 이격",
        "TOPOLOGY_BRIDGE_REVIEW": "방향 노드 연결 불일치",
    }
    rows = []
    for idx, row in plan.iterrows():
        total, in_csv = count_map[int(row.gap_path_order)]
        rows.append([
            str(idx + 1), f"{row.gap_start_m:.0f}-{row.gap_end_m:.0f}", f"{row.gap_length_m:.2f}",
            reason_map[row.resolution_type], f"{in_csv}/{total}", "수동검토",
        ])

    fig, ax = plt.subplots(figsize=(12.6, 4.4), dpi=180)
    ax.set_axis_off()
    ax.set_title("5개 구간의 원자료 확인 결과", fontsize=17, color="#12304A", pad=16)
    table = ax.table(
        cellText=rows,
        colLabels=["번호", "노선거리 위치(m)", "길이(m)", "현재 원인 분류", "후보 중 CSV 포함", "상태"],
        loc="upper center", cellLoc="center", colLoc="center",
        colWidths=[0.07, 0.19, 0.12, 0.27, 0.18, 0.14],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 1.65)
    for (r, c), cell in table.get_celld().items():
        cell.set_edgecolor("#CBD5E1")
        if r == 0:
            cell.set_facecolor("#12304A")
            cell.get_text().set_color("white")
        elif r % 2 == 0:
            cell.set_facecolor("#F8FAFC")
    ax.text(
        0.02, 0.06,
        "확인 요약: CSV 687,934개 / SHP 1,555,158개. SHP에만 있는 링크 867,224개. "
        "5개 공백 후보 32개 중 CSV 포함은 8개이며, SHP 32개에는 LENGTH가 모두 존재한다.",
        transform=ax.transAxes, fontsize=11, color="#B91C1C",
        bbox=dict(facecolor="#FFF1F2", edgecolor="#DC2626", pad=7),
    )
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    layers = load_layers()
    for path in (route_overview(layers), gap_montage(layers), evidence_table()):
        print(path)


if __name__ == "__main__":
    main()
