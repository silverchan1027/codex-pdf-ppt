from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.platypus import Image as PdfImage
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from build_route08_implementation_report import (
    BASE,
    OUT,
    BLUE,
    NAVY,
    RED,
    SLATE,
    draw_coverage_chart,
    p,
    styles,
    table,
)


REPORT_PDF = OUT / "route08_krri_validation_report_v20_2026-08-11.pdf"
FIGURES = Path(__file__).resolve().parents[1] / "tmp/pdfs/route08_report/result_figures"
PUBLIC_MAP_FIGURES = Path(__file__).resolve().parents[1] / "tmp/pdfs/route08_v18_assets"
KRRI_LOGO = Path(__file__).resolve().parents[1] / "assets/report/krri_logo.png"
TOTAL_PAGES = 9


def page(canvas, document):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#CBD5E1"))
    canvas.line(15 * mm, 13 * mm, 195 * mm, 13 * mm)
    canvas.setFont("Korean", 8.5)
    canvas.setFillColor(SLATE)
    canvas.drawString(16 * mm, 8.8 * mm, "의왕 마을버스 08번")
    canvas.drawCentredString(105 * mm, 8.8 * mm, "운행거리 산정 검증 보고서 · v2.0 · 2026-08-11")
    canvas.drawRightString(194 * mm, 8.8 * mm, f"{document.page} / {TOTAL_PAGES}")
    canvas.restoreState()


def section(number: str, title: str, s) -> Paragraph:
    return p(f"{number}. {title}", s["h1"])


def compact(t: Table, padding: float = 4) -> Table:
    t.setStyle(TableStyle([
        ("TOPPADDING", (0, 0), (-1, -1), padding),
        ("BOTTOMPADDING", (0, 0), (-1, -1), padding),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def status_card(title: str, value: str, note: str, style) -> Table:
    card_title = ParagraphStyle(
        f"card-{title}", parent=style, fontSize=11.2, leading=15,
        textColor=BLUE, alignment=TA_CENTER, spaceAfter=3,
    )
    card_value = ParagraphStyle(
        f"card-value-{title}", parent=style, fontSize=18, leading=23,
        textColor=NAVY, alignment=TA_CENTER, spaceAfter=3,
    )
    card_note = ParagraphStyle(
        f"card-note-{title}", parent=style, fontSize=10.6, leading=15,
        textColor=SLATE, alignment=TA_CENTER,
    )
    result = Table([[p(title, card_title)], [p(value, card_value)], [p(note, card_note)]], colWidths=[55 * mm])
    result.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#CBD5E1")),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
    ]))
    return result


def distance_comparison_visual() -> Drawing:
    drawing = Drawing(470, 118)
    label_x = 8
    bar_x = 118
    bar_w = 302
    official_m = 18445.23
    current_m = 18441.045016
    current_w = bar_w * current_m / official_m

    drawing.add(String(label_x, 91, "GBIS 형상 기준거리", fontName="Korean", fontSize=10.5, fillColor=NAVY))
    drawing.add(Rect(bar_x, 85, bar_w, 17, rx=3, ry=3, fillColor=colors.HexColor("#2563EB"), strokeColor=None))
    drawing.add(String(bar_x + bar_w + 7, 89, "18.445km", fontName="Korean", fontSize=10.5, fillColor=NAVY))

    drawing.add(String(label_x, 58, "정류장 1→56 거리", fontName="Korean", fontSize=10.5, fillColor=NAVY))
    drawing.add(Rect(bar_x, 52, bar_w, 17, rx=3, ry=3, fillColor=colors.HexColor("#E2E8F0"), strokeColor=None))
    drawing.add(Rect(bar_x, 52, current_w, 17, rx=3, ry=3, fillColor=colors.HexColor("#10B981"), strokeColor=None))
    drawing.add(String(bar_x + bar_w + 7, 56, "18.441km", fontName="Korean", fontSize=10.5, fillColor=NAVY))

    drawing.add(Rect(95, 7, 326, 28, rx=5, ry=5, fillColor=colors.HexColor("#EFF6FF"), strokeColor=colors.HexColor("#60A5FA")))
    drawing.add(String(121, 17, "차이 4.19m · 첫 정류장이 노선 시작점보다 뒤에 있음", fontName="Korean", fontSize=11.5, fillColor=colors.HexColor("#1D4ED8")))
    return drawing


def source_coverage_visual() -> Drawing:
    drawing = Drawing(470, 106)
    bar_x, bar_y, bar_w, bar_h = 18, 45, 434, 25
    ktdb_pct = 98.507853
    ktdb_w = bar_w * ktdb_pct / 100
    drawing.add(String(18, 82, "08번 전체 운행거리 출처 구성", fontName="Korean", fontSize=12, fillColor=NAVY))
    drawing.add(Rect(bar_x, bar_y, bar_w, bar_h, rx=4, ry=4, fillColor=colors.HexColor("#10B981"), strokeColor=None))
    drawing.add(Rect(bar_x, bar_y, ktdb_w, bar_h, rx=4, ry=4, fillColor=colors.HexColor("#2563EB"), strokeColor=None))
    drawing.add(String(28, 53, "KTDB 18,170m · 98.508%", fontName="Korean", fontSize=10.8, fillColor=colors.white))
    drawing.add(String(18, 20, "GBIS 공식 보완 275.23m · 1.492%", fontName="Korean", fontSize=10.8, fillColor=colors.HexColor("#047857")))
    drawing.add(String(322, 20, "거리 출처 기록률 100%", fontName="Korean", fontSize=11.2, fillColor=NAVY))
    return drawing


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    s = styles()
    s["title"].fontSize = 27
    s["title"].leading = 36
    s["subtitle"].fontSize = 14
    s["subtitle"].leading = 21
    s["h1"].fontSize = 21
    s["h1"].leading = 28
    s["h1"].spaceAfter = 12
    s["h2"].fontSize = 15.5
    s["h2"].leading = 21
    s["body"].fontSize = 12.6
    s["body"].leading = 20
    s["body"].spaceAfter = 10
    s["small"].fontSize = 10.8
    s["small"].leading = 16
    s["tiny"].fontSize = 10.0
    s["tiny"].leading = 14.5
    s["callout"].fontSize = 12.0
    s["callout"].leading = 19
    s["callout"].borderPadding = 10
    s["callout"].spaceAfter = 11
    s["danger"].fontSize = 11.8
    s["danger"].leading = 18.5
    s["danger"].borderPadding = 10
    s["danger"].spaceAfter = 10
    lead = ParagraphStyle(
        "lead-readable", fontName="Korean", fontSize=14.0, leading=22,
        textColor=NAVY, spaceAfter=13, wordWrap="CJK",
    )
    caption = ParagraphStyle(
        "caption-readable", fontName="Korean", fontSize=10.8, leading=15,
        textColor=SLATE, alignment=TA_CENTER, spaceAfter=5, wordWrap="CJK",
    )

    resolved_base = Path(__file__).resolve().parents[1] / "external/EMV-Bus-Distance-Calculator/output/regions/uiwang_village_08/full_supplement_100pct_resolved"
    supplement_base = Path(__file__).resolve().parents[1] / "external/EMV-Bus-Distance-Calculator/data/derived/full_doctor_link_supplement"
    resolution = json.loads((resolved_base / "route08_resolution_summary.json").read_text(encoding="utf-8"))
    ledger = json.loads((resolved_base / "distance_ledger/route08_distance_ledger_summary.json").read_text(encoding="utf-8"))
    manifest = json.loads((supplement_base / "full_supplement_manifest.json").read_text(encoding="utf-8"))
    resolution_register = pd.read_csv(resolved_base / "route08_exception_resolution_register.csv")
    overview = FIGURES / "route08_result_overview.png"
    gaps = FIGURES / "route08_gap_montage.png"

    doc = SimpleDocTemplate(
        str(REPORT_PDF), pagesize=A4,
        leftMargin=16 * mm, rightMargin=16 * mm,
        topMargin=15 * mm, bottomMargin=18 * mm,
        title="의왕 마을버스 08번 운행거리 산정 데이터 구축 및 검증 보고서",
        author="김은찬",
    )
    story = []

    # 1. Cover
    krri_logo = PdfImage(str(KRRI_LOGO), width=72 * mm, height=33.6 * mm)
    krri_logo.hAlign = "CENTER"
    story.extend([
        Spacer(1, 6 * mm),
        krri_logo,
        Spacer(1, 6 * mm),
        p("한국철도기술연구원 연구실습 보고서", s["subtitle"]),
        Spacer(1, 5 * mm),
        p("의왕 마을버스 08번", s["subtitle"]),
        Spacer(1, 5 * mm),
        p("운행거리 산정 데이터<br/>구축 및 검증 보고서", s["title"]),
        p("공식 운행선 기반 정류장 구간별 거리 산정", s["subtitle"]),
        Spacer(1, 15 * mm),
        table([
            ["정류장", "인접구간", "전체 운행선", "출처 미지정 거리"],
            ["56개", "55개", "18.445km", "0m"],
        ], [40.25*mm] * 4, s["small"]),
        Spacer(1, 14 * mm),
        p("원본 링크 1,555,158개와 노드 통합본을 구성한 뒤 LINK_ID 포함률과 링크-노드 FK 연결률을 각각 100%로 확인하였다. 08번 노선의 거리 출처는 KTDB 98.508%와 GBIS 공식 운행선 보완 1.492%로 구분해 기록하였다.", s["callout"]),
        Spacer(1, 7 * mm),
        p("작성자  김은찬", s["h2"]),
        p("노선 ID 241397007 · 2026-08-11 · 운행거리 산정 검증 보고 v2.0", caption),
    ])
    story.append(PageBreak())

    # 2. One-page conclusion
    story.extend([
        section("1", "연구 개요와 최종 검증 결과", s),
        p("본 연구는 공식 버스 운행선을 기준으로 정류장 사이의 실제 도로 주행거리를 산정할 수 있는지 검토하였다.", lead),
        PdfImage(str(overview), width=150 * mm, height=81 * mm),
        p("의왕 마을버스 08번 전체 운행선과 정류장 56개", caption),
        Spacer(1, 4 * mm),
        Table([[
            status_card("원본 LINK_ID", "100%", "1,555,158개·중복 0개" , s["small"]),
            status_card("노드 FK", "100%", "참조 불가 노드 0개", s["small"]),
            status_card("거리 출처", "100%", "출처 미지정 거리 0m", s["small"]),
        ]], colWidths=[57 * mm, 57 * mm, 57 * mm], hAlign="CENTER"),
        Spacer(1, 8 * mm),
        p("통합 보완본으로 전 과정을 재실행한 결과 정류장 56개, 인접구간 55개, 승하차 조합 1,540개가 생성되었다. 기존 출처 미지정 5개 구간은 임의의 KTDB LINK_ID를 생성하지 않고 GBIS 공식 운행선 참조 ID를 부여해 거리 출처를 기록하였다.", s["callout"]),
    ])
    story.append(PageBreak())

    # 3. Concepts
    story.extend([
        section("2", "버스 운행거리 계산 방법", s),
        p("버스 운행거리는 두 정류장을 직선으로 이은 거리가 아니다. 버스가 정해진 노선을 따라 실제로 사용한 도로 구간을 순서대로 합산한 값이다.", lead),
        p("정류장은 버스가 서는 위치이고, 노드는 도로가 연결되는 지점이다. 링크는 두 노드 사이의 도로 한 구간이며, F_NODE→T_NODE가 진행방향을 나타낸다. 공식 운행선은 이 링크들을 어떤 순서로 따라갈지 정하는 기준이다.", s["callout"]),
        p("계산 순서", s["h2"]),
        table([
            ["1. 공식 노선 고정", "2. 정류장과 도로 연결", "3. 링크 사용부분 계산", "4. 정류장 구간 누적"],
            ["버스가 지나갈 선과 정류장 순서를 먼저 정한다.", "가까운 도로뿐 아니라 진행방향도 함께 확인한다.", "링크 전체가 아니라 진입·이탈 지점 사이만 계산한다.", "인접구간 55개를 만든 뒤 OD 거리로 합산한다."],
        ], [40.25*mm] * 4, s["small"]),
        p("① 링크 전체가 아니라 사용한 부분만 계산", s["h2"]),
        p("길이 100m인 도로 링크에서 버스가 20m 지점으로 들어와 70m 지점에서 나왔다면, 실제 사용거리는 50m이다. 링크 100m 전체를 더하면 노선거리가 실제보다 길어진다.", s["callout"]),
        p("② 좌표를 미터 단위로 변환", s["h2"]),
        p("EPSG:4326은 GPS 위치를 기록하는 위도·경도 좌표이고, EPSG:5186은 미터 거리를 계산하는 평면좌표이다. 정류장과 도로 사이 거리를 재기 위해 5186으로 변환하였다.", s["body"]),
        p("③ 공식 노선을 먼저 고정", s["h2"]),
        p("다익스트라는 가장 짧은 길을 찾지만 버스는 정해진 노선을 달린다. 따라서 공식 운행선을 먼저 고정하고, 짧은 연결 공백을 보조할 때만 제한적으로 사용한다.", s["body"]),
        p("④ 정류장 투영오차는 주행거리에 더하지 않음", s["h2"]),
        p("정류장 좌표는 인도나 승강장에 있어 도로 중심선과 평균 8.20m 떨어졌다. 이 옆방향 거리는 버스가 실제로 추가 주행한 거리가 아니므로 품질검사 값으로만 기록하고, 투영점 사이의 노선 누적거리만 계산하였다.", s["body"]),
    ])
    story.append(PageBreak())

    # 4. Data and modules
    story.extend([
        section("3", "데이터와 코드의 연결 구조", s),
        p("자료의 출처와 기준일을 보존하기 위해 원본 파일은 각각 관리하고, 노선·정류장·노드·링크 ID를 기준으로 필요한 정보만 연결하였다.", lead),
        compact(table([
            ["업무영역", "담당 도메인", "입력", "처리", "출력"],
            ["자료 수집", "노선·정류장", "GBIS JSON", "공식 순서와 운행선 고정", "노선·정류장·형상"],
            ["도로망 구축", "도로 노드·링크", "기존 정규화 CSV, 원본 SHP", "기존 정규화 값 우선·미포함 ID 보완", "전체 링크·노드 CSV"],
            ["매칭·거리", "정류장 링크·구간·OD", "GPS, 공식선, F/T 노드", "방향 매칭·offset·구간 누적", "매칭·구간·OD CSV"],
            ["대조·결과", "예외·대조·결과", "공백, 대조표, 비교값", "KTDB·GBIS 출처 분리", "해결표·거리 CSV"],
        ], [25*mm, 33*mm, 34*mm, 42*mm, 32*mm], s["small"], font_size=10.8), 5),
        p("세부 Python 모듈 8개의 담당 도메인·입력·처리·출력은 module_domain_io_matrix.csv에 별도로 기록하였다.", s["body"]),
        p("핵심 데이터 관계", s["h2"]),
        p("BUS_ROUTE → ROUTE_STOP → STOP_LINK_MATCH → ROAD_LINK(F_NODE/T_NODE) → ROUTE_PATH_LINK → ROUTE_LEG_DISTANCE", s["callout"]),
        p("PK는 한 행을 구분하는 고유키이고, FK는 관련 테이블의 PK를 가리키는 연결키이다. 최종 보완본은 LINK_ID 중복 0개, 참조 불가 F_NODE/T_NODE 0개로 확인되어 계산 결과에서 사용 링크와 자료 출처를 거꾸로 추적할 수 있다.", s["body"]),
    ])
    story.append(PageBreak())

    # 5. Results
    story.extend([
        section("4", "통합 보완본 재계산 결과", s),
        p("링크 1,555,158개와 노드 통합본을 입력해 08번 노선의 전 구간을 재계산하였다. 기존 선별본과 정류장별 거리 결과가 일치했으며, 거리 출처가 기록되지 않은 구간은 0m로 확인되었다.", lead),
        source_coverage_visual(),
        table([
            ["지표", "결과", "해석"],
            ["전체 운행선", "18,445.23m", "GBIS 공식 형상점 492개를 순서대로 연결"],
            ["정류장 1→56", "18,441.045m", "첫 정류장부터 마지막 정류장까지"],
            ["KTDB 근거", "18,170m · 98.508%", "실제 LINK_ID와 F/T 노드로 추적 가능"],
            ["GBIS 공식 보완", "275.23m · 1.492%", "KTDB 원본 비존재·비연결 구간"],
            ["출처 미지정 거리", "0m", "5개 구간에 공식 참조 ID 부여"],
        ], [48*mm, 35*mm, 78*mm], s["small"]),
        p("정류장 투영 품질", s["h2"]),
        Table([[
            status_card("평균", "8.20m", "정류장→운행선 옆거리", s["small"]),
            status_card("최대", "29.70m", "허용기준 30m 이내", s["small"]),
            status_card("통과", "56개", "전체 정류장 순서 정상", s["small"]),
        ]], colWidths=[57 * mm, 57 * mm, 57 * mm], hAlign="CENTER"),
        Spacer(1, 6 * mm),
        p("정류장 좌표의 옆방향 투영거리는 요금거리로 더하지 않았다. 모든 구간 거리는 운행선 위 투영점의 누적거리 차이로 계산했으며, 55개 인접구간은 모두 0m보다 크게 나왔다.", s["callout"]),
    ])
    story.append(PageBreak())

    # 6. Full source recheck
    story.extend([
        section("5", "기존 정규화 CSV와 원본 SHP 보완", s),
        p("두 자료의 관계를 확인하기 위해 LINK_ID, 속성 수정일, 노드 참조를 전체 대조하였다. 기존 정규화 CSV는 원본의 부분집합이며, 일부 항목에는 원본보다 최근에 수정된 값이 포함되어 있었다.", lead),
        table([
            ["검증 항목", "검증 결과"],
            ["기존 정규화 링크 CSV", "687,934개 · 고유 LINK_ID 687,934개 · 중복 0개"],
            ["원본 링크 SHP", "1,555,158개 · 고유 LINK_ID 1,555,158개 · 중복 0개"],
            ["기존 정규화 CSV에 미포함된 원본 ID", "867,224개를 별도 복사본에 추가"],
            ["전체 링크 보완본", "1,555,158개 · 원본 ID 포함률 100%"],
            ["전체 노드 보완본", "1,180,910개 · 추가 원본 노드 1,400개"],
            ["링크-노드 FK", "참조 불가 노드 0개 · 연결률 100%"],
        ], [80.5*mm, 80.5*mm], s["small"]),
        p("병합 기준", s["h2"]),
        p("기존 정규화 CSV는 해시값을 확인한 뒤 원본 상태로 보존하였다. 동일한 LINK_ID는 기존 정규화 값을 우선 적용하고, 해당 CSV에 없는 ID만 원본 SHP에서 추가하였다. 이 방식으로 기존 정규화 내용을 유지하면서 원본 SHP의 전체 LINK_ID 범위를 반영하였다.", s["callout"]),
        PdfImage(str(gaps), width=148 * mm, height=85.7 * mm),
        p("기존 출처 미지정 5개 구간의 위치: 오봉산마을 3개 구간·군포역 전환부 2개 구간", caption),
    ])
    story.append(PageBreak())

    # 7. Work completed and next checks
    story.extend([
        section("6", "연구 수행 범위와 산출물", s),
        p("이번 실험에서 수행한 자료 수집, 좌표 변환, 데이터 대조, 거리 산정 및 재현성 검증 절차를 순서대로 정리하였다.", lead),
        table([
            ["순서", "직접 수행한 작업", "확인된 결과"],
            ["1", "GBIS에서 의왕 마을버스 08번 공식 노선과 정류장 수집", "형상점 492개·정류장 56개"],
            ["2", "GPS 좌표를 미터 계산용 좌표로 변환", "EPSG:4326 → EPSG:5186"],
            ["3", "기존 정규화 CSV와 원본 SHP의 전체 LINK_ID·속성 대조", "중복 0개·미포함 ID 867,224개 확인"],
            ["4", "전체 링크·노드 보완본 생성 후 FK 검사", "링크·노드 참조 무결성 100%"],
            ["5", "정류장 순서와 도로 링크를 연결해 인접구간 생성", "정류장 56개·인접구간 55개"],
            ["6", "통합 보완본으로 재계산하고 공식 보완 출처 적용", "OD 1,540개·출처 미지정 거리 0m"],
        ], [17*mm, 91*mm, 53*mm], s["small"]),
        p("핵심 개념 정리", s["h2"]),
        p("버스 노선은 ‘버스가 따라갈 선’, 정류장은 ‘버스가 서는 점’, 노드는 ‘도로가 만나는 점’, 링크는 ‘노드와 노드 사이의 도로 한 토막’이다. 이번 작업은 이 네 가지를 같은 순서로 연결해 정류장 사이 도로 길이를 계산할 수 있는 구조를 만든 것이다.", s["callout"]),
        p("주요 검증 결과", s["h2"]),
        Table([[
            status_card("데이터", "100%", "원본 링크 ID·노드 FK", s["small"]),
            status_card("재현성", "동일", "기존·전체본 거리 차이 0m", s["small"]),
            status_card("출처 미지정", "0m", "모든 구간에 출처 기록", s["small"]),
        ]], colWidths=[57 * mm, 57 * mm, 57 * mm], hAlign="CENTER"),
        Spacer(1, 9 * mm),
        p("보완 원칙: KTDB 원본에서 확인되지 않은 도로에는 임의의 LINK_ID를 생성하지 않았다. 오봉산마을과 군포역 전환부는 GBIS 공식 운행선의 해당 구간에 별도 참조 ID를 부여하고 KTDB 구간과 구분해 저장하였다. 향후 실제 운행 GPS 또는 최신 세부 도로망이 확보되면 동일한 참조 ID를 기준으로 대체 검증할 수 있다.", s["callout"]),
    ])

    story.append(PageBreak())

    # 8. Resolved exceptions and validation matrix
    story.extend([
        section("7", "기존 출처 미지정 5개 구간의 보완 결과", s),
        p("원본 SHP의 전체 범위를 적용한 후에도 남은 5개 구간을 재검토하였다. 해당 구간은 KTDB 원본에서 확인되지 않은 지역도로 또는 연결 조건이 다른 교차부로 분류되었으며, GBIS 공식 운행선 참조 ID를 부여해 거리 출처를 기록하였다.", lead),
        table([
            ["공식 참조 ID", "위치·원인", "거리"],
            ["GBIS08-OFFICIAL-SUPP-001", "오봉산마을 시작·내부도로", "80.00m"],
            ["GBIS08-OFFICIAL-SUPP-002", "오봉산마을 재통과·회차", "130.00m"],
            ["GBIS08-OFFICIAL-SUPP-003", "군포역 방향 링크 전환", "10.00m"],
            ["GBIS08-OFFICIAL-SUPP-004", "군포역 반환 급회전", "10.00m"],
            ["GBIS08-OFFICIAL-SUPP-005", "오봉산마을 종점 진입", "45.23m"],
            ["합계", "GBIS 공식 보완 5개 구간", "275.23m"],
        ], [68*mm, 62*mm, 31*mm], s["small"]),
        p("최종 자동 검증", s["h2"]),
        table([
            ["검증 항목", "결과", "판정"],
            ["노선 전체 길이", "18,445.23m", "기존 선별본과 동일"],
            ["정류장 1→56 거리", "18,441.045m", "55개 구간 모두 양수"],
            ["OD 거리 레코드", "1,540개", "56개 정류장 전체 조합"],
            ["전체본 대비 구간거리", "차이 0m", "재현성 통과"],
            ["출처 미지정 거리", "0m", "전 구간 거리 출처 기록"],
        ], [55*mm, 47*mm, 59*mm], s["small"]),
        p("검증 결과의 적용 범위", s["h2"]),
        compact(table([
            ["순서", "검증 기준", "확인 결과"],
            ["1", "데이터 완전성", "원본 LINK_ID 포함률 100%, 링크-노드 FK 연결률 100%, 중복 LINK_ID 0개로 확인하였다."],
            ["2", "거리 출처 구성", "KTDB 근거 98.508%와 GBIS 공식 보완 1.492%를 구분하여 기록했으며, 출처가 정해지지 않은 거리는 0m이다."],
            ["3", "적용 가능한 범위", "정류장 56개·인접구간 55개·OD 1,540개의 거리 입력을 생성하였다. 요금표 반영과 운영 승인은 다음 단계에서 수행한다."],
        ], [15*mm, 40*mm, 106*mm], s["small"], font_size=11.2), 6),
    ])

    story.append(PageBreak())

    # 9. Public-map screenshots and visual comparison
    odsay_map = PUBLIC_MAP_FIGURES / "odsay_route08_full_route.jpg"
    kakao_map = PUBLIC_MAP_FIGURES / "kakao_route08_full_route.jpg"
    story.extend([
        section("8", "공개 지도 교차확인과 최종 판단", s),
        p("ODsay와 카카오맵의 08번 상세 노선 화면을 이용해 노선번호, 운행지역, 기종점 및 주요 정류장 흐름을 교차 확인하였다. 거리 수치는 GBIS 공식 운행선 좌표로 계산한 기준값과 본 연구의 산정 결과를 비교하였다.", lead),
        Table([[
            PdfImage(str(odsay_map), width=78 * mm, height=43.9 * mm),
            PdfImage(str(kakao_map), width=78 * mm, height=43.9 * mm),
        ]], colWidths=[80.5 * mm, 80.5 * mm], hAlign="CENTER", style=TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOX", (0, 0), (0, 0), 0.6, colors.HexColor("#CBD5E1")),
            ("BOX", (1, 0), (1, 0), 0.6, colors.HexColor("#CBD5E1")),
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ])),
        Table([[
            p("ODsay · 초록색 08번 상세 노선 경로", caption),
            p("카카오맵 · 파란색 08번 상세 노선 경로", caption),
        ]], [80.5 * mm, 80.5 * mm], hAlign="CENTER"),
        Spacer(1, 2 * mm),
        p("전체 운행선과 정류장 구간의 관계", s["h2"]),
        distance_comparison_visual(),
        Spacer(1, 2 * mm),
        p("전체 운행선 18,445.23m와 정류장 1번부터 56번까지 18,441.045m의 차이는 약 4.19m이다. 첫 정류장이 노선 형상의 정확한 시작점보다 약 4.19m 뒤에 있기 때문이며, 275.23m의 공식 보완구간 및 정류장 옆방향 투영오차와는 서로 다른 값이다.", s["callout"]),
        Spacer(1, 3 * mm),
        p("종합 판단", s["h2"]),
        Spacer(1, 2 * mm),
        p("08번 시범노선에서는 링크·노드 참조 무결성, 전 구간 거리 출처 기록 및 거리표 재현성을 확인하였다. 전국 확대 시에는 KTDB에서 확인되지 않는 구간을 GBIS 공식 보완구간으로 분리 관리하고, 요금 산정에 적용하기 전에 노선별 검토·승인 기록을 남겨야 한다.", s["callout"]),
    ])

    doc.build(story, onFirstPage=page, onLaterPages=page)
    print(REPORT_PDF)


if __name__ == "__main__":
    build()
