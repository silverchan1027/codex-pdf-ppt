from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import Image as PdfImage
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, TableStyle

from build_route08_implementation_report import (
    BASE,
    OUT,
    draw_coverage_chart,
    draw_stop_map,
    p,
    page,
    styles,
    table,
)


REPORT_PDF = OUT / "route08_formal_technical_report_7pages_2026-08-08.pdf"


def section_title(number: str, title: str, s) -> Paragraph:
    return p(f"{number}. {title}", s["h1"])


def compact_schema_table(rows, widths, style):
    result = table(rows, widths, style, font_size=9.4)
    result.setStyle(TableStyle([
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))
    result.spaceAfter = 2 * mm
    return result


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    s = styles()
    final_danger = s["danger"].clone("final_danger")
    final_danger.fontSize = 10.8
    final_danger.leading = 16
    final_danger.borderPadding = 7
    priority = json.loads((BASE / "priority_master" / "priority_master_summary.json").read_text(encoding="utf-8"))
    directional = json.loads((BASE / "directional_stop_match" / "directional_stop_match_summary.json").read_text(encoding="utf-8"))
    modules = pd.read_csv(BASE / "data_contracts" / "module_domain_io_matrix.csv").fillna("-")
    schema = pd.read_csv(BASE / "data_contracts" / "table_pk_fk_dictionary.csv").fillna("-")
    regions = pd.read_csv(BASE / "data_contracts" / "regional_partition_plan.csv").fillna("-")
    coverage_image = draw_coverage_chart(priority)
    stop_matches = pd.read_csv(BASE / "directional_stop_match" / "stop_directional_link_matches.csv")
    stop_image = draw_stop_map(stop_matches)

    document = SimpleDocTemplate(
        str(REPORT_PDF), pagesize=A4,
        leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=14 * mm, bottomMargin=17 * mm,
        title="의왕 마을버스 08번 운행거리 산정 체계 구축 및 검증 보고서",
        author="EMV Bus Distance Calculator",
    )
    story = []

    # 1 / 7
    story.extend([
        Spacer(1, 17 * mm),
        p("의왕 마을버스 08번 운행거리 산정 체계<br/>구축 및 검증 보고서", s["title"]),
        p("정류장-도로 매칭, KTDB 링크 기반 거리 산정 및 데이터 구조 설계", s["subtitle"]),
        Spacer(1, 9 * mm),
        section_title("1", "연구 개요 및 종합 판단", s),
        p("본 연구는 실제 버스 운행순서를 기준으로 정류장 사이 도로 주행거리를 계산하고, 검증된 거리만 기존 요금표에 전달할 수 있는 데이터 구조를 설계하는 것을 목적으로 한다. 시험 대상은 경기도 의왕시 마을버스 08번이며, 임의의 3개 정류장 실험에서 실제 한 노선 전체 검증으로 범위를 확대하였다.", s["body"]),
        table([
            ["구분", "검증 대상", "현재 결과"],
            ["공식 노선", "GBIS 노선 ID 241397007", "실제 08번 운행선 적용"],
            ["정류장·구간", "형상점 492개, 정류장 56개, 인접구간 55개", "전체 노선 순서 생성"],
            ["공식 운행선 거리", "18,445.23m", "검증 기준거리"],
            ["안전 혼합 시험거리", "18,200.66m", "전체 합계 차이 1.33%"],
            ["최종 적용 상태", "요금 산정 승인 여부", "미승인(fare_ready = false)"],
        ], [36*mm, 59*mm, 73*mm], s["small"]),
        p("요약 및 종합 판단", s["h2"]),
        p("공식 노선·정류장·도로 링크를 연결하는 계산 구조와 재현 가능한 CSV/DB 구조는 구현되었다. 다만 정류장 진행방향 링크 검토와 5개 도로망 공백 승인이 남아 있으므로, 현재 결과는 요금 확정값이 아니라 승인 전 파일럿 결과로 관리한다.", s["danger"]),
    ])
    story.append(PageBreak())

    # 2 / 7
    story.extend([
        section_title("2", "거리 산정 기준 및 핵심 개념", s),
        p("버스 운행거리는 두 정류장의 직선거리나 제한 없는 최단경로가 아니다. 버스가 실제로 지나간 도로 중심선을 운행순서대로 연결한 거리이다. 본 연구에서 적용한 주요 개념은 다음과 같다.", s["body"]),
        table([
            ["개념", "정의", "거리 산정에서의 의미"],
            ["노드(Node)", "교차로 또는 도로의 시작·끝점", "NODE_ID로 식별"],
            ["링크(Link)", "두 노드를 연결하는 도로 조각", "LINK_ID, F_NODE, T_NODE, LENGTH로 구성"],
            ["진행방향", "F_NODE에서 T_NODE로 향하는 링크 방향", "맞은편 차선이나 반대방향 링크 선택 방지"],
            ["공식 운행선", "GBIS가 제공한 순서 있는 노선 형상", "다익스트라보다 먼저 고정하는 버스 운행 기준"],
            ["링크 offset", "링크 시작점부터 진입·이탈 위치까지의 거리", "링크 전체가 아닌 실제 사용 부분만 계산"],
        ], [34*mm, 59*mm, 75*mm], s["small"]),
        p("좌표계를 EPSG:4326에서 EPSG:5186으로 변환하는 이유", s["h2"]),
        p("정류장 GPS는 위도·경도 좌표인 EPSG:4326으로 제공된다. 이 좌표값을 그대로 빼면 미터 거리가 아니다. 정류장과 도로 중심선 사이 거리, 링크 진입·이탈 위치를 미터 단위로 계산하기 위해 KTDB 도로망과 동일한 EPSG:5186으로 변환하였다. 기존 200개 표본 검증에서 변환 오차는 사실상 0m였다.", s["callout"]),
        p("다익스트라와 본 연구 방식의 차이", s["h2"]),
        p("다익스트라는 두 점 사이의 최단길을 찾기 때문에 실제 버스가 다니지 않는 골목이나 우회로를 선택할 수 있다. 본 연구는 공식 버스 운행순서를 먼저 고정한 뒤 그 주변 KTDB 링크를 연결한다. 연결이 끊긴 짧은 구간에서만 보조 탐색을 사용한다.", s["body"]),
        p("부분거리 예시: 길이 100m인 링크에서 버스가 20m 지점에 진입하고 70m 지점에서 이탈하면 실제 사용거리는 50m이다. 링크 LENGTH 100m 전체를 더하지 않는다.", s["callout"]),
        p("검증 없이 링크 전체 LENGTH와 fallback을 합산한 11.79km 방식은 실제 노선거리와 맞지 않아 폐기하였다. 최종 시험거리는 검증을 통과한 KTDB 부분길이와 공식 노선형상 임시 대체거리를 합한 값이다.", s["body"]),
    ])
    story.append(PageBreak())

    # 3 / 7
    story.extend([
        section_title("3", "데이터 구성 및 처리 절차", s),
        p("원천자료는 물리적으로 하나의 CSV에 합치지 않는다. 각 자료의 원본과 기준일을 보존하고 route_id, stop_id, node_id, link_id, dataset_version_id를 연결키로 사용한다.", s["body"]),
        table([
            ["단계", "처리 내용", "주요 입력·출력"],
            ["1. 공식자료 고정", "노선 ID, 정류장 순서, 운행선 형상 저장", "GBIS JSON → route/stop/shape"],
            ["2. 좌표 정규화", "GPS 4326을 미터 좌표 5186으로 변환", "bus_stop → 정규화 좌표"],
            ["3. 방향 링크 매칭", "거리·운행방향·F_NODE→T_NODE를 함께 평가", "stop_directional_link_matches.csv"],
            ["4. 링크 순서 구성", "공식 운행선을 따라 링크 발생순서 고정", "priority_ktdb_link_occurrences.csv"],
            ["5. 부분거리 계산", "진입·이탈 offset 사이 KTDB LENGTH 배분", "priority_interval_ledger.csv"],
            ["6. 구간·OD 거리", "55개 인접구간과 1,540개 OD 누적거리 생성", "priority_stop_leg_source_ledger.csv"],
            ["7. 승인·요금 연결", "예외 승인 후 기존 요금표 규칙 적용", "approval → fare_result"],
        ], [21*mm, 79*mm, 68*mm], s["small"]),
        p("거리 자료 적용 우선순위", s["h2"]),
        table([
            ["순위", "거리 출처", "적용 원칙"],
            ["1", "제공받은 KTDB 링크 CSV/GPKG", "부분길이 검증을 통과한 구간만 직접 적용"],
            ["2", "SHP에서만 발견된 링크 후보", "제공받은 링크 CSV에 없으므로 수동검토"],
            ["3", "GBIS 공식 운행선", "도로 링크가 없을 때 임시 fallback으로 격리"],
        ], [20*mm, 59*mm, 89*mm], s["small"]),
        p("전국 자료는 전국 기준DB 1벌을 유지하고, 실행 시 시도→시군→노선 단위로 공간조회한다. 결과 폴더는 region_code/route_id/direction_code/dataset_version_id 기준으로 분리하여 다른 컴퓨터에서도 같은 버전을 재현한다.", s["callout"]),
    ])
    story.append(PageBreak())

    # 4 / 7
    story.extend([
        section_title("4", "실증 결과 및 정확도 검토", s),
        PdfImage(str(coverage_image), width=158 * mm, height=68.5 * mm),
        table([
            ["검증 지표", "결과", "판정 의미"],
            ["제공받은 KTDB 링크 존재 범위", f"{priority['ktdb_csv_coverage_pct']:.2f}%", "노선 주변에 링크 ID가 존재하는 1차 범위"],
            ["SHP에서만 발견된 후보", f"{priority['shp_discovery_coverage_pct']:.2f}%", "제공받은 링크 CSV에 없어 수동검토 필요"],
            ["KTDB 링크 없음", f"{priority['gbis_exception_pct']:.2f}% / {priority['gbis_exception_m']:.2f}m", "공식 운행선으로 임시 보완"],
            ["엄격한 부분길이 검증 통과", f"{priority['verified_ktdb_accepted_shape_coverage_pct']:.2f}%", "직접 KTDB 거리 적용 가능 후보"],
            ["공식-시험거리 차이", f"-244.57m / {priority['safe_applied_vs_official_error_pct']:.2f}%", "전체 합계 비교값이며 구간 정확도와 동일하지 않음"],
            ["55개 구간 품질", "모두 양수, 최대 절대차 25.46m", "10% 초과 구간 1개를 별도 검토"],
        ], [52*mm, 39*mm, 77*mm], s["small"]),
        p("정류장 진행방향 링크 검증", s["h2"]),
        table([
            ["등급", "정류장 수", "판정 기준 및 처리"],
            ["A", directional["grade_a"], "20m 이내·방향차 30° 이내·우선경로 링크: 자동제안"],
            ["B_REVIEW", directional["grade_b_review"], "60m 이내·방향차 60° 이내: 지도 수동확인"],
            ["C", directional["grade_c"], "링크 없음·반대방향·거리초과: 확정 금지"],
        ], [31*mm, 29*mm, 108*mm], s["small"]),
        p("A등급 11개도 자동제안이며 최종승인이 아니다. 전체 거리 차이 1.33%를 ‘정확도 98.67%’로 표현하지 않는다. 직접 검증 통과 범위는 38.60%이며, 나머지는 공식 노선형상 임시 대체거리 또는 수동검토 구간이다.", s["danger"]),
    ])
    story.append(PageBreak())

    # 5 / 7
    story.extend([
        section_title("5", "확인된 한계 및 보완 방안", s),
        p("현재 남은 문제는 오류를 숨기거나 임의 직선으로 확정하지 않고, 별도 예외와 승인대장으로 관리한다.", s["body"]),
        table([
            ["검토사항", "현재 확인 내용과 보완 방법"],
            ["1. 제공받은 링크 CSV에 없는 3개 도로구간", "총 255.23m를 공식 운행선 예외로 격리하였다. 최신 KTDB 배포본과 지자체 도로망을 대조한 뒤 출처·버전·승인자를 기록한다."],
            ["2. 링크 연결이 끊기는 2개 경계", "각 10m 경계에서 임의 최단우회를 금지한다. 앞뒤 링크 노드 연결과 진입·이탈 offset을 검증한다."],
            ["3. 부분길이 직접 검증률 38.60%", "링크 전체 LENGTH 합산 방식은 폐기하였다. 실제 사용 부분과 LENGTH_SOURCE_M 비례값을 구간별로 검증한다."],
            ["4. 정류장 방향 링크 45개 수동검토", "B 8개와 C 37개를 HTML 지도에서 맞은편 차선·회차·진입도로 기준으로 승인하거나 보완한다."],
            ["5. 전국 확장 시 데이터 버전 혼합", "API·CSV·SHP 기준일을 dataset_version_id로 고정하고 모든 결과에 region_code와 route_id를 함께 기록한다."],
        ], [54*mm, 114*mm], s["small"]),
        p("최종 승인 절차", s["h2"]),
        table([
            ["순서", "승인 항목", "통과 조건"],
            ["1", "정류장 방향 매칭", "56개 정류장의 선택 링크·방향·거리 근거 확인"],
            ["2", "5개 공백", "대체자료 또는 공식형상 예외 사용을 승인대장에 기록"],
            ["3", "55개 구간거리", "구간별 허용오차와 거리 출처 승인"],
            ["4", "요금 적용", "fare_ready = true인 데이터 버전만 기존 요금표에 전달"],
            ["5", "확대 검증", "직접 검증률 80% 이상 달성 후 의왕 다른 마을버스 2개에서 동일 절차 재현"],
        ], [18*mm, 57*mm, 93*mm], s["small"]),
    ])
    story.append(PageBreak())

    # 6 / 7
    story.extend([
        section_title("6", "구현 모듈 및 주요 산출물", s),
        p("각 모듈의 담당 도메인, 입력자료, 처리내용, 출력 CSV를 한 행으로 연결하였다. 이는 기존의 단순 모듈-책임 표를 대체한다.", s["body"]),
        table(
            [["모듈", "담당 도메인", "입력", "처리", "출력"]] + modules.values.tolist(),
            [41*mm, 26*mm, 33*mm, 40*mm, 40*mm], s["tiny"], font_size=9.4,
        ),
        p("주요 검증 산출물", s["h2"]),
        table([
            ["산출물", "설명"],
            ["stop_directional_link_matches.csv", "56개 정류장의 GPS, F_NODE/T_NODE 링크, 거리, 방향차, 승인등급"],
            ["priority_ktdb_link_occurrences.csv", "버스가 지나간 링크 122회 발생순서와 106개 고유 링크"],
            ["priority_stop_leg_source_ledger.csv", "55개 정류장 구간별 거리 출처·시험거리·누적거리"],
            ["priority_interval_ledger.csv", "10m 간격별 링크 offset, 검증거리, 채택·보류 사유"],
            ["module_domain_io_matrix.csv", "모듈별 도메인·입력·처리·출력 관계"],
            ["table_pk_fk_dictionary.csv", "노선·정류장·노드·링크·거리·요금 PK/FK 정의"],
        ], [63*mm, 105*mm], s["small"]),
    ])
    story.append(PageBreak())

    # 7 / 7
    compact_schema = []
    for row in schema.itertuples(index=False):
        relation = f"PK: {row.primary_key}"
        if str(row.foreign_keys) != "-":
            relation += f" / FK: {row.foreign_keys}"
        compact_schema.append([row.table_domain, relation, row.purpose])
    story.extend([
        section_title("7", "데이터 모델 및 단계별 확대 계획", s),
        p("PK는 각 행을 식별하는 고유키이며, FK는 다른 도메인의 PK를 가리키는 연결키이다. CSV 원본은 분리해 보관하되 다음 관계로 다시 연결할 수 있다.", s["body"]),
        compact_schema_table(
            [["도메인", "PK/FK 관계", "역할"]] + compact_schema,
            [34*mm, 82*mm, 52*mm], s["tiny"],
        ),
        p("핵심 연결 관계", s["h2"]),
        p("BUS_ROUTE → ROUTE_STOP → STOP_LINK_MATCH → ROAD_LINK(F_NODE/T_NODE) → ROUTE_PATH_LINK → ROUTE_LEG_DISTANCE → FARE_RESULT", s["callout"]),
        Spacer(1, 9 * mm),
        p("종합 결론: 산정 구조와 증거추적 체계는 구현되었다. 현재 직접 검증률 38.60%, 정류장 45개, 공백 5개로 fare_ready = false이다. 검증률 80%, 예외 승인, 의왕 2개 노선 재현 후 전국으로 확대한다.", final_danger),
    ])

    document.build(story, onFirstPage=page, onLaterPages=page)
    print(REPORT_PDF)


if __name__ == "__main__":
    build()
