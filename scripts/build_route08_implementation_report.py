from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as PdfImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / "external" / "EMV-Bus-Distance-Calculator"
BASE = REPO / "output" / "regions" / "uiwang_village_08"
OUT = ROOT / "output" / "pdf"
TMP = ROOT / "tmp" / "pdfs" / "route08_report"
MAIN_PDF = OUT / "route08_implementation_report_large_print_2026-08-07.pdf"
CHEAT_PDF = OUT / "route08_doctor_briefing_large_print_2026-08-07.pdf"
FONT_PATH = Path("/System/Library/Fonts/Supplemental/AppleGothic.ttf")
pdfmetrics.registerFont(TTFont("Korean", str(FONT_PATH)))

NAVY = colors.HexColor("#12304A")
BLUE = colors.HexColor("#2563EB")
GREEN = colors.HexColor("#15803D")
AMBER = colors.HexColor("#B45309")
RED = colors.HexColor("#B91C1C")
SLATE = colors.HexColor("#475569")
LIGHT = colors.HexColor("#F1F5F9")


def p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text.replace("\n", "<br/>"), style)


def styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("title", parent=base["Title"], fontName="Korean", fontSize=24, leading=33, textColor=NAVY, alignment=TA_CENTER, spaceAfter=14, wordWrap="CJK"),
        "subtitle": ParagraphStyle("subtitle", fontName="Korean", fontSize=13, leading=20, textColor=SLATE, alignment=TA_CENTER, wordWrap="CJK"),
        "h1": ParagraphStyle("h1", parent=base["Heading1"], fontName="Korean", fontSize=19, leading=26, textColor=NAVY, spaceBefore=8, spaceAfter=11, keepWithNext=True, wordWrap="CJK"),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName="Korean", fontSize=14, leading=20, textColor=BLUE, spaceBefore=11, spaceAfter=6, keepWithNext=True, wordWrap="CJK"),
        "body": ParagraphStyle("body", parent=base["BodyText"], fontName="Korean", fontSize=11.7, leading=18.7, textColor=colors.HexColor("#1E293B"), spaceAfter=9, wordWrap="CJK", splitLongWords=True),
        "small": ParagraphStyle("small", fontName="Korean", fontSize=10.2, leading=15.2, textColor=colors.HexColor("#334155"), wordWrap="CJK", splitLongWords=True),
        "tiny": ParagraphStyle("tiny", fontName="Korean", fontSize=9.4, leading=13.8, textColor=colors.HexColor("#334155"), wordWrap="CJK", splitLongWords=True),
        "callout": ParagraphStyle("callout", fontName="Korean", fontSize=11.5, leading=18, textColor=NAVY, backColor=colors.HexColor("#EAF2FF"), borderColor=BLUE, borderWidth=1, borderPadding=10, spaceAfter=10, wordWrap="CJK"),
        "danger": ParagraphStyle("danger", fontName="Korean", fontSize=11.2, leading=17.5, textColor=RED, backColor=colors.HexColor("#FFF1F2"), borderColor=RED, borderWidth=1, borderPadding=9, spaceAfter=9, wordWrap="CJK"),
        "center": ParagraphStyle("center", fontName="Korean", fontSize=9.5, leading=14, alignment=TA_CENTER, wordWrap="CJK"),
    }


def page(canvas, document):
    canvas.saveState()
    canvas.setFont("Korean", 8.5)
    canvas.setFillColor(SLATE)
    canvas.drawString(18 * mm, 10 * mm, "EMV Bus Distance Calculator · 의왕 마을버스 08번")
    canvas.drawRightString(192 * mm, 10 * mm, f"{document.page}")
    canvas.restoreState()


def table(rows, widths, style, header=True, font_size=7.2):
    header_style = ParagraphStyle(
        "table_header", parent=style, textColor=colors.white,
        fontSize=max(9.5, style.fontSize), leading=max(13.5, style.leading),
    )
    normalized = []
    for row_index, row in enumerate(rows):
        cell_style = header_style if header and row_index == 0 else style
        normalized.append([p(str(cell), cell_style) for cell in row])
    result = Table(normalized, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("FONTNAME", (0, 0), (-1, -1), "Korean"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
    ]
    if header:
        commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ])
    result.setStyle(TableStyle(commands))
    result.spaceAfter = 3 * mm
    return result


def pil_font(size: int):
    return ImageFont.truetype(str(FONT_PATH), size)


def draw_coverage_chart(priority: dict) -> Path:
    path = TMP / "coverage.png"
    image = Image.new("RGB", (1500, 650), "white")
    draw = ImageDraw.Draw(image)
    draw.text((55, 35), "노선 전체 18.445 km의 거리 출처", fill="#12304A", font=pil_font(44))
    items = [
        ("제공받은 KTDB 링크가 존재하는 형상", priority["ktdb_csv_coverage_pct"], "#2563EB"),
        ("SHP에서만 발견된 검토 후보", priority["shp_discovery_coverage_pct"], "#F59E0B"),
        ("KTDB 링크가 없는 공식형상 예외", priority["gbis_exception_pct"], "#DC2626"),
        ("현재 도로 링크로 직접 계산된 범위", priority["verified_ktdb_accepted_shape_coverage_pct"], "#15803D"),
    ]
    for index, (label, value, color) in enumerate(items):
        y = 140 + index * 110
        draw.text((55, y), label, fill="#334155", font=pil_font(27))
        draw.rounded_rectangle((620, y, 1370, y + 48), radius=18, fill="#E2E8F0")
        draw.rounded_rectangle((620, y, 620 + 750 * value / 100, y + 48), radius=18, fill=color)
        draw.text((1390, y + 2), f"{value:.2f}%", fill=color, font=pil_font(28))
    image.save(path)
    return path


def draw_stop_map(matches: pd.DataFrame) -> Path:
    path = TMP / "directional_stops.png"
    image = Image.new("RGB", (1300, 900), "white")
    draw = ImageDraw.Draw(image)
    draw.text((45, 30), "56개 정류장 진행방향 링크 검증", fill="#12304A", font=pil_font(42))
    lon = matches.stop_lon_4326.astype(float)
    lat = matches.stop_lat_4326.astype(float)
    minx, maxx, miny, maxy = lon.min(), lon.max(), lat.min(), lat.max()
    def xy(x, y):
        return (100 + (x-minx)/(maxx-minx)*1080, 800 - (y-miny)/(maxy-miny)*650)
    points = [xy(x, y) for x, y in zip(lon, lat)]
    draw.line(points, fill="#94A3B8", width=7)
    colors_grade = {"A": "#15803D", "B_REVIEW": "#F59E0B", "C": "#DC2626"}
    for point, grade in zip(points, matches.confidence_grade):
        x, y = point
        draw.ellipse((x-8, y-8, x+8, y+8), fill=colors_grade[grade], outline="white", width=2)
    legend = [("A 자동제안", "#15803D"), ("B 수동검토", "#F59E0B"), ("C 미확정", "#DC2626")]
    for i, (label, color) in enumerate(legend):
        draw.ellipse((890, 85+i*43, 916, 111+i*43), fill=color)
        draw.text((930, 82+i*43), label, fill="#334155", font=pil_font(23))
    image.save(path)
    return path


def add_title(story, s, title, subtitle):
    story.extend([Spacer(1, 35 * mm), p(title, s["title"]), p(subtitle, s["subtitle"]), Spacer(1, 14 * mm)])


def build_main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    s = styles()
    priority = json.loads((BASE / "priority_master" / "priority_master_summary.json").read_text(encoding="utf-8"))
    directional = json.loads((BASE / "directional_stop_match" / "directional_stop_match_summary.json").read_text(encoding="utf-8"))
    matches = pd.read_csv(BASE / "directional_stop_match" / "stop_directional_link_matches.csv")
    legs = pd.read_csv(BASE / "priority_master" / "priority_stop_leg_source_ledger.csv")
    modules = pd.read_csv(BASE / "data_contracts" / "module_domain_io_matrix.csv")
    schema = pd.read_csv(BASE / "data_contracts" / "table_pk_fk_dictionary.csv").fillna("-")
    regions = pd.read_csv(BASE / "data_contracts" / "regional_partition_plan.csv").fillna("-")
    coverage_image = draw_coverage_chart(priority)
    stop_image = draw_stop_map(matches)

    doc = SimpleDocTemplate(str(MAIN_PDF), pagesize=A4, rightMargin=15*mm, leftMargin=15*mm, topMargin=14*mm, bottomMargin=17*mm, title="의왕 마을버스 08번 운행거리 엔진 구현·검증 보고서", author="EMV Bus Distance Calculator")
    story = []
    add_title(story, s, "의왕 마을버스 08번\n운행거리 엔진 구현·검증 보고서", "정류장 GPS·진행방향 도로·KTDB 부분길이·CSV/DB 구조 통합판 | 2026-08-07")
    story.append(p("대표 결론", s["h1"]))
    story.append(p("구조 구현은 성공했습니다. 공식 08번 노선 56개 정류장과 55개 구간을 순서대로 만들고, KTDB 링크·SHP 후보·공식 노선형상을 출처별로 분리했습니다. 그러나 요금에 바로 쓰는 최종 승인은 아직 아닙니다.", s["callout"]))
    story.append(p(f"전체 노선 기준 시험거리 차이는 {priority['safe_applied_vs_official_error_pct']:.2f}%입니다. 이 수치는 전체 합계가 비슷하다는 뜻이지, 각 구간이 모두 정확하다는 뜻은 아닙니다. 엄격한 KTDB 부분길이 검증 통과 비율은 {priority['verified_ktdb_accepted_shape_coverage_pct']:.2f}%이고, 정류장 진행방향 링크 자동제안은 {directional['auto_proposed']}/{directional['stop_count']}개입니다. 따라서 현재 상태는 ‘전국 확장 가능한 설계의 파일럿’이며 요금 적용 준비 상태는 거짓(fare_ready = false)입니다.", s["danger"]))
    story.append(table([
        ["판정 항목", "현재 결과", "객관적 해석"],
        ["공식 노선", "노선ID 241397007 / 08번", "실제 GBIS 운행선과 정류장 순서를 사용"],
        ["정류장·구간", "56개 / 55개", "임의 3개 정류장 실험에서 실제 한 노선 전체로 확대"],
        ["공식 형상거리", "18,445.23m", "전체 운행선 기준"],
        ["안전 혼합 시험거리", "18,200.66m", "KTDB 승인 부분길이 + 공식형상 fallback"],
        ["요금 적용", "보류", "수동검토·승인대장 완료 전 금지"],
    ], [38*mm, 47*mm, 83*mm], s["small"]))
    story.append(PageBreak())

    story.append(p("1. 제가 공부하고 이해한 핵심", s["h1"]))
    story.append(p("첫째, 버스 운행거리는 두 정류장을 직선으로 잰 값이 아닙니다. 버스가 실제로 지나간 도로 중심선을 순서대로 따라가며 잰 길이입니다. 그래서 임의의 최단경로를 찾는 다익스트라만 사용하면 버스가 다니지 않는 골목이나 우회로가 선택될 수 있습니다.", s["body"]))
    story.append(p("둘째, 노드는 교차로·도로 끝점이고 링크는 두 노드를 연결하는 도로 한 조각입니다. 링크의 F_NODE와 T_NODE는 진행방향을 나타냅니다. 정류장이 가까운 도로에 있다는 사실만으로는 부족하고, 버스 진행방향과 같은 링크인지 확인해야 합니다.", s["body"]))
    story.append(p("셋째, GPS 좌표인 EPSG:4326은 위도·경도이므로 좌표값을 바로 빼서 미터 거리를 구할 수 없습니다. KTDB와 같은 EPSG:5186 평면좌표로 변환해야 정류장과 도로의 거리, 링크의 사용 길이를 미터로 계산할 수 있습니다.", s["body"]))
    story.append(p("넷째, 한 링크의 전체 LENGTH를 모두 더하면 안 됩니다. 버스는 링크 중간에서 들어오거나 나갈 수 있으므로 진입 offset과 이탈 offset 사이의 실제 사용 부분만 계산해야 합니다. 이번 엔진은 이 원칙을 적용했습니다.", s["body"]))
    story.append(p("다섯째, 계산값에는 반드시 출처가 따라야 합니다. 박사님 CSV 링크, SHP에서만 찾은 후보, 공식 GBIS 운행선 예외를 섞어 하나의 확정값처럼 보이지 않고 각각 분리해 기록했습니다.", s["callout"]))
    story.append(p("2. 필기 지시를 구현 기준으로 바꾼 내용", s["h1"]))
    story.append(table([
        ["필기 요구", "구현 기준", "이번 산출물"],
        ["버스정류장 실제 위치", "GBIS GPS를 EPSG:5186으로 바꾸고 도로 중심선까지 거리 계산", "stop_directional_link_matches.csv"],
        ["진행방향 도로 선택", "공식형상 방위와 KTDB F_NODE→T_NODE 방위의 차이를 계산", "방향차(deg), 신뢰등급, 승인상태"],
        ["도로 중심선 거리", "링크 전체길이 단순 합산 금지. 진입·이탈 offset으로 실제 사용 부분만 계산", "priority_interval_ledger.csv"],
        ["API·지역별 분리", "시도→시군→노선 폴더, route_id와 dataset_version_id 고정", "regional_partition_plan.csv"],
        ["노드·링크·정류장 DB", "CSV 원본은 분리, PK/FK로 연결", "table_pk_fk_dictionary.csv, ERD"],
    ], [35*mm, 70*mm, 63*mm], s["small"]))
    story.append(p("제가 구현한 계산 흐름", s["h2"]))
    flow_rows = [
        ["1", "공식자료 고정", "GBIS 노선 ID, 56개 정류장 순서, 492개 운행선 점을 저장"],
        ["2", "좌표 통일", "GPS 4326을 미터 단위 5186으로 변환"],
        ["3", "방향 링크 선택", "정류장 거리와 버스 진행방향을 함께 비교"],
        ["4", "노선 순서 고정", "버스가 실제 지난 링크 발생순서를 먼저 확정"],
        ["5", "부분길이 계산", "링크 진입·이탈 offset 사이만 계산"],
        ["6", "거리·요금 연결", "55개 인접구간과 1,540개 OD 거리 중 승인된 값만 요금표에 입력"],
    ]
    story.append(table([["단계", "작업", "쉬운 설명"]] + flow_rows, [18*mm, 38*mm, 112*mm], s["small"]))
    story.append(p("좌표계는 왜 바꾸는가? GPS의 4326은 위도·경도라 그대로 빼면 미터가 아닙니다. KTDB 도로망의 5186은 평면 미터 좌표이므로, 정류장과 도로 사이 거리 및 링크 길이를 같은 단위로 계산하기 위해 변환합니다. 기존 200개 표본 검증에서 5186↔4326 변환 오차는 사실상 0m였습니다.", s["body"]))
    story.append(p("부분길이 계산 예시", s["h2"]))
    story.append(p("도로 링크 전체가 100m인데 버스가 20m 지점에서 들어와 70m 지점에서 나왔다면, 운행거리는 100m가 아니라 50m입니다. 이 차이를 무시하고 링크 전체 길이를 더하면 노선이 길어지거나 같은 도로가 중복 계산됩니다.", s["callout"]))
    story.append(PageBreak())

    story.append(p("3. 거리 출처와 엄격 검증 결과", s["h1"]))
    story.append(PdfImage(str(coverage_image), width=174*mm, height=75.4*mm))
    story.append(Spacer(1, 4*mm))
    story.append(table([
        ["지표", "수치", "뜻"],
        ["박사님 CSV 링크 존재 범위", f"{priority['ktdb_csv_coverage_pct']:.2f}%", "링크 ID가 공식 노선 근처에 있다는 1차 커버리지"],
        ["SHP에서만 발견", f"{priority['shp_discovery_coverage_pct']:.2f}%", "후보는 있으나 박사님 CSV에는 없어 검토 대상"],
        ["링크 없음 예외", f"{priority['gbis_exception_pct']:.2f}% / {priority['gbis_exception_m']:.2f}m", "공식 운행선으로만 임시 보완"],
        ["부분길이 검증 통과", f"{priority['verified_ktdb_accepted_shape_coverage_pct']:.2f}%", "링크 offset으로 계산한 길이가 공식 10m 구간과 허용범위 내"],
        ["전체 시험 오차", f"{priority['safe_applied_vs_official_error_pct']:.2f}%", "전체 합계 비교용. 정확도 98.67%로 표현하면 안 됨"],
    ], [48*mm, 36*mm, 84*mm], s["small"]))
    story.append(p("중요: 링크 89.83% 발견과 요금용 거리 89.83% 확정은 서로 다른 말입니다. 현재 확정 후보는 38.60%, 나머지는 검토용 fallback입니다.", s["danger"]))
    story.append(PageBreak())

    story.append(p("4. 정류장 GPS와 진행방향 도로 검증", s["h1"]))
    story.append(PdfImage(str(stop_image), width=160*mm, height=110.8*mm))
    story.append(table([
        ["등급", "정류장 수", "처리"],
        ["A", directional["grade_a"], "20m 이내 + 방향차 30° 이내 + 우선경로 링크: 자동제안"],
        ["B_REVIEW", directional["grade_b_review"], "60m 이내 + 방향차 60° 이내: 지도 수동확인"],
        ["C", directional["grade_c"], "링크 없음·반대방향·거리초과: 확정 금지"],
    ], [34*mm, 28*mm, 106*mm], s["small"]))
    story.append(p("A도 ‘최종 승인’이 아니라 자동제안입니다. 맞은편 차선, 회차, 진입도로 문제는 사람이 HTML 지도와 CSV 근거를 확인한 뒤 승인해야 합니다.", s["danger"]))
    story.append(PageBreak())

    story.append(p("5. 해결하지 못한 5개 문제와 해결책", s["h1"]))
    unresolved = [
        ("① 박사님 CSV에 없는 3개 도로구간", "총 255.23m. 데이터 오류라고 단정하지 않고 공식형상 예외로 격리", "최신 KTDB 배포본 대조 → 지자체 도로망 보완 → 승인대장에 출처·버전 기록"),
        ("② 링크는 있으나 연결이 끊기는 2개 경계", "각 10m. 단순 다익스트라가 잘못된 우회로를 고를 수 있음", "버스 운행선 순서 제약 + 앞뒤 링크 노드 연결 + 진입/이탈 offset 검증"),
        ("③ 부분길이 직접 검증률 38.60%", "전체 링크 LENGTH 합은 11.79km로 실제 노선과 맞지 않아 폐기", "각 링크에서 버스가 실제 쓴 부분만 잘라 LENGTH_SOURCE_M 비례 배분"),
        ("④ 정류장 방향 링크 45개 수동검토", "도로 중심선과 정류장 GPS가 멀거나 반대방향 후보만 존재", "A/B/C 검토 화면에서 맞은편 차선·회차 구간 승인 후 재실행"),
        ("⑤ 전국 확장 시 데이터 버전 혼합", "API·CSV·SHP 기준일이 다르면 재현 불가", "dataset_version_id, region_code, route_id를 모든 결과 PK/FK에 포함"),
    ]
    for title, current, solution in unresolved:
        story.append(p(title, s["h2"]))
        story.append(table([
            ["현재 확인", current],
            ["해결 방법", solution],
        ], [32*mm, 136*mm], s["small"], header=False))
    story.append(p("가장 좋은 방법은 ‘없는 링크를 임의 직선으로 자동 생성’하는 것이 아닙니다. 공식 운행선으로 임시 연결하되 예외로 표시하고, 근거 데이터가 확보될 때만 KTDB 링크 거리로 승격시키는 방식입니다.", s["callout"]))
    story.append(PageBreak())

    story.append(p("6. API와 전국 지역 분리 방식", s["h1"]))
    story.append(p("GBIS는 노선번호 검색 → 노선ID 확정 → 경유정류소 목록 → 노선형상 순으로 저장합니다. 인증키는 환경변수로만 읽고 CSV·JSON·Git에는 저장하지 않습니다. 응답 원문과 호출시각을 스냅샷으로 남겨 재현성을 확보합니다.", s["body"]))
    story.append(table([["분리 수준", "경로 규칙", "처리 규칙", "키"]] + regions.values.tolist(), [28*mm, 51*mm, 68*mm, 33*mm], s["small"]))
    story.append(p("전국 확장 원칙", s["h2"]))
    story.append(p("전국 노드·링크를 노선마다 복사하지 않습니다. 전국 기준 DB는 한 번 만들고, 실행 시 노선 주변 bbox만 공간조회합니다. 노선 결과는 지역/route_id/direction_code/dataset_version_id로 분리하므로 회사 PC에서도 같은 버전으로 재실행할 수 있습니다.", s["callout"]))
    story.append(p("필수 API 저장 필드: route_id, route_no, direction_code, stationSeq, stationId, stationName, x, y, shape_point_seq, fetched_at, source_endpoint, dataset_version_id", s["body"]))
    story.append(PageBreak())

    story.append(p("7. Python 모듈별 담당 도메인·입력·처리·출력", s["h1"]))
    module_rows = [["모듈", "담당 도메인", "입력 데이터", "처리 내용", "출력 도메인/CSV"]] + modules.values.tolist()
    story.append(table(module_rows, [42*mm, 27*mm, 34*mm, 40*mm, 37*mm], s["small"], font_size=10.2))
    story.append(p("이 표가 기존의 단순 ‘모듈-책임’ 표를 대체합니다. 어떤 데이터가 들어와 무엇으로 바뀌며, 박사님께 어떤 CSV를 보여드릴 수 있는지가 한 행에 연결됩니다.", s["callout"]))
    story.append(PageBreak())

    story.append(p("8. DB 도메인 정의와 PK/FK", s["h1"]))
    schema_values = schema.values.tolist()
    schema_header = [["테이블/도메인", "PK", "FK", "역할"]]
    story.append(p("PK는 한 행을 찾는 고유번호이고, FK는 다른 표의 PK를 가리키는 연결고리입니다. 아래 표는 CSV를 하나로 합치지 않아도 같은 노선·정류장·도로·데이터 버전을 다시 연결할 수 있게 합니다.", s["callout"]))
    story.append(table(schema_header + schema_values[:8], [36*mm, 40*mm, 54*mm, 50*mm], s["small"], font_size=10.2))
    story.append(PageBreak())
    story.append(p("8-2. 거리·승인·요금 테이블", s["h1"]))
    story.append(table(schema_header + schema_values[8:], [36*mm, 40*mm, 54*mm, 50*mm], s["small"], font_size=10.2))
    story.append(p("연결 예시: route_stop의 stop_id는 bus_stop의 PK를 가리키고, stop_link_match의 link_id는 road_link의 PK를 가리킵니다. 따라서 한 정류장이 어느 도로 방향에 배치됐는지 다시 추적할 수 있습니다.", s["callout"]))
    story.append(p("9. ERD를 5분 안에 이해하는 법", s["h1"]))
    erd_rows = [
        ["① 노선", "BUS_ROUTE 1개가 ROUTE_STOP과 ROUTE_SHAPE_POINT 여러 개를 가짐"],
        ["② 도로", "ROAD_NODE 2개를 ROAD_LINK 1개가 F_NODE/T_NODE로 연결"],
        ["③ 버스가 실제 지난 길", "ROUTE_PATH_LINK가 노선에서 링크가 나온 순서와 offset을 보관"],
        ["④ 정류장 배치", "STOP_LINK_MATCH가 정류장 GPS를 어떤 방향 링크에 놓았는지 증명"],
        ["⑤ 거리", "ROUTE_LEG_DISTANCE가 정류장 사이 거리, DISTANCE_EVIDENCE가 출처를 증명"],
        ["⑥ 예외·요금", "GAP_EXCEPTION은 APPROVAL 없이는 확정 불가, 승인 거리만 FARE_RESULT로 전달"],
    ]
    story.append(table([["묶음", "관계"]] + erd_rows, [45*mm, 123*mm], s["small"]))
    story.append(Spacer(1, 8*mm))
    story.append(p("BUS_ROUTE → ROUTE_STOP → STOP_LINK_MATCH → ROAD_LINK(F_NODE/T_NODE) → ROUTE_PATH_LINK → ROUTE_LEG_DISTANCE → FARE_RESULT", s["callout"]))
    story.append(p("CSV는 물리적으로 따로 있어도 괜찮습니다. 데이터베이스에 적재할 때 위 PK/FK로 연결합니다. 중요한 것은 ‘파일을 하나로 합쳤는가’가 아니라 ‘같은 ID와 데이터 버전으로 다시 연결 가능한가’입니다.", s["body"]))

    story.append(p("10. 박사님께 보여드릴 CSV 6개", s["h1"]))
    outputs = [
        ("stop_directional_link_matches.csv", "56개 정류장 GPS가 어느 F_NODE→T_NODE 링크에 놓였는지, 거리·방향차·등급"),
        ("priority_ktdb_link_occurrences.csv", "버스가 지나간 링크 122회 발생순서와 연결성; 고유 링크는 106개"),
        ("priority_stop_leg_source_ledger.csv", "55개 정류장 구간별 공식거리·KTDB거리·fallback·누적거리"),
        ("priority_interval_ledger.csv", "10m 형상 간격별 원천, link offset, 검증길이, 채택/보류 근거"),
        ("table_pk_fk_dictionary.csv", "노드·링크·정류장·노선·거리·요금 테이블 PK/FK 정의"),
        ("module_domain_io_matrix.csv", "각 Python 파일의 도메인·입력·처리·출력 CSV"),
    ]
    story.append(table([["파일", "설명"]] + [list(row) for row in outputs], [65*mm, 103*mm], s["small"]))
    story.append(p("대표가 직접 확인할 순서", s["h2"]))
    story.append(p("1) HTML 지도에서 빨간 C 정류장 확인 → 2) stop CSV에서 반대방향·거리초과 사유 확인 → 3) 55구간 ledger에서 오차 큰 구간 확인 → 4) gap 승인대장 작성 → 5) 전체 재실행 → 6) fare_ready=true가 된 버전만 기존 요금표와 연결", s["callout"]))
    story.append(PageBreak())

    story.append(p("11. 최종 판정과 다음 승인 게이트", s["h1"]))
    story.append(table([
        ["단계", "현재", "통과 조건"],
        ["실제 노선 수집", "통과", "노선ID·56정류장·492 형상점 고정"],
        ["좌표계", "통과", "EPSG:5186↔4326 수치 검증 완료"],
        ["노선 링크 구성", "조건부 통과", "3개 무링크 + 2개 연결경계 승인 필요"],
        ["정류장 방향 매칭", "검토 중", "B/C 정류장 지도 승인 또는 데이터 보완"],
        ["거리", "파일럿", "55구간별 허용오차·증거 승인"],
        ["요금", "미승인", "fare_ready=true 이후 기존 요금표 적용"],
        ["전국 확장", "설계 가능", "지역 3~5개 노선에서 같은 게이트 재현 후 배치"],
    ], [42*mm, 34*mm, 92*mm], s["small"]))
    story.append(p("객관적 결론: 지금은 ‘거리 계산 구조를 만들 수 있는가’에는 예, ‘전국 요금을 바로 계산해도 되는가’에는 아니오입니다. 다음 성과는 코드를 더 많이 만드는 것이 아니라, 08번의 B/C 정류장과 5개 공백을 근거와 승인으로 A급 데이터로 승격시키는 것입니다.", s["danger"]))
    story.append(p("권장 다음 작업: ① 56개 정류장 방향 매칭 지도 검토 ② 최신 KTDB/지자체 링크로 255.23m 보완 ③ 55구간 기준 오차표 승인 ④ 동일 방식으로 의왕 다른 마을버스 2개 교차검증 ⑤ 통과 후 전국 자동 배치.", s["callout"]))
    doc.build(story, onFirstPage=page, onLaterPages=page)


def build_cheat_sheet() -> None:
    s = styles()
    priority = json.loads((BASE / "priority_master" / "priority_master_summary.json").read_text(encoding="utf-8"))
    directional = json.loads((BASE / "directional_stop_match" / "directional_stop_match_summary.json").read_text(encoding="utf-8"))
    doc = SimpleDocTemplate(str(CHEAT_PDF), pagesize=A4, rightMargin=15*mm, leftMargin=15*mm, topMargin=14*mm, bottomMargin=17*mm, title="08번 박사님 보고 컨닝페이퍼")
    story = [p("08번 박사님 보고용 컨닝페이퍼", s["title"]), p("김은찬 대표 발표 순서 · 2026-08-07", s["subtitle"]), Spacer(1, 5*mm)]
    scripts = [
        ("1. 한 문장 결론", "실제 08번 버스 56개 정류장을 공식 운행선 순서대로 만들고 KTDB 길이를 붙이는 구조는 성공했지만, 방향 링크와 공백 승인이 남아 요금 확정 전 단계입니다."),
        ("2. 무엇이 달라졌나", "예전에는 임의 3개 정류장과 최단경로를 봤고, 지금은 실제 노선ID 241397007의 56개 정류장·55개 구간을 사용합니다. 다익스트라가 임의 우회로를 고르지 못하게 공식 운행선 순서를 먼저 고정했습니다."),
        ("3. 핵심 숫자", f"공식 노선 18.445km, 시험 계산 18.201km, 전체 차이 {priority['safe_applied_vs_official_error_pct']:.2f}%. 박사님 CSV 링크 존재 범위 {priority['ktdb_csv_coverage_pct']:.2f}%, 엄격한 부분길이 검증 통과 {priority['verified_ktdb_accepted_shape_coverage_pct']:.2f}%."),
        ("4. 왜 아직 완성이 아닌가", f"링크가 없는 공식형상 예외가 {priority['gbis_exception_m']:.2f}m 있고, 정류장 방향 링크는 A {directional['grade_a']}개·B {directional['grade_b_review']}개·C {directional['grade_c']}개입니다. 전체 합계가 비슷해도 구간별 오류가 남을 수 있습니다."),
        ("5. 해결 방식", "없는 길을 임의 직선으로 확정하지 않습니다. 공식 운행선으로 임시 보완하고 예외표에 남긴 뒤, 최신 KTDB나 지자체 링크 근거가 생길 때만 승인 거리로 승격합니다."),
        ("6. DB 설명", "노드 CSV와 링크 CSV를 물리적으로 합친 것이 아니라 node_id와 F_NODE/T_NODE로 조인했습니다. 버스노선은 route_id, 정류장은 stop_id, 결과는 dataset_version_id로 연결해 재현합니다."),
        ("7. 다음 승인", "HTML 지도에서 B/C 정류장과 5개 공백을 확인하고 승인대장을 채운 뒤 재실행합니다. 그 다음 의왕 다른 마을버스 2개로 같은 결과가 재현되면 전국 확장합니다."),
    ]
    for title, body in scripts:
        story.extend([p(title, s["h2"]), p(body, s["callout"])])
    story.append(p("말하면 안 되는 표현", s["h2"]))
    story.append(p("‘정확도 98.67% 완성’이라고 말하지 않습니다. 정확한 표현은 ‘전체 노선 합계 차이 1.33%, 직접 검증 통과 38.60%, 나머지는 공식형상 fallback 검토 중’입니다.", s["danger"]))
    doc.build(story, onFirstPage=page, onLaterPages=page)


if __name__ == "__main__":
    build_main()
    build_cheat_sheet()
    print(MAIN_PDF)
    print(CHEAT_PDF)
