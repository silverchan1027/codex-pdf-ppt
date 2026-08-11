from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf" / "srs_implementation_comparison.pdf"


def register_fonts():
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


FONT = register_fonts()


def para(text, style):
    return Paragraph(text.replace("\n", "<br/>"), style)


def bullet(text, style):
    return Paragraph(f"- {text}", style)


def make_table(rows, widths, font_size=8.2):
    table = Table(rows, colWidths=widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), FONT),
                ("FONTSIZE", (0, 0), (-1, -1), font_size),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E9EEF7")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1F2937")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B8C0CC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def page_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT, 8)
    canvas.setFillColor(colors.HexColor("#6B7280"))
    canvas.drawString(18 * mm, 10 * mm, "KTDB Node-Link Bus Stop Distance Engine - Step 2 SRS Comparison")
    canvas.drawRightString(192 * mm, 10 * mm, str(doc.page))
    canvas.restoreState()


def build():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "TitleK",
        parent=styles["Title"],
        fontName=FONT,
        fontSize=23,
        leading=31,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#111827"),
        spaceAfter=12,
    )
    subtitle = ParagraphStyle(
        "SubtitleK",
        parent=styles["Normal"],
        fontName=FONT,
        fontSize=13,
        leading=19,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#374151"),
        spaceAfter=8,
    )
    h1 = ParagraphStyle(
        "H1K",
        parent=styles["Heading1"],
        fontName=FONT,
        fontSize=15,
        leading=21,
        textColor=colors.HexColor("#111827"),
        spaceBefore=10,
        spaceAfter=7,
    )
    body = ParagraphStyle(
        "BodyK",
        parent=styles["BodyText"],
        fontName=FONT,
        fontSize=9.2,
        leading=14.2,
        alignment=TA_LEFT,
        textColor=colors.HexColor("#1F2937"),
        spaceAfter=5,
    )

    story = []
    story.append(Spacer(1, 46 * mm))
    story.append(para("KTDB Node-Link 기반<br/>버스 정류장 거리 계산 엔진", title))
    story.append(para("SRS 대 실제 구현 비교 보고서", subtitle))
    story.append(para("SRS vs Implementation Comparison", subtitle))
    story.append(Spacer(1, 18 * mm))
    story.append(para("Version 0.1 - Step 2 comparison baseline", subtitle))
    story.append(para("공동 개발자 및 기술 리뷰어: Codex", subtitle))
    story.append(para("2026-07-28", subtitle))
    story.append(PageBreak())

    story.append(para("목차", h1))
    for item in [
        "0. 비교 목적",
        "1. 비교 대상 파일 확인 결과",
        "2. SRS 대 구현 비교표",
        "3. 현재 구현으로 확인 가능한 사항",
        "4. 현재 차이점 요약",
        "5. 수정 금지 항목",
        "6. 다음 단계에 필요한 자료",
        "7. 결론",
    ]:
        story.append(bullet(item, body))
    story.append(PageBreak())

    story.append(para("0. 비교 목적", h1))
    story.append(
        para(
            "본 문서는 프로젝트의 2단계 산출물이다. 요청된 목표는 SRS 문서와 실제 Python 구현을 비교하여 현재 구현, 목표 설계, 차이점을 정리하는 것이다. "
            "현재 저장소에는 SRS 문서와 src 구현 파일이 존재하지 않는다. 따라서 실제 알고리즘 일치 여부를 판단하지 않고, 비교 불가 상태를 명확히 기록한다.",
            body,
        )
    )
    for item in [
        "거리 정의, Projection Point, KDTree, Dijkstra 동작은 추측하지 않는다.",
        "문서 PDF 생성 스크립트는 거리 엔진 구현으로 간주하지 않는다.",
        "구현과 SRS가 추가되기 전에는 수정 제안을 확정하지 않는다.",
    ]:
        story.append(bullet(item, body))

    story.append(para("1. 비교 대상 파일 확인 결과", h1))
    rows = [
        ["대상", "기대 위치 또는 예시", "현재 확인 결과", "비교 가능 여부"],
        ["SRS", "SRS.md, docs/SRS.md, docs/srs/", "없음", "불가"],
        ["Python source", "src/, 엔진 *.py", "문서 PDF 생성 스크립트만 존재", "거리 엔진 구현 비교 불가"],
        ["README", "README.md", "없음", "불가"],
        ["requirements", "requirements.txt, pyproject.toml", "없음", "불가"],
        ["data schema", "data/, schemas/", "없음", "불가"],
        ["output spec", "결과 샘플 또는 명세", "PDF 산출물만 존재", "거리 결과 비교 불가"],
    ]
    story.append(make_table(rows, [28 * mm, 45 * mm, 50 * mm, 47 * mm]))

    story.append(PageBreak())
    story.append(para("2. SRS 대 구현 비교표", h1))
    rows = [
        ["비교 항목", "현재 구현", "목표 설계", "차이점"],
        ["전체 실행 흐름", "거리 계산 엔진 구현 없음", "SRS 미제공", "entrypoint, CLI, batch 처리 순서 확인 필요"],
        ["Bus Stop", "구현 없음", "SRS 미제공", "정류장 ID, 좌표계, 입력 컬럼 기준 확인 필요"],
        ["Representative Node", "구현 없음", "SRS 미제공", "대표 노드 선택 기준 확인 필요"],
        ["Projection Point", "구현 없음", "SRS 미제공", "링크 위 투영 방식과 생성 조건 확인 필요"],
        ["Access Distance", "구현 없음", "SRS 미제공", "정류장-네트워크 진입 거리 정의 확인 필요"],
        ["Network Distance", "구현 없음", "SRS 미제공", "Node-Link 그래프 최단거리 정의 확인 필요"],
        ["Egress Distance", "구현 없음", "SRS 미제공", "네트워크 이탈 지점-목적 정류장 거리 정의 확인 필요"],
        ["Distance Engine", "구현 없음", "SRS 미제공", "입력, 처리 단계, 결과 생성 책임 확인 필요"],
        ["BMS Distance", "구현 없음", "SRS 미제공", "BMS 거리와 계산 거리의 관계 확인 필요"],
        ["Distance Reference", "구현 없음", "SRS 미제공", "기준거리, 검증거리, 보정거리 우선순위 확인 필요"],
        ["KDTree 사용", "구현 없음", "SRS 미제공", "인덱싱 대상, 검색 반경, 후보 선정 기준 확인 필요"],
        ["Dijkstra 사용", "구현 없음", "SRS 미제공", "그래프 방향성, 가중치, 단절 처리, 캐싱 정책 확인 필요"],
        ["결과 생성", "거리 결과 생성 구현 없음", "SRS 미제공", "출력 포맷, 컬럼, 오류/검증 로그 기준 확인 필요"],
    ]
    story.append(make_table(rows, [33 * mm, 42 * mm, 32 * mm, 63 * mm], font_size=7.5))

    story.append(PageBreak())
    story.append(para("3. 현재 구현으로 확인 가능한 사항", h1))
    rows = [
        ["파일", "역할", "거리 엔진 관련성"],
        ["scripts/generate_project_structure_pdf.py", "1단계 구조 분석 PDF 생성", "없음"],
        ["docs/project_structure_analysis.md", "1단계 구조 분석 원본 문서", "도메인 분석 기준만 포함"],
        ["output/pdf/project_structure_analysis.pdf", "1단계 구조 분석 PDF", "도메인 분석 기준만 포함"],
    ]
    story.append(make_table(rows, [62 * mm, 58 * mm, 50 * mm]))

    story.append(para("4. 현재 차이점 요약", h1))
    rows = [
        ["구분", "현재 상태", "의미"],
        ["SRS 부재", "목표 설계가 문서화되어 있지 않음", "요구사항 기준으로 구현을 검증할 수 없음"],
        ["엔진 구현 부재", "src 또는 엔진 Python 코드가 없음", "실제 알고리즘을 검토할 수 없음"],
        ["입력 데이터 부재", "KTDB Node/Link, 정류장, OD/노선 순서 데이터 없음", "데이터 흐름과 컬럼 매핑 검증 불가"],
        ["출력 샘플 부재", "거리 계산 결과 파일 없음", "결과 컬럼, 단위, 검증 로직을 확인할 수 없음"],
    ]
    story.append(make_table(rows, [34 * mm, 68 * mm, 68 * mm], font_size=7.8))

    story.append(para("5. 수정 금지 항목", h1))
    for item in [
        "거리 정의",
        "Access Distance 산식",
        "Network Distance 산식",
        "Egress Distance 산식",
        "Projection Point 생성 방식",
        "Representative Node 선택 방식",
        "BMS Distance와 계산 거리의 우선순위",
        "KDTree 후보 탐색 기준",
        "Dijkstra 그래프 방향성 및 가중치 기준",
    ]:
        story.append(bullet(item, body))

    story.append(para("6. 다음 단계에 필요한 자료", h1))
    rows = [
        ["우선순위", "필요 자료", "이유"],
        ["1", "SRS 문서", "목표 설계와 거리 정의의 기준"],
        ["2", "src Python 구현", "실제 실행 흐름과 알고리즘 확인"],
        ["3", "입력 데이터 스키마 또는 샘플", "컬럼, 좌표계, ID 매핑 검증"],
        ["4", "결과 파일 샘플", "출력 포맷과 거리 단위 검증"],
        ["5", "requirements 또는 pyproject", "실행 환경과 의존성 검증"],
    ]
    story.append(make_table(rows, [25 * mm, 65 * mm, 80 * mm]))

    story.append(para("7. 결론", h1))
    story.append(
        para(
            "현재 저장소 기준으로는 SRS와 실제 거리 엔진 구현이 모두 존재하지 않아 실질적인 일치/불일치 판단은 할 수 없다. "
            "다만 비교 기준표를 먼저 작성했으므로, SRS와 Python 구현이 추가되면 전체 실행 흐름, 모듈 역할, 데이터 흐름, 함수 호출 관계, 거리 계산 알고리즘, Projection Point, KDTree, Dijkstra, 결과 생성 과정을 같은 표에 따라 즉시 검토할 수 있다.",
            body,
        )
    )

    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=16 * mm,
    )
    doc.build(story, onFirstPage=page_footer, onLaterPages=page_footer)


if __name__ == "__main__":
    build()
