from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf" / "emv_distance_presentation_cheat_sheet.pdf"


def font_path() -> str:
    candidates = [
        "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
        "/System/Library/Fonts/Supplemental/NotoSansGothic-Regular.ttf",
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    raise FileNotFoundError("한글 PDF 폰트를 찾지 못했습니다.")


FONT = "KoreanCheat"
pdfmetrics.registerFont(TTFont(FONT, font_path()))


def para(text, style):
    return Paragraph(text, style)


def box(title, body, title_style, body_style, color="#EAF1F8"):
    content = [
        [para(title, title_style)],
        [para(body, body_style)],
    ]
    table = Table(content, colWidths=[174 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), colors.HexColor(color)),
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#94A3B8")),
        ("LINEBELOW", (0, 0), (0, 0), 0.5, colors.HexColor("#94A3B8")),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return KeepTogether([table, Spacer(1, 3 * mm)])


def build():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    title = ParagraphStyle(
        "Title", fontName=FONT, fontSize=19, leading=27,
        alignment=TA_CENTER, textColor=colors.HexColor("#10243E"),
    )
    subtitle = ParagraphStyle(
        "Subtitle", fontName=FONT, fontSize=10, leading=15,
        alignment=TA_CENTER, textColor=colors.HexColor("#475569"),
    )
    heading = ParagraphStyle(
        "Heading", fontName=FONT, fontSize=12.5, leading=18,
        textColor=colors.HexColor("#10243E"), spaceAfter=2,
    )
    body = ParagraphStyle(
        "Body", fontName=FONT, fontSize=9.4, leading=14.2,
        alignment=TA_LEFT, textColor=colors.HexColor("#1F2937"),
    )
    small = ParagraphStyle(
        "Small", fontName=FONT, fontSize=8.1, leading=12,
        textColor=colors.HexColor("#334155"),
    )
    cue = ParagraphStyle(
        "Cue", fontName=FONT, fontSize=10.2, leading=15.5,
        textColor=colors.HexColor("#0F5132"),
    )

    story = [
        para("EMV 버스 거리 엔진 발표 컨닝페이퍼", title),
        para("김은찬 대표 발표용 - 박사님께는 최종 연구보고서 PDF 별도 제출", subtitle),
        Spacer(1, 5 * mm),
        box(
            "① 첫 문장 - 20초",
            "<b>“이번 연구는 KTDB Node-Link로 버스 정류장 사이 거리를 계산하고, BMS 확정거리와 비교한 프로젝트입니다. 처음에는 지정 두 구간의 적합성이 61.82%와 33.23%였지만, 원인을 찾아 97.39%와 97.50%까지 개선했습니다.”</b>",
            heading, cue, "#DCFCE7",
        ),
        box(
            "② 무엇이 문제였나 - 40초",
            "거리 계산식이나 Dijkstra가 틀린 것이 아니었습니다. 같은 정류장에 좌표 이력이 여러 개 있는데 기존 코드는 CSV의 마지막 행을 무조건 선택했습니다. 그 결과 실제 위치와 약 300m 다른 좌표가 선택될 수 있었고, 계산기는 잘못된 출발점에서 정상적으로 긴 거리를 계산하고 있었습니다.",
            heading, body,
        ),
        box(
            "③ 무엇을 바꿨나 - 40초",
            "정류장별 이력을 다시 펼쳐 유효한 링크아이디가 있는 좌표를 후보로 만들고, 그 좌표를 KTDB Link에 다시 투영했습니다. Node-Link 원본, Projection 공식, Dijkstra 계산식은 바꾸지 않았습니다. 쉽게 말하면 내비게이션은 그대로 두고 잘못 찍힌 출발지와 도착지를 바로잡은 것입니다.",
            heading, body,
        ),
    ]

    result_rows = [
        ["구간", "BMS", "기존", "개선", "적합성"],
        ["68→69", "460m", "635.63m", "448.01m", "97.39%"],
        ["69→70", "810m", "1,350.86m", "830.28m", "97.50%"],
    ]
    result_table = Table(result_rows, colWidths=[28*mm, 28*mm, 36*mm, 36*mm, 36*mm], repeatRows=1)
    result_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), FONT),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DBEAFE")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#94A3B8")),
        ("ALIGN", (1, 1), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.extend([
        para("④ 핵심 결과 - 숫자는 이것만 기억", heading),
        result_table,
        Spacer(1, 3 * mm),
        box(
            "⑤ 우연히 숫자만 맞춘 것은 아닌가 - 35초",
            "BMS 확정거리는 후보를 고르는 데 사용하지 않고 계산이 끝난 뒤 채점에만 사용했습니다. 또한 앞뒤 67→73의 연속 6개 구간도 모두 적합성 80%를 통과했습니다. 그래서 지정 두 구간만 정답에 맞춘 결과는 아니라고 판단했습니다.",
            heading, body, "#FEF3C7",
        ),
        box(
            "⑥ 결론 - 30초",
            "<b>“지정 구간은 1차 성공으로 판단합니다. 다만 전체 18구간에서는 단순 이력 선택 규칙이 8구간만 통과했고 지하도로 오매칭도 발견됐습니다. 따라서 전체 적용은 조건부 보류하고, 버스 이용 불가 도로 제외와 노선 연속성 검증을 다음 단계로 진행하겠습니다.”</b>",
            heading, cue, "#DCFCE7",
        ),
        PageBreak(),
        para("질문을 받았을 때 바로 보는 답변", title),
        Spacer(1, 5 * mm),
        box(
            "Q1. Node-Link를 더 추가한 것인가요?",
            "<b>아닙니다.</b> 같은 KTDB Node-Link를 사용했습니다. 달라진 것은 정류장 이력 중 어떤 좌표를 계산 입력으로 선택했는가입니다.",
            heading, body,
        ),
        box(
            "Q2. 정확도가 왜 갑자기 크게 올랐나요?",
            "기존 좌표가 실제 정류장 위치와 약 300m 차이 날 수 있어 다른 도로에서 계산을 시작했습니다. 좌표와 Link 매칭을 바로잡으면서 불필요한 우회가 제거됐습니다.",
            heading, body,
        ),
        box(
            "Q3. 97%가 과적합 아닌가요?",
            "BMS 확정거리는 경로 선택에 넣지 않았고 최종 평가에만 사용했습니다. 최근접 1순위 Link 결과가 97%였으며 인접 6개 구간도 모두 80%를 통과했습니다.",
            heading, body,
        ),
        box(
            "Q4. 그러면 바로 전체 노선에 적용할 수 있나요?",
            "<b>아직 아닙니다.</b> 18개 구간 확대검증에서 지하도로를 가장 가까운 Link로 고르는 반례가 나왔습니다. 지정 구간은 성공했지만 전체 엔진은 조건부 보류 상태입니다.",
            heading, body,
        ),
        box(
            "Q5. 다음 개발은 무엇인가요?",
            "정류장 이력 후보를 한 개씩 고르지 않고 노선 순서 전체로 평가합니다. 지하·고가·평행도로를 구분하고 BMS GIS Link와 KTDB Link의 공간 관계도 함께 사용합니다.",
            heading, body,
        ),
        box(
            "Q6. 현재 GitHub에 들어가는 코드는 무엇인가요?",
            "candidate_explorer.py와 history_selection_validation.py 두 검증 파일입니다. 기존 main.py에는 아직 합치지 않았으며, 추가 검증 후 정식 로직으로 통합할 예정입니다.",
            heading, body,
        ),
        box(
            "절대 말하면 안 되는 표현",
            "“전체 엔진 정확도가 97%입니다.” 또는 “모든 노선에 적용 가능합니다.”라고 말하면 안 됩니다. 정확한 표현은 <b>“지정 구간과 인접 구간에서 목표를 통과했으며, 전체 적용은 추가 검증 중입니다.”</b>입니다.",
            heading, body, "#FEE2E2",
        ),
        para(
            "마지막 기억법: <b>문제는 계산식이 아니라 입력 좌표 → 지정 구간 97% 성공 → 전체 적용은 지하도로 반례 때문에 보류</b>",
            cue,
        ),
    ])

    doc = SimpleDocTemplate(
        str(OUTPUT), pagesize=A4,
        leftMargin=18*mm, rightMargin=18*mm,
        topMargin=16*mm, bottomMargin=16*mm,
        title="EMV 버스 거리 엔진 발표 컨닝페이퍼",
        author="김은찬",
    )
    doc.build(story)


if __name__ == "__main__":
    build()
