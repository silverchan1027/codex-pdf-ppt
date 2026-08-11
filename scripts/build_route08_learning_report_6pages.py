from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image as PdfImage
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from build_route08_implementation_report import (
    BASE,
    OUT,
    BLUE,
    NAVY,
    SLATE,
    draw_coverage_chart,
    p,
    styles,
    table,
)


REPORT_PDF = OUT / "route08_learning_report_7pages_2026-08-10.pdf"
TOTAL_PAGES = 7
RESULT_FIGURES = Path(__file__).resolve().parents[1] / "tmp/pdfs/route08_report/result_figures"


def page(canvas, document):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#CBD5E1"))
    canvas.line(15 * mm, 13 * mm, 195 * mm, 13 * mm)
    canvas.setFont("Korean", 8.2)
    canvas.setFillColor(SLATE)
    canvas.drawString(16 * mm, 8.8 * mm, "EMV Bus Distance Calculator · 의왕 마을버스 08번")
    canvas.drawCentredString(105 * mm, 8.8 * mm, "검토용 · v1.0 · 2026-08-10")
    canvas.drawRightString(194 * mm, 8.8 * mm, f"{document.page} / {TOTAL_PAGES}")
    canvas.restoreState()


def section(number: str, title: str, s) -> Paragraph:
    return p(f"{number}. {title}", s["h1"])


def tighten(t):
    t.setStyle(TableStyle([
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    s = styles()
    s["body"].fontSize = 11.4
    s["body"].leading = 17.7
    s["small"].fontSize = 9.9
    s["small"].leading = 14.4
    s["tiny"].fontSize = 9.1
    s["tiny"].leading = 12.8
    s["h1"].fontSize = 18.5
    s["h1"].leading = 25
    s["h2"].fontSize = 13.2
    s["h2"].leading = 18
    s["callout"].fontSize = 10.9
    s["callout"].leading = 16.6
    s["danger"].fontSize = 10.7
    s["danger"].leading = 16.3
    label = ParagraphStyle(
        "label", fontName="Korean", fontSize=9.2, leading=12.5,
        textColor=BLUE, spaceAfter=2, wordWrap="CJK",
    )
    lead = ParagraphStyle(
        "lead", fontName="Korean", fontSize=12.3, leading=19,
        textColor=NAVY, spaceAfter=9, wordWrap="CJK",
    )
    reference = ParagraphStyle(
        "reference", fontName="Korean", fontSize=8.9, leading=12.7,
        textColor=SLATE, wordWrap="CJK",
    )

    priority = json.loads((BASE / "priority_master" / "priority_master_summary.json").read_text(encoding="utf-8"))
    directional = json.loads((BASE / "directional_stop_match" / "directional_stop_match_summary.json").read_text(encoding="utf-8"))
    modules = pd.read_csv(BASE / "data_contracts" / "module_domain_io_matrix.csv").fillna("-")
    schema = pd.read_csv(BASE / "data_contracts" / "table_pk_fk_dictionary.csv").fillna("-")
    coverage_image = draw_coverage_chart(priority)

    doc = SimpleDocTemplate(
        str(REPORT_PDF), pagesize=A4,
        leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=13 * mm, bottomMargin=17 * mm,
        title="의왕 마을버스 08번 운행거리 산정 체계 구축 및 검증 보고서",
        author="김은찬",
        subject="정류장과 도로 링크를 이용한 실제 버스 운행거리 산정 구조 및 검증 현황",
    )
    story = []

    # Cover / 7
    cover_image = RESULT_FIGURES / "route08_result_overview.png"
    story.extend([
        Spacer(1, 13 * mm),
        p("의왕 마을버스 08번", s["subtitle"]),
        Spacer(1, 5 * mm),
        p("운행거리 산정 체계<br/>구축 및 검증 보고서", s["title"]),
        p("정류장·노드·링크·부분거리·검증근거·승인 절차", s["subtitle"]),
        Spacer(1, 9 * mm),
        PdfImage(str(cover_image), width=150 * mm, height=81 * mm),
        Spacer(1, 7 * mm),
        table([
            ["구분", "내용", "구분", "내용"],
            ["프로젝트", "EMV Bus Distance Calculator", "대상 노선", "의왕 마을버스 08번"],
            ["노선 ID", "241397007", "정류장", "56개"],
            ["작성자", "김은찬", "작성일", "2026-08-10"],
            ["문서 상태", "검토용 v1.1", "요금 적용", "미승인(fare_ready = false)"],
        ], [27*mm, 57*mm, 27*mm, 57*mm], s["small"]),
        p("본 보고서는 실제 08번 노선을 대상으로 버스 운행거리 산정 구조, KTDB 원자료 비교, 자동연결 미확정 구간과 다음 검증 절차를 설명한다.", s["callout"]),
    ])
    story.append(PageBreak())

    # 1 / 7 — 문서 개요와 판단
    story.extend([
        section("1", "연구 목적과 현재 판단", s),
        table([
            ["문서 항목", "내용", "문서 항목", "내용"],
            ["작성자", "김은찬", "버전·기준일", "v1.0 · 2026-08-10"],
            ["대상 노선", "의왕 마을버스 08번", "노선 ID", "241397007"],
            ["문서 상태", "검토용", "최종 승인", "미승인"],
            ["검토 대상", "거리 산정 구조·근거·예외", "요금 적용", "fare_ready = false"],
        ], [28*mm, 56*mm, 28*mm, 56*mm], s["small"]),
        p("본 실습의 목적은 두 정류장의 직선거리가 아니라, 버스가 실제로 지나간 도로의 길이를 정류장 순서대로 계산하는 방법을 이해하고 구현하는 데 있다. 시험 대상은 의왕 마을버스 08번 전체 노선이다.", lead),
        table([
            ["확인 항목", "현재 상태", "해설"],
            ["공식 운행순서", "확보", "버스가 어느 정류장을 어떤 순서로 지나는지 정하였다."],
            ["거리 계산 구조", "구현", "GPS·도로 링크·부분길이를 연결하여 계산할 수 있다."],
            ["증거 CSV·DB 구조", "구현", "결과가 어디서 왔는지 다시 확인할 수 있다."],
            ["구간별 직접 검증", "진행 중", "모든 도로 조각이 아직 확정된 것은 아니다."],
            ["요금 적용", "미승인", "현재 거리는 연구용이며 실제 요금 확정값이 아니다."],
        ], [39*mm, 30*mm, 99*mm], s["small"]),
        p("종합 판단", s["h2"]),
        p("계산의 뼈대와 검증자료는 만들어졌다. 그러나 정류장 방향 링크 45개와 도로망 공백 5개에 대한 사람의 확인이 남아 있다. 따라서 현재 성과는 ‘실제 한 노선에서 작동하는 검토용 파일럿’이며, 전국 확대 또는 요금 적용을 승인할 단계는 아니다.", s["danger"]),
    ])
    story.append(PageBreak())

    # 2 / 7 — 거리 산정 원리
    story.extend([
        section("2", "버스 운행거리 산정 원리", s),
        p("버스 운행거리는 지도 위 두 점을 곧게 이은 거리가 아니라, 실제 운행선에 따라 사용한 도로 구간을 순서대로 합산한 값이다. 본 실습에서는 정류장, 노드, 링크, 공식 운행선의 관계를 다음과 같이 정리하였다.", s["body"]),
        table([
            ["용어", "정의", "거리 산정에서의 역할"],
            ["정류장", "사람이 타고 내리는 위치", "GPS 위치와 노선 내 순서를 제공한다."],
            ["노드(Node)", "교차로 또는 도로의 시작·끝점", "NODE_ID로 길의 연결점을 구분한다."],
            ["링크(Link)", "두 노드를 잇는 도로 한 조각", "LINK_ID와 F_NODE→T_NODE로 길과 방향을 표현한다."],
            ["공식 운행선", "GBIS가 제공한 순서 있는 버스 선", "버스가 지나갈 큰 흐름을 먼저 고정한다."],
        ], [27*mm, 60*mm, 81*mm], s["small"]),
        p("좌표계 변환의 필요성", s["h2"]),
        p("EPSG:4326은 휴대전화 지도처럼 위도·경도로 위치를 기록한다. EPSG:5186은 우리나라 중부 지역을 평면 미터 단위로 다루는 좌표계이다. 정류장과 도로 사이 거리, 링크 안에서 이동한 길이를 미터로 계산하기 위해 4326 좌표를 5186으로 변환하였다. 200개 표본의 왕복 변환 검증에서는 오차가 사실상 0m였다.", s["callout"]),
        p("링크 부분거리 산정", s["h2"]),
        p("길이 100m인 링크에서 버스가 20m 지점으로 들어가 70m 지점에서 나왔다면 사용거리는 50m이다. 이를 ‘진입·이탈 offset 부분거리’라고 이해하였다. 링크 100m 전체를 더하면 같은 길이 중복되거나 노선이 실제보다 길어진다.", s["body"]),
        p("다익스트라 최단경로를 주 방식으로 사용하지 않은 이유", s["h2"]),
        p("다익스트라는 두 점 사이의 가장 짧은 길을 찾는 방법이다. 그러나 버스는 최단길이 아니라 정해진 노선을 달린다. 따라서 공식 운행선을 먼저 고정하고, 그 주변 도로 링크를 순서대로 연결하였다. 짧은 연결 공백에서만 제한된 보조 탐색을 사용할 수 있다.", s["body"]),
        p("검증 없이 링크 전체 LENGTH와 임시거리를 합친 11.79km 결과는 실제 노선 원리를 충족하지 않아 현재 산정 방식에 적용하지 않았다.", s["danger"]),
    ])
    story.append(PageBreak())

    # 3 / 7 — 데이터와 처리
    story.extend([
        section("3", "자료가 거리 결과로 바뀌는 과정", s),
        p("원본 CSV와 API 자료는 하나의 파일로 무리하게 합치지 않았다. 각 원본과 기준일을 보존하고, route_id·stop_id·node_id·link_id·dataset_version_id를 연결키로 사용하였다. PK는 각 행을 식별하는 고유키이며, FK는 관련 테이블의 고유키를 참조하는 연결키이다.", s["body"]),
        table([
            ["단계", "수행 내용", "검토 가능한 결과"],
            ["1. 공식자료 고정", "노선 ID, 정류장 56개 순서, 형상점 492개 저장", "route/stop/shape JSON"],
            ["2. 좌표 통일", "정류장 GPS 4326을 미터 좌표 5186으로 변환", "정규화 좌표"],
            ["3. 방향 링크 매칭", "거리·운행방향·F_NODE→T_NODE를 함께 평가", "stop_directional_link_matches.csv"],
            ["4. 링크 순서 구성", "공식 운행선을 따라 링크가 나타난 순서 고정", "priority_ktdb_link_occurrences.csv"],
            ["5. 부분거리 계산", "진입·이탈 offset 사이의 사용거리만 배분", "priority_interval_ledger.csv"],
            ["6. 구간·OD 계산", "55개 인접구간과 1,540개 정류장 쌍 누적", "leg ledger / OD matrix"],
            ["7. 승인 후 요금", "예외·구간 승인 데이터만 기존 요금표에 전달", "approval → fare_result"],
        ], [26*mm, 84*mm, 58*mm], s["small"]),
        p("모듈·도메인·입출력 추적표", s["h2"]),
        tighten(table(
            [["모듈", "담당 도메인", "입력 → 처리 → 출력"]] + [
                [Path(r.module).stem.replace("build_", ""), r.owned_domain,
                 f"{r.input_data} → {r.processing} → {r.output_domain_csv}"]
                for r in modules.itertuples(index=False)
            ],
            [37*mm, 29*mm, 102*mm], s["tiny"], font_size=9.1,
        )),
    ])
    story.append(PageBreak())

    # 4 / 7 — 실험 결과
    story.extend([
        section("4", "실제 08번 노선 시험 결과", s),
        PdfImage(str(coverage_image), width=158 * mm, height=68.5 * mm),
        table([
            ["검증 지표", "결과", "정확한 해석"],
            ["공식 노선형상 거리", "18,445.23m", "전체 운행선의 비교 기준"],
            ["안전 혼합 시험거리", "18,200.66m", "검증 KTDB 부분길이 + 공식형상 임시 대체"],
            ["전체 합계 차이", "-244.57m / 1.33%", "합계 비교값이며 ‘정확도 98.67%’가 아님"],
            ["제공받은 KTDB 링크 존재 범위", f"{priority['ktdb_csv_coverage_pct']:.2f}%", "링크가 발견된 범위이지 거리 확정률이 아님"],
            ["SHP에서만 발견된 후보", f"{priority['shp_discovery_coverage_pct']:.2f}%", "제공받은 링크 CSV에 없어 수동검토"],
            ["KTDB 링크 없음", f"{priority['gbis_exception_pct']:.2f}% / {priority['gbis_exception_m']:.2f}m", "공식 운행선으로 임시 보완"],
            ["엄격한 부분길이 검증 통과", f"{priority['verified_ktdb_accepted_shape_coverage_pct']:.2f}%", "현재 직접 적용 가능한 후보 범위"],
        ], [50*mm, 39*mm, 79*mm], s["small"]),
        p("정류장 링크 판정", s["h2"]),
        table([
            ["등급", "수", "의미"],
            ["A", directional["grade_a"], "거리·방향 기준을 만족한 자동제안이며 최종승인은 아니다."],
            ["B_REVIEW", directional["grade_b_review"], "지도에서 진행차선과 정류장 위치를 확인해야 한다."],
            ["C", directional["grade_c"], "링크 없음·반대방향·거리초과 등으로 확정하지 않았다."],
        ], [28*mm, 22*mm, 118*mm], s["small"]),
        p("55개 인접구간 거리는 모두 양수였고 최대 절대차는 약 25.46m였다. 다만 상대오차 10%를 넘는 구간 1개는 별도 확인이 필요하다. 전체 합계가 가깝더라도 각 구간의 근거가 확인되어야 요금에 사용할 수 있다.", s["danger"]),
    ])
    story.append(PageBreak())

    # 5 / 7 — 원자료 재검증과 보완 계획
    story.extend([
        section("5", "5개 구간의 원자료 재검증과 보완 계획", s),
        p("‘KTDB에 도로는 있는데 CSV 또는 엑셀 처리 때문에 빠진 것이 아닌가’라는 가설을 확인하기 위해 제공받은 링크 CSV와 2026-07-01 KTDB SHP 전체를 다시 비교하였다.", s["body"]),
        tighten(table([
            ["재검증 항목", "확인 결과", "객관적 판단"],
            ["제공받은 링크 CSV", "687,934개, LENGTH 결측 0건", "엑셀이 거리 숫자를 읽지 못한 문제는 아님"],
            ["KTDB 전체 SHP", "1,555,158개, LENGTH 결측 0건", "SHP에 CSV보다 867,224개 링크가 더 있음"],
            ["5개 구간 후보", "고유 후보 32개 중 CSV 포함 8개", "SHP에는 32개 모두와 LENGTH가 존재"],
            ["거리열 매핑 검증", "보충 링크 416개: SHP LENGTH 416개 → 현 코드 LENGTH_SOURCE_M 0개", "거리 근거열 매핑 누락을 실행값으로 확정"],
            ["매핑 보정 재시험", "LENGTH_SOURCE_M 416개를 채워도 5곳·275.23m로 동일", "거리열 누락은 5개 자동연결 실패의 직접 원인이 아님"],
            ["5곳 직접 원인", "100m 이내 후보 부재 3곳, 방향 노드 단절 2곳", "공식선 이격과 F_NODE/T_NODE 연결조건을 별도 검증해야 함"],
        ], [43*mm, 56*mm, 69*mm], s["tiny"])),
        p("검증 결과의 해석", s["h2"]),
        p("KTDB SHP에는 도로 형상과 LENGTH 값이 존재하며, SHP 보충 링크의 거리열 매핑 누락도 실행값으로 확인하였다. 다만 해당 값을 보정한 재시험에서도 5개 미확정 구간은 동일하게 남았다. 따라서 거리 근거열 누락과 노선 자동연결 실패는 서로 다른 문제이며, 5개 구간은 거리·방향·노드 연결조건을 별도로 검토해야 한다.", s["callout"]),
        p("보완 순서", s["h2"]),
        tighten(table([
            ["순서", "수정·검증 내용", "완료 기준"],
            ["1", "SHP LENGTH → LENGTH_SOURCE_M 정규화", "거리 검증·요금 근거열 결측 0건(공백 해결과 별도)"],
            ["2", "CSV와 SHP의 기준일·HIST_TYPE·LINK_ID 차이를 버전표에 기록", "각 링크의 채택/제외 사유 추적"],
            ["3", "5곳에서 앞뒤 F_NODE/T_NODE, 방향, offset을 다시 연결", "임의 우회 없이 연결근거 확보"],
            ["4", "공식선과 도로망이 100m 이상 떨어진 3곳은 회차·차고지·형상 오류 확인", "현장 또는 공식자료 증거 승인"],
            ["5", "55개 구간 재계산 후 직접 검증률과 거리차 재측정", "직접 검증률 80% 이상"],
        ], [16*mm, 101*mm, 51*mm], s["tiny"])),
        p("승인 기준", s["h2"]),
        p("거리열 정규화는 반드시 수정하되, 5곳은 공식선 이격과 방향 노드 연결을 별도로 해결한다. 정류장 56개 방향 승인·직접 검증률 80%·의왕 2개 노선 재현을 통과한 데이터 버전만 요금표에 전달하며, 그 전까지 fare_ready = false를 유지한다.", s["danger"]),
        p("핵심 데이터 관계: bus_route → route_stop → stop_link_match → road_link(F_NODE/T_NODE) → route_path_link → route_leg_distance → fare_result", s["body"]),
    ])
    story.append(PageBreak())

    # 6 / 7 — 실제 결과 화면
    overview = RESULT_FIGURES / "route08_result_overview.png"
    gap_montage = RESULT_FIGURES / "route08_gap_montage.png"
    story.extend([
        section("6", "실험 결과 화면 및 확인자료", s),
        p("아래 그림은 HTML 검토지도와 CSV/GPKG에 사용한 동일한 결과 데이터를 정적 그림으로 표현한 것이다.", s["body"]),
        PdfImage(str(overview), width=168 * mm, height=90.6 * mm),
        Spacer(1, 2 * mm),
        PdfImage(str(gap_montage), width=168 * mm, height=97.3 * mm),
        p("검증 결론: 거리열 매핑 누락은 확정되었지만 이를 보정해도 5곳·275.23m는 변하지 않았다. 5곳의 직접 원인은 100m 이내 후보 부재 3곳과 방향 노드 연결 단절 2곳이다.", s["danger"]),
    ])

    doc.build(story, onFirstPage=page, onLaterPages=page)
    print(REPORT_PDF)


if __name__ == "__main__":
    build()
