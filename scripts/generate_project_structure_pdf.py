from pathlib import Path
import textwrap

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf" / "project_structure_analysis.pdf"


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
    text = text.replace("\n", "<br/>")
    return Paragraph(text, style)


def bullet(text, style):
    return Paragraph(f"- {text}", style)


def make_table(rows, widths):
    table = Table(rows, colWidths=widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), FONT),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E9EEF7")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1F2937")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B8C0CC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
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
    canvas.drawString(18 * mm, 10 * mm, "KTDB Node-Link Bus Stop Distance Engine - Step 1 Structure Analysis")
    canvas.drawRightString(192 * mm, 10 * mm, str(doc.page))
    canvas.restoreState()


def build():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "TitleK",
        parent=styles["Title"],
        fontName=FONT,
        fontSize=24,
        leading=32,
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
    h2 = ParagraphStyle(
        "H2K",
        parent=styles["Heading2"],
        fontName=FONT,
        fontSize=12,
        leading=17,
        textColor=colors.HexColor("#1F2937"),
        spaceBefore=8,
        spaceAfter=5,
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
    small = ParagraphStyle(
        "SmallK",
        parent=body,
        fontSize=8.2,
        leading=12.2,
        textColor=colors.HexColor("#374151"),
    )
    code = ParagraphStyle(
        "CodeK",
        parent=body,
        fontName=FONT,
        fontSize=8,
        leading=11,
        leftIndent=6,
        backColor=colors.HexColor("#F3F4F6"),
        borderPadding=6,
    )

    story = []
    story.append(Spacer(1, 46 * mm))
    story.append(para("KTDB Node-Link 기반<br/>버스 정류장 거리 계산 엔진", title))
    story.append(para("프로젝트 구조 분석서", subtitle))
    story.append(para("Project Structure Analysis", subtitle))
    story.append(Spacer(1, 18 * mm))
    story.append(para("Version 0.1 - Step 1 baseline review", subtitle))
    story.append(para("공동 개발자 및 기술 리뷰어: Codex", subtitle))
    story.append(para("2026-07-28", subtitle))
    story.append(PageBreak())

    story.append(para("목차", h1))
    for item in [
        "0. 문서 목적",
        "1. 프로젝트 식별 정보",
        "2. 현재 파일 구조",
        "3. 요청 기준별 확인 결과",
        "4. Git 구조",
        "5. 도메인 기준 구조 초안",
        "6. 예상 시스템 구성 - 분석 기준용",
        "7. 2단계 코드 분석 시 확인할 항목",
        "8. SRS 대 구현 비교 기준",
        "9. 현재 결론",
    ]:
        story.append(bullet(item, body))
    story.append(PageBreak())

    story.append(para("0. 문서 목적", h1))
    story.append(
        para(
            "본 문서는 \"국토부 KTDB Node-Link 기반 버스 정류장 거리 계산 엔진\" 프로젝트의 1단계 산출물이다. "
            "사용자가 지정한 분석 순서에 따라 README, docs, SRS, src, data 구조, output, requirements, git 구조를 먼저 확인했다. "
            "현재 작업 디렉터리에는 Git 저장소 외 프로젝트 파일이 존재하지 않으므로, 본 문서는 현재 확인 가능한 구조를 기준으로 초기 상태를 기록한다.",
            body,
        )
    )
    for item in [
        "기존 거리 정의를 임의로 변경하지 않는다.",
        "구현이 없는 항목은 추측하지 않는다.",
        "SRS와 구현 비교는 구현 파일이 추가된 뒤 수행한다.",
        "향후 수정은 기존 설계 철학과 거리 정의를 유지하는 범위에서만 진행한다.",
    ]:
        story.append(bullet(item, body))

    story.append(para("1. 프로젝트 식별 정보", h1))
    rows = [
        ["항목", "내용"],
        ["프로젝트명", "KTDB Node-Link 기반 버스 정류장 거리 계산 엔진"],
        ["로컬 경로", "/Users/kimeunchan/Documents/codex-pdf-ppt"],
        ["GitHub 저장소", "https://github.com/silverchan1027/codex-pdf-ppt"],
        ["Visibility", "Public"],
        ["기본 브랜치", "main"],
        ["현재 커밋", "a91dc37 Initial commit"],
        ["현재 상태", "로컬 main이 origin/main과 동기화됨"],
    ]
    story.append(make_table(rows, [42 * mm, 128 * mm]))

    story.append(para("2. 현재 파일 구조", h1))
    story.append(para("분석 시작 시점에는 .git/ 외 프로젝트 파일이 존재하지 않았다. 아래 구조는 본 문서 생성을 위해 추가된 산출물 디렉터리를 포함한다.", body))
    tree = """/Users/kimeunchan/Documents/codex-pdf-ppt
├── .git/
├── docs/
│   └── project_structure_analysis.md
├── output/
│   └── pdf/
├── scripts/
│   └── generate_project_structure_pdf.py
└── tmp/
    └── pdfs/"""
    story.append(para(tree, code))

    story.append(PageBreak())
    story.append(para("3. 요청 기준별 확인 결과", h1))
    rows = [
        ["분석 대상", "현재 상태", "판단"],
        ["README", "없음", "프로젝트 개요와 실행 방법 문서 필요"],
        ["docs", "본 문서 생성 전 없음", "도메인/SRS/설계 문서 체계 필요"],
        ["SRS", "없음", "요구사항 명세서 작성 또는 제공 필요"],
        ["src", "없음", "Python 구현 분석 불가"],
        ["data", "없음", "KTDB Node/Link, 정류장, 노선 입력 데이터 구조 필요"],
        ["output", "본 문서 생성 전 없음", "거리 계산 결과물 표준 구조 필요"],
        ["requirements", "없음", "Python 의존성 정의 필요"],
        ["git 구조", "존재", "main, origin/main, public remote 확인"],
    ]
    story.append(make_table(rows, [30 * mm, 55 * mm, 85 * mm]))

    story.append(para("4. Git 구조", h1))
    rows = [
        ["항목", "내용"],
        ["저장소 초기화", "완료"],
        ["원격 저장소", "origin"],
        ["원격 URL", "https://github.com/silverchan1027/codex-pdf-ppt.git"],
        ["브랜치", "main"],
        ["커밋 이력", "Initial commit 1개"],
        ["추적 관계", "main...origin/main"],
    ]
    story.append(make_table(rows, [42 * mm, 128 * mm]))
    story.append(PageBreak())

    story.append(para("5. 도메인 기준 구조 초안", h1))
    story.append(para("아래 항목은 사용자가 지정한 핵심 도메인이다. 현재 구현이 없으므로 정의를 확정하지 않고, 향후 SRS와 코드가 채워졌을 때 반드시 비교해야 할 기준 항목으로 기록한다.", body))
    rows = [
        ["도메인", "현재 구현 상태", "향후 확인할 내용"],
        ["Bus Stop", "없음", "정류장 ID, 좌표계, 정류장명, 노선별 순서 포함 여부"],
        ["Representative Node", "없음", "정류장을 대표하는 KTDB 노드 선택 기준"],
        ["Projection Point", "없음", "정류장을 링크 위에 투영하는 방식과 생성 조건"],
        ["Access Distance", "없음", "정류장에서 네트워크 진입 지점까지의 거리 정의"],
        ["Network Distance", "없음", "Node-Link 그래프 위 최단거리 정의"],
        ["Egress Distance", "없음", "네트워크 이탈 지점에서 목적 정류장까지 거리 정의"],
        ["Distance Engine", "없음", "입력, 처리 단계, 결과 생성 책임"],
        ["BMS Distance", "없음", "BMS 제공 거리와 계산 거리의 관계"],
        ["Distance Reference", "없음", "기준거리, 검증거리, 보정거리의 우선순위"],
    ]
    story.append(make_table(rows, [38 * mm, 34 * mm, 98 * mm]))
    story.append(para("주의: Access/Network/Egress의 합산 방식, Projection Point의 링크 분할 여부, Representative Node 선택 기준은 구현과 SRS가 제공된 뒤 확인한다.", small))

    story.append(para("6. 예상 시스템 구성 - 분석 기준용", h1))
    story.append(para("위 구성은 구현을 요구하거나 변경하는 설계가 아니라, 향후 분석을 누락 없이 수행하기 위한 리뷰 프레임이다.", body))
    flow = """input data
  ├── KTDB nodes
  ├── KTDB links
  ├── bus stops
  └── route/sequence or OD pairs

preprocessing
  ├── coordinate normalization
  ├── node/link graph build
  ├── stop-link matching
  ├── projection point generation
  └── representative node assignment

distance engine
  ├── access distance calculation
  ├── network distance calculation
  ├── egress distance calculation
  ├── Dijkstra shortest path
  └── result aggregation

outputs
  ├── distance table
  ├── route/leg distance table
  ├── debug matching table
  └── validation report"""
    story.append(para(flow, code))

    story.append(PageBreak())
    story.append(para("7. 2단계 코드 분석 시 확인할 항목", h1))
    rows = [
        ["분석 항목", "확인할 세부 내용"],
        ["전체 실행 흐름", "entrypoint, CLI, config, batch 처리 순서"],
        ["각 모듈 역할", "파일별 책임, 도메인 경계, 입출력"],
        ["데이터 흐름", "raw input에서 final output까지 컬럼/객체 이동"],
        ["함수 호출 관계", "주요 함수의 호출 그래프"],
        ["거리 계산 알고리즘", "Access + Network + Egress 분해 방식"],
        ["Projection Point 생성", "최근접 링크 탐색, 수선의 발, 링크 외부 처리"],
        ["KDTree 사용", "인덱싱 대상, 검색 반경, 후보 링크/노드 선택"],
        ["Dijkstra 사용", "그래프 방향성, 가중치, 단절 처리, 캐싱"],
        ["결과 생성", "파일 포맷, 컬럼, 정렬, 검증 로그"],
    ]
    story.append(make_table(rows, [45 * mm, 125 * mm]))

    story.append(para("8. SRS 대 구현 비교 기준", h1))
    rows = [
        ["항목", "현재 구현", "목표 설계", "차이점"],
        ["거리 정의", "구현 파일 확인 후 작성", "SRS 기준 작성", "불일치 여부"],
        ["Projection Point", "구현 파일 확인 후 작성", "SRS 기준 작성", "불일치 여부"],
        ["Representative Node", "구현 파일 확인 후 작성", "SRS 기준 작성", "불일치 여부"],
        ["KDTree 후보 탐색", "구현 파일 확인 후 작성", "SRS 기준 작성", "불일치 여부"],
        ["Dijkstra 최단거리", "구현 파일 확인 후 작성", "SRS 기준 작성", "불일치 여부"],
        ["결과 컬럼", "구현 파일 확인 후 작성", "SRS 기준 작성", "불일치 여부"],
    ]
    story.append(make_table(rows, [38 * mm, 44 * mm, 44 * mm, 44 * mm]))
    story.append(para("구현과 목표 설계가 다른 부분은 즉시 수정하지 않는다. 반드시 현재 구현, 목표 설계, 차이점을 먼저 문서화한 뒤 수정 여부를 사용자와 확인한다.", body))

    story.append(para("9. 현재 결론", h1))
    story.append(
        para(
            "현재 프로젝트는 Git/GitHub 초기화가 완료된 초기 저장소 상태이다. 아직 README, SRS, Python 코드, 데이터, 요구사항 파일이 존재하지 않으므로 거리 계산 엔진의 실제 실행 흐름이나 알고리즘 구현은 분석할 수 없다. "
            "다음 단계는 SRS와 실제 Python 소스, 샘플 데이터 또는 데이터 스키마를 저장소에 추가한 뒤 2단계 분석 문서를 작성하는 것이다.",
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
