from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
LOGO = ROOT / "assets" / "report" / "krri_logo.png"
OUTPUT = ROOT / "output" / "pdf" / "emv_bus_distance_calculator_analysis_report.pdf"


def register_font() -> str:
    candidates = [
        "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
        "/System/Library/Fonts/Supplemental/NotoSansGothic-Regular.ttf",
    ]
    for candidate in candidates:
        path = Path(candidate)
        if path.exists():
            pdfmetrics.registerFont(TTFont("Korean", str(path)))
            return "Korean"
    return "Helvetica"


FONT = register_font()


def p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text.replace("\n", "<br/>"), style)


def table(rows, widths):
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), FONT),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAF1F8")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#12335A")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#BAC5D1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return t


def footer(canvas, doc):
    canvas.saveState()
    if LOGO.exists():
        canvas.drawImage(str(LOGO), 18 * mm, 7 * mm, width=36 * mm, height=13 * mm, preserveAspectRatio=True, mask="auto")
    canvas.setFont(FONT, 8)
    canvas.setFillColor(colors.HexColor("#5B6778"))
    canvas.drawString(58 * mm, 10 * mm, "EMV Bus Distance Calculator Analysis")
    canvas.drawRightString(192 * mm, 10 * mm, str(doc.page))
    canvas.restoreState()


def build():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    styles = getSampleStyleSheet()
    title = ParagraphStyle("TitleK", parent=styles["Title"], fontName=FONT, fontSize=22, leading=30, alignment=TA_CENTER, textColor=colors.HexColor("#10243E"))
    subtitle = ParagraphStyle("SubtitleK", parent=styles["Normal"], fontName=FONT, fontSize=12, leading=18, alignment=TA_CENTER, textColor=colors.HexColor("#334155"))
    h1 = ParagraphStyle("H1K", parent=styles["Heading1"], fontName=FONT, fontSize=15, leading=21, textColor=colors.HexColor("#10243E"), spaceBefore=10, spaceAfter=6)
    body = ParagraphStyle("BodyK", parent=styles["BodyText"], fontName=FONT, fontSize=9.2, leading=14.2, alignment=TA_LEFT, textColor=colors.HexColor("#1F2937"), spaceAfter=5)
    bullet = ParagraphStyle("BulletK", parent=body, leftIndent=8, firstLineIndent=-8)

    story = []

    story.append(Spacer(1, 26 * mm))
    if LOGO.exists():
        story.append(Image(str(LOGO), width=80 * mm, height=28 * mm, kind="proportional"))
        story.append(Spacer(1, 18 * mm))
    story.append(p("EMV Bus Distance Calculator", title))
    story.append(p("프로젝트 전체 분석 최종 보고서", title))
    story.append(Spacer(1, 8 * mm))
    story.append(p("KTDB Node-Link 기반 버스 정류장 거리 계산 엔진 분석", subtitle))
    story.append(p("작성일: 2026-07-28", subtitle))
    story.append(PageBreak())

    story.append(p("1. 분석 범위", h1))
    story.append(p("본 보고서는 GitHub 저장소 EMV-Bus-Distance-Calculator를 대상으로 코드를 수정하지 않고 학습 단계만 수행한 결과다. 분석 순서는 프로젝트 구조, 실행 흐름, 거리 계산 알고리즘, 도메인 모델, SRS와 구현 비교, 실험 결과, 현재 프로젝트 상태 평가다.", body))

    story.append(p("2. 핵심 결론", h1))
    story.append(p("이 프로젝트는 KTDB Node-Link와 BMS 정류장 데이터를 이용해 버스 정류장 간 도로망 거리 계산을 실험하는 프로토타입이다. 대표 노드 방식과 Projection Point 방식을 비교하며, Projection Point 방식이 일부 구간에서 대표 노드 방식의 과대 산정을 줄이는 방향을 보인다.", body))
    story.append(p("다만 정식 SRS가 없고, 실험 파라미터가 코드에 고정되어 있으며, 현재 결과는 2개 구간뿐이다. 현재 상태는 운영 가능한 범용 거리 엔진보다는 핵심 아이디어 검증용 연구 프로토타입으로 보는 것이 정확하다.", body))

    story.append(p("3. 구조와 실행 흐름", h1))
    rows = [
        ["영역", "확인 내용"],
        ["소스", "load_data, matcher, graph_builder, shortest_path, distance_comparison, path_export, map_visualizer로 기능 분리"],
        ["데이터", "BMS CSV 4종, KTDB MOCT_NODE/MOCT_LINK Shapefile"],
        ["실행", "main.py에서 route_id 208000016, sequence 68-70을 고정 실험"],
        ["출력", "대표 노드/Projection 비교 CSV, 선택 경로 Link CSV, Folium HTML 지도"],
    ]
    story.append(table(rows, [35 * mm, 135 * mm]))

    story.append(p("4. 거리 계산 알고리즘", h1))
    story.append(p("대표 노드 방식은 최근접 Link의 F_NODE/T_NODE 중 정류장에 가까운 노드를 대표 Node로 선택한 뒤 대표 Node 간 Dijkstra 거리를 계산한다.", body))
    story.append(p("Projection Point 방식은 정류장을 Link geometry 위에 투영하고, 출발/도착 Link의 F_NODE/T_NODE 4개 조합을 모두 계산한다. 총거리는 출발부분거리 + Node 간 Dijkstra 거리 + 도착부분거리이며, 최소값을 선택한다. 동일 Link에 있는 두 정류장은 투영점 간 내부 거리 차이를 사용한다.", body))
    story.append(p("현재 구현은 KDTree를 사용하지 않는다. cKDTree import는 있지만 최근접 탐색은 GeoPandas sjoin_nearest()로 수행된다.", body))

    story.append(p("5. 도메인 모델", h1))
    rows = [
        ["도메인", "현재 구현상 의미"],
        ["Bus Stop", "BMS 정류장 ID, 이름, 좌표"],
        ["Representative Node", "최근접 Link의 F/T Node 중 더 가까운 Node"],
        ["Projection Point", "정류장을 최근접 Link 위로 투영한 지점"],
        ["Access/Network/Egress", "출발부분거리, NODE간거리, 도착부분거리 컬럼으로 표현"],
        ["BMS Distance", "GIS거리와 확정거리를 비교 기준으로 사용"],
    ]
    story.append(table(rows, [45 * mm, 125 * mm]))

    story.append(PageBreak())
    story.append(p("6. SRS와 구현 비교", h1))
    story.append(p("정식 SRS 문서는 저장소에서 확인되지 않았다. README의 목표와 비교하면 KTDB Node-Link 활용, Dijkstra 기반 거리 계산, 기존 GIS 거리 비교는 구현되어 있다. 그러나 범용 실행, 거리 정의 문서화, 방향성 정책, BMS 거리 우선순위, batch 실험 설계는 아직 부족하다.", body))

    story.append(p("7. 실험 결과", h1))
    rows = [
        ["구간", "BMS 확정거리(m)", "대표 노드 KTDB(m)", "Projection KTDB(m)", "개선량(m)"],
        ["성락교회 -> 도림마을금고", "460.0", "756.09", "635.63", "120.46"],
        ["도림마을금고 -> 문래우체국.문래예술공단", "810.0", "1358.61", "1350.86", "7.75"],
    ]
    story.append(table(rows, [58 * mm, 28 * mm, 28 * mm, 28 * mm, 28 * mm]))
    story.append(p("Projection Point 방식은 첫 번째 구간에서 눈에 띄게 개선되었으나 두 번째 구간에서는 여전히 BMS 확정거리 대비 차이가 크다. 이는 최단 도로거리와 실제 버스 운행거리/BMS 확정거리의 기준 차이, 링크 매칭 차이, 방향성/노선 경유 링크 미반영 가능성을 시사한다.", body))

    story.append(p("8. 현재 프로젝트 상태 평가", h1))
    for item in [
        "강점: 실제 데이터 기반 실험, Projection Point 개선 방향, Dijkstra 경로 CSV/HTML 시각화",
        "한계: SRS 부재, 하드코딩된 실험 범위, UTF-16 requirements, KDTree 미사용, 양방향 그래프 처리, 표본 부족, 자동 테스트 부재",
        "판단: 연구/검증용 프로토타입으로는 좋은 출발점이나, 운영형 거리 엔진으로 발전하려면 SRS와 batch 검증이 먼저 필요",
    ]:
        story.append(p(f"- {item}", bullet))

    story.append(p("9. 다음 단계", h1))
    for item in [
        "SRS 작성: 거리 정의, 입력/출력, 예외 처리, 비교 기준 명시",
        "데이터 사전 작성: BMS/KTDB 컬럼 의미와 좌표계 명시",
        "실험 설정 파일화: route_id, sequence range, output path",
        "다구간 batch 실험: 최소 수십~수백 구간 비교",
        "방향성 정책 검토: KTDB ONEWAY, BMS 링크, 노선 방향 적용 여부",
    ]:
        story.append(p(f"- {item}", bullet))

    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=22 * mm,
    )
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    build()
