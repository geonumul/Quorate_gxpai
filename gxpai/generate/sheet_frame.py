"""도곽·그리드·표제란. 생성한 평면을 **도면처럼** 만든다.

신규 2026-07-30. **2026-07-31 예건사 서식으로 갈아엎었다.**

## 왜 갈아엎었나

처음 판은 979 병원 도면 한 장에서 읽은 칸 이름을 썼다(관찰기록 027).
그 뒤 발주처(예건사) DXF 98개에서 제목란 **274벌**을 전수 조사했고
(`90_임시작업/0728분석_2026-07-29/out/도곽_조사.md`, 431줄)
**274벌이 전부 같은 서식**이라는 것이 나왔다. 시설 23곳이 한 서식을 쓴다.
한 장에서 읽은 것보다 274벌에서 읽은 것이 낫다. 그래서 이쪽으로 옮겼다.

대표님이 "도곽 같은 것도 우리 그동안 본 도면에 많았잖아. 그거 가져다 쓰면 돼"
라고 하셨고 예건사도 발주처라 써도 된다고 확인해 주셨다.

## 무엇이 달라졌나

    항목        예전(979 한 장)        지금(예건사 274벌)
    제목란      우측 하단 120x60      우측 전체 세로 띠 80x558
    여백        사방 10 균일          왼쪽 30(제본) / 나머지 18
    칸 이름     영문 한 줄            **한글 위 영문 아래 두 줄**
    축척        한 줄                 **`A1 :` `A3 :` 두 줄**
    칸          3줄 + 개정표          13칸 + 개정 3줄
    중심 표시   없음                  있음(가장자리 눈금 상3 하3 좌3)

## 좌표 체계 - A1 mm 하나로 통일한다

아래 상수는 **전부 A1 용지 mm** 이고 좌하단이 (0,0) 이다.
실측 출처는 `90_임시작업/_도곽/예건사_도곽_A1.dxf` 의 선·글자 63개다.
지어낸 수는 없다.

다른 용지는 **A1 을 배율로 줄인 것**이다(`paper_factor`).
조사에서 A3 판과 A1 판을 겹쳐 보니 0.4994 배로 정확히 포개졌다.
420/841 = 0.49941 이 그 값이다. 그래서 도곽 정의는 **한 벌만** 있으면 된다.

    월드 좌표 = 원점 + A1좌표 x paper_factor(용지) x 축척분모

## 축척에서 글자 높이를 파생시킨다

박아 놓은 상수를 걷어냈다. 설계사 사내 CAD 표준표가 이렇다.

    실명 = S x 1.8~2.0      일반문자 = S x 1.5
    도면타이틀 = S x 3      줄간격 = 글자높이 x 2.0

`text_heights(S)` 가 이걸 낸다. 축척을 바꾸면 글자 높이가 따라 바뀐다.

## 템플릿 DXF 를 줄 수도 있다 - 다만 기본은 아니다

이 저장소는 **고객 도면을 커밋하지 않는다**(`data/`, `output/` 이 git-ignore).
그래서 치수 체계(숫자)만 코드에 넣고, DXF 파일 자체는 저장소 밖에 둔다.
`SheetFrameSpec.template_dxf` 에 **경로**를 주면 그 파일의 도곽을 읽어 쓰고,
안 주면 아래 좌표로 직접 그린다. **템플릿 없이도 도면이 나오는 쪽이 기본이다.**

템플릿에서 도곽을 찾을 때 **블록 이름으로 찾지 않는다.**
조사에서 이름이 `x-form` `X_FORM` `X-FORM` `MAIN_FORM` `x-sheet` `xr_form`
`종근당 sheet` 로 제각각이었고, 이름으로 거르다가 두 파일을 통째로 놓친 적이 있다.
**안에 든 칸 이름 개수와 크기로 판정한다**(`_score_labels`).

## 하지 않는 것 - 이건 그대로 지킨다

- 표제란 값을 **만들어 넣지 않는다.** 비면 빈 칸으로 그린다.
  `NO.` 를 우리가 `0` 으로 채우면 승인본이라고 말하는 것이 된다.
- 도곽 크기를 평면에 맞춰 늘리지 않는다. **평면이 도곽을 넘으면 알린다.**
  실제 설계는 그때 축척을 바꾸거나 도면을 나눈다.
- 축척은 계산해서 넣는다(`fit_scale`). `1/100` 이라 적고 1/80 로 그리면
  도면이 거짓말을 한다.

## 개정 이력을 **아래에서 위로** 쌓는다

예건사 서식이 이미 그렇게 생겼다. 머리글(`NO.|DATE|REVISION`)이 y 234~243 로
맨 아래고, 개정 3줄이 그 **위로** 243/253/263 에 쌓인다.
개정 번호가 문자 -> 숫자로 간다(`A` `B` 검토용 -> `0` `1` 승인용).
이 순서를 코드가 강제하지 않는다 - 발주처가 주는 대로 그린다.
칸이 3줄뿐이라 4개 넘게 주면 알린다(서식을 늘리지 않는다).
"""
from __future__ import annotations

from dataclasses import dataclass, field

# 용지(mm). 가로 방향.
PAPER: dict[str, tuple[float, float]] = {
    "A4": (297.0, 210.0),
    "A3": (420.0, 297.0),
    "A2": (594.0, 420.0),
    "A1": (841.0, 594.0),
    "A0": (1189.0, 841.0),
}
# 실제로 쓰는 축척. 이 중에서 고른다(임의의 수를 만들지 않는다).
# 조사 274벌에서 나온 값 전부를 담았다. 75/125/600/1000 이 우리 목록에 없었다.
# 1/5 도 2벌 나왔지만 표만 있는 시트(설계개요)라 평면 축척이 아니다 - 뺐다.
# 20/30/80 은 도면에 없었지만 남긴다. 작은 방 상세는 그 축척으로 그린다.
SCALES: tuple[int, ...] = (20, 30, 50, 75, 80, 100, 125, 150, 200, 250, 300,
                           400, 500, 600, 1000)

# ── 축척에서 파생하는 글자 높이 배수 ──────────────────────────────────────
# 설계사 사내 CAD 표준표. **축척분모 S 의 배수**다.
# 종이 위에서 실명이 1.8~2.0mm 로 보이게 하려면 1/100 도면에서 190mm 로 쓴다.
TXT_ROOM_NAME_F = 1.9       # 실명 (표준표 1.8~2.0 의 가운데)
TXT_GENERAL_F = 1.5         # 일반문자 (치수·주기)
TXT_DRAWING_TITLE_F = 3.0   # 도면타이틀
LINE_SPACING_F = 2.0        # 줄간격 = 글자높이 x 2.0
# 축선 이름. 표준표에 항목이 없어 실명과 같은 크기로 둔다.
# 지어낸 값이 아니라 **표에 없어서 실명을 빌린 것**이다. 확인 필요.
TXT_AXIS_F = 1.9


@dataclass(frozen=True)
class TextHeights:
    """축척분모에서 파생한 글자 높이(월드 mm). `text_heights()` 가 만든다."""
    scale_denom: float
    room_name: float
    general: float
    drawing_title: float
    axis: float

    def spacing(self, height: float) -> float:
        """줄간격 = 글자높이 x 2.0."""
        return height * LINE_SPACING_F


def text_heights(scale_denom: float) -> TextHeights:
    """축척분모 S 에서 글자 높이를 낸다. **박아 놓은 상수를 쓰지 않는다.**

    축척을 두 배로 하면 글자도 두 배가 된다. 종이 위 크기는 그대로다.
    """
    s = float(scale_denom)
    return TextHeights(scale_denom=s,
                       room_name=TXT_ROOM_NAME_F * s,
                       general=TXT_GENERAL_F * s,
                       drawing_title=TXT_DRAWING_TITLE_F * s,
                       axis=TXT_AXIS_F * s)


# ── 예건사 도곽 치수 (A1 용지 mm, 좌하단 0,0). 전부 실측 ──────────────────
A1_W, A1_H = 841.0, 594.0
# 도면 영역. 왼쪽 여백 30 은 **제본 여유**다. 나머지는 18.
A1_AREA = (30.0, 18.0, 743.0, 576.0)
# 제목란 띠. 우측 전체 세로. 폭 80, 높이 558.
A1_TITLE = (743.0, 18.0, 823.0, 576.0)

# 제목란 칸 선. (x0, y0, x1, y1). 실측 그대로 옮겼다.
A1_TITLE_LINES: tuple[tuple[float, float, float, float], ...] = (
    (743.0, 530.14, 823.0, 530.14),   # 공사명 / 주석
    (743.0, 273.0, 823.0, 273.0),     # 주석 / 개정 3줄
    (743.0, 263.0, 823.0, 263.0),
    (743.0, 253.0, 823.0, 253.0),
    (743.0, 243.0, 823.0, 243.0),     # 개정 3줄 / 머리글
    (743.0, 234.0, 823.0, 234.0),     # 머리글 / 협동설계
    (755.0, 234.0, 755.0, 273.0),     # 개정표 세로선 NO.|DATE
    (770.0, 234.0, 770.0, 273.0),     # 개정표 세로선 DATE|REVISION
    (743.0, 203.0, 823.0, 203.0),     # 협동설계 / 로고 자리
    (743.0, 123.0, 823.0, 123.0),     # 로고 자리 / 도면명
    (743.0, 83.0, 823.0, 83.0),       # 도면명 / 제도·축척
    (743.0, 68.0, 783.0, 68.0),       # 제도 / 심사 (축척 칸은 안 자른다)
    (743.0, 53.0, 823.0, 53.0),       # 심사 / 승인, 축척 / 날짜
    (783.0, 38.0, 783.0, 83.0),       # 제도·심사·승인 | 축척·날짜
    (743.0, 38.0, 823.0, 38.0),       # 승인·날짜 / 도면번호
    (743.0, 18.0, 823.0, 18.0),       # 도면번호 바닥
)

# 중심 표시(가장자리 눈금). 도면 영역을 4등분한 자리에 5mm 짜리 눈금.
# 오른쪽은 제목란이 차지해서 없다.
A1_CENTER_MARKS: tuple[tuple[float, float, float, float], ...] = (
    (208.25, 576.0, 208.25, 581.0), (386.5, 576.0, 386.5, 581.0),
    (564.75, 576.0, 564.75, 581.0),
    (208.25, 18.0, 208.25, 13.0), (386.5, 18.0, 386.5, 13.0),
    (564.75, 18.0, 564.75, 13.0),
    (30.0, 157.5, 25.0, 157.5), (30.0, 297.0, 25.0, 297.0),
    (30.0, 436.5, 25.0, 436.5),
)

# 개정 3줄. **아래에서 위로.** 바닥 y 와 칸 높이.
A1_REV_ROW_Y: tuple[float, ...] = (243.0, 253.0, 263.0)
A1_REV_ROW_H = 10.0
# 개정 삼각형(개정 표시 기호). 밑변 좌우와 꼭지, 줄 바닥 기준 상대 좌표.
A1_REV_TRI = ((745.6, 1.7), (753.4, 1.7), (749.5, 8.45))
# 개정표 머리글 - 실측 좌표(칸 가운데가 아니다. 원도가 그렇게 생겼다)
A1_REV_HEAD = (("NO.", 746.97), ("DATE", 758.88), ("REVISION", 790.25))
A1_REV_HEAD_Y = 237.5
# 개정 값 x. NO. 는 삼각형 안, 나머지는 칸 가운데.
A1_REV_VAL_X = (749.5, 762.5, 796.5)

# 글자 높이(A1 용지 mm). 실측.
A1_LABEL_H = 2.0       # 칸 이름 (한글·영문 둘 다)
A1_VALUE_H = 3.5       # 값. 발주처가 박아 넣은 `2020.07.` 이 3.5 였다
A1_SCALE_H = 4.0       # `A1 :` `A3 :` 접두. 실측
A1_NOTE_H = 2.5        # 주석 본문. 실측 근거 없음 - 값 3.5 보다 작게 잡았다
A1_SCALE_VAL_X = 793.0  # 축척 값을 접두 오른쪽에 놓는다


@dataclass(frozen=True)
class TitleCell:
    """제목란 칸 하나. 좌표는 전부 A1 용지 mm, 좌하단 (0,0).

    `lab_ko_y` `lab_en_y` 는 **실측**이다. 규칙으로 만들지 않았다 -
    칸마다 미묘하게 다르고(대부분 칸윗선-4.5 인데 공사명은 -6.0, 주석은 -8.64)
    규칙으로 뭉개면 원도와 어긋난다.

    `val_y` 는 **우리가 정한 것**이다. 발주처 도면은 값이 블록 밖 모델스페이스에
    떠 있어서 서식에 값 자리가 없다. 실측 근거가 있는 건 날짜 칸 하나뿐이라
    (`2020.07.` 가 칸바닥+2.58) 작은 칸은 칸바닥+2.6, 큰 칸은 빈 자리 가운데로 뒀다.
    """
    key: str            # TitleBlock 의 속성 이름. "" 면 값 없는 칸
    ko: str             # 칸 이름 한글
    en: str             # 칸 이름 영문
    x0: float
    y0: float
    x1: float
    y1: float
    lab_x: float
    lab_ko_y: float
    lab_en_y: float
    val_y: float


# 위에서 아래로. `owner` 칸(123~203)은 **칸 이름 글자가 없다.**
# 조사에서 설계사 로고·직인 자리로 **추정**했고 확정하지 못했다. 발주처 확인 필요.
TITLE_CELLS: tuple[TitleCell, ...] = (
    TitleCell("project_title", "공사명", "PROJECT TITLE",
              743.0, 530.14, 823.0, 576.0, 746.0, 570.0, 566.5, 547.0),
    TitleCell("note", "주석", "NOTE",
              743.0, 273.0, 823.0, 530.14, 746.0, 521.5, 518.0, 512.0),
    TitleCell("consultant", "협동설계", "CONSULTANT",
              743.0, 203.0, 823.0, 234.0, 746.0, 229.5, 226.0, 213.0),
    TitleCell("project_owner", "", "",
              743.0, 123.0, 823.0, 203.0, 746.0, 0.0, 0.0, 163.0),
    TitleCell("drawing_title", "도면명", "DRAWING TITLE",
              743.0, 83.0, 823.0, 123.0, 746.0, 118.5, 115.0, 97.5),
    TitleCell("drawn_by", "제도", "DRAWN BY",
              743.0, 68.0, 783.0, 83.0, 746.0, 78.5, 75.0, 70.6),
    TitleCell("checked_by", "심사", "CHECKED BY",
              743.0, 53.0, 783.0, 68.0, 746.0, 63.5, 60.0, 55.6),
    TitleCell("approved_by", "승인", "APPROVED BY",
              743.0, 38.0, 783.0, 53.0, 746.0, 48.5, 45.0, 40.6),
    TitleCell("", "축척", "SCALE",
              783.0, 53.0, 823.0, 83.0, 786.0, 78.5, 75.0, 66.0),
    TitleCell("issue_date", "날짜", "DATE",
              783.0, 38.0, 823.0, 53.0, 786.0, 48.5, 45.0, 40.6),
    TitleCell("drawing_no", "도면번호", "DRAWING NO.",
              743.0, 18.0, 823.0, 38.0, 746.0, 33.5, 30.0, 23.0),
)

# 축척 두 줄. y 는 실측(`A1 :` 66.0, `A3 :` 59.0).
A1_SCALE_ROWS = (("A1 :", 66.0), ("A3 :", 59.0))

# 템플릿에서 도곽을 가릴 때 세는 칸 이름. **블록 이름은 안 본다.**
FRAME_LABELS: frozenset[str] = frozenset(
    {"공사명", "PROJECT TITLE", "주석", "NOTE", "협동설계", "CONSULTANT",
     "도면명", "DRAWING TITLE", "제도", "DRAWN BY", "심사", "CHECKED BY",
     "승인", "APPROVED BY", "축척", "SCALE", "날짜", "DATE",
     "도면번호", "DRAWING NO.", "NO.", "REVISION"})
# 이만큼 맞으면 도곽으로 본다. 274벌 전부 22개를 다 갖고 있지만
# 협동설계(86%)·개정표(87%)처럼 빠진 벌이 있어 넉넉히 잡았다.
FRAME_LABEL_MIN = 6
# 발주처가 채워 넣은 값이 딸려 오면 안 된다. 추출본이 이 레이어에 모아 뒀다.
TEMPLATE_SKIP_LAYER = "발주처값"

# 값이 칸을 넘치는지 잴 때 쓰는 글꼴. 예건사 원도는 `Dotum.ttf`,
# 추출본은 맑은고딕이다. **그리는 글꼴이 아니라 재는 글꼴**이다.
TITLE_FONT = "malgun.ttf"
_FONT_CACHE: dict[float, object] = {}


def paper_factor(paper: str) -> float:
    """A1 대비 배율. **도곽 정의는 A1 한 벌만 있으면 된다.**

    조사에서 A3 판과 A1 판을 정규화해 겹쳐 보니 0.4994 배로 포개졌다.
    420/841 = 0.499405 가 그 값이다. 우연이 아니라 A3 판이 A1 판을 줄인 것이다.
    """
    return PAPER.get(paper, PAPER["A3"])[0] / A1_W


@dataclass
class Revision:
    no: str = ""
    date: str = ""
    description: str = ""
    drawn_by: str = ""
    reviewed_by: str = ""


@dataclass
class TitleBlock:
    """표제란. 칸 이름은 예건사 도면 274벌에서 읽은 것을 그대로 쓴다.

    **값은 발주처가 준다.** 안 주면 빈 칸이다. 우리가 만들어 넣지 않는다.
    """
    project_owner: str = ""              # 로고 칸(추정)에 놓는다. 아래 주 참고
    project_title: str = ""              # 공사명 / PROJECT TITLE
    drawing_title: str = ""              # 도면명 / DRAWING TITLE
    drawing_no: str = ""                 # 도면번호 / DRAWING NO.
    consultant: str = ""                 # 협동설계 / CONSULTANT
    drawn_by: str = ""                   # 제도 / DRAWN BY
    checked_by: str = ""                 # 심사 / CHECKED BY
    approved_by: str = ""                # 승인 / APPROVED BY
    issue_date: str = ""                 # 날짜 / DATE
    note: list[str] = field(default_factory=list)   # 주석 / NOTE. 제일 큰 칸
    paper: str = "A3"
    scale_denom: int | None = None       # None 이면 fit_scale 이 정한다
    # 최신이 앞. 서식이 아래에서 위로 쌓게 생겼다. 3줄까지.
    revisions: list[Revision] = field(default_factory=list)


@dataclass
class SheetFrameSpec:
    """도곽을 **어떻게** 그릴지. 무엇을 적을지는 `TitleBlock` 이 갖는다.

    `template_dxf` 는 **저장소 밖 경로**다. 고객 도면을 저장소에 넣지 않는다
    (`data/`, `output/` 이 git-ignore 인 것과 같은 이유).
    주면 그 파일의 도곽을 읽어 쓰고, **안 주면 좌표로 직접 그린다.**
    직접 그리는 쪽이 기본이다 - 템플릿 없이도 도면이 나와야 한다.
    """
    template_dxf: str | None = None
    center_marks: bool = True       # 가장자리 눈금
    paper_edge: bool = True         # 종이 가장자리 사각형


# 축선이 평면 밖으로 나가는 길이(용지 mm). 축척을 안 탄다 -
#   `_draw_grid` 가 `GRID_OVER_MM * s` 로 그리므로 종이 위에서는 늘 6mm 다.
GRID_OVER_MM = 6.0


@dataclass
class GridSpec:
    """그리드 축선. 스팬 목록(mm)으로 준다. 이름은 X1.., Y1.. 로 붙는다."""
    x_spans: list[float] = field(default_factory=list)
    y_spans: list[float] = field(default_factory=list)
    x_prefix: str = "X"
    y_prefix: str = "Y"
    bubble_r_mm: float = 4.0            # 도면 위 크기(용지 기준)


def bbox(polygons) -> tuple[float, float, float, float] | None:
    xs = [p[0] for poly in polygons for p in poly]
    ys = [p[1] for poly in polygons for p in poly]
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def _union(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return (min(a[0], b[0]), min(a[1], b[1]),
            max(a[2], b[2]), max(a[3], b[3]))


def drawing_area_mm(paper: str = "A3") -> tuple[float, float]:
    """그림이 들어갈 자리(용지 mm). 제목란과 여백을 뺀 크기.

    A1 기준 713 x 558. A3 면 0.4994 배인 356 x 279.
    """
    k = paper_factor(paper)
    x0, y0, x1, y1 = A1_AREA
    return (x1 - x0) * k, (y1 - y0) * k


def fit_scale(plan_w_mm: float, plan_h_mm: float,
              paper: str = "A3",
              reserve_w_mm: float = 0.0,
              reserve_h_mm: float = 0.0) -> int | None:
    """평면이 들어가는 **가장 큰(=수가 작은) 표준 축척**. 못 들어가면 None.

    도면은 `A1 : 1/150` 처럼 적는다. 우리가 `1/200` 이라 적고 1/150 로 그리면
    도면이 거짓말을 한다. 그래서 계산해서 넣는다.

    `reserve_*` 는 **용지 mm** 로 빼 두는 자리다(축척을 안 타는 것들 - 축선이
    평면 밖으로 나가는 길이, 축 이름 원 따위). 평면 크기는 실척 mm 라
    축척으로 나뉘지만 이쪽은 안 나뉘므로 따로 받는다.

    예전 판은 `margin_mm` `title_w_mm` 을 인자로 받았다. 여백과 제목란 폭이
    용지마다 따로 노는 값이 아니라 **A1 서식 하나에서 파생되는 값**이라
    인자를 없앴다. 바꾸고 싶으면 `A1_AREA` 를 고쳐야 한다.
    """
    avail_w, avail_h = drawing_area_mm(paper)
    avail_w -= reserve_w_mm
    avail_h -= reserve_h_mm
    if avail_w <= 0 or avail_h <= 0:
        return None
    for s in SCALES:
        if plan_w_mm / s <= avail_w and plan_h_mm / s <= avail_h:
            return s
    return None


def content_bbox(msp, skip_layer: str = "도곽"):
    """모델공간에 **이미 그려져 있는 것** 전부의 테두리.

    왜 필요한가: 평면만 보고 도곽을 맞추면 **평면 옆에 붙는 것들이 밖으로
    새어 나간다.** 실제로 밟았다 - `dxf_writer` 의 범례가 평면 오른쪽에
    7,200~7,800mm(실척) 붙는데, 제목란이 우측 전체 세로 띠로 바뀌면서
    범례가 그 띠를 덮었다. 렌더해서 눈으로 보고 알았다.

    범례 폭을 상수로 박지 않는다. **재서 쓴다.** 박아 두면 `dxf_writer` 가
    범례를 고치는 순간 거짓말이 된다(지금 실제로 고치는 중이다).
    """
    xs: list[float] = []
    ys: list[float] = []

    def put(x, y):
        xs.append(x)
        ys.append(y)

    for e in msp:
        if getattr(e.dxf, "layer", "") == skip_layer:
            continue
        t = e.dxftype()
        if t == "LINE":
            put(e.dxf.start.x, e.dxf.start.y)
            put(e.dxf.end.x, e.dxf.end.y)
        elif t == "LWPOLYLINE":
            for p in e.get_points("xy"):
                put(p[0], p[1])
        elif t == "POLYLINE":
            for v in e.vertices:
                put(v.dxf.location.x, v.dxf.location.y)
        elif t in ("TEXT", "ATTRIB"):
            p = e.dxf.insert
            # 글자는 오른쪽으로 뻗는다. 폭을 어림해서 같이 넣는다
            put(p.x, p.y)
            put(p.x + _est_width(e.dxf.text, e.dxf.height), p.y)
        elif t == "MTEXT":
            p = e.dxf.insert
            put(p.x, p.y)
            put(p.x + _est_width(e.plain_text(), e.dxf.char_height), p.y)
        elif t in ("CIRCLE", "ARC"):
            c, r = e.dxf.center, e.dxf.radius
            put(c.x - r, c.y - r)
            put(c.x + r, c.y + r)
        elif t == "INSERT":
            p = e.dxf.insert
            put(p.x, p.y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def scale_rows(paper: str, scale_denom: float) -> tuple[str, str]:
    """축척 칸 두 줄(`A1 :` 값, `A3 :` 값)을 낸다.

    원도는 A1 로 그리고 A3 로 축소 출력하는 관행이라 같은 도면의 축척이 둘이다.
    A3 값은 A1 값의 정확히 2배다(용지가 절반이니까).
    예) `18. 연구소 A-311 정면도  A1 : 1/75  A3 : 1/150`

    A1/A3 가 아닌 용지는 **예건사 서식에 없다**(274벌 전수에서 A0·A2·A4 는 0벌).
    그때는 두 줄 다 비운다. 지어내지 않는다.
    """
    def fmt(v: float) -> str:
        return f"1/{v:g}"
    if paper == "A1":
        return fmt(scale_denom), fmt(scale_denom * 2)
    if paper == "A3":
        return fmt(scale_denom / 2), fmt(scale_denom)
    return "", ""


def draw_frame(doc, plan_polygons, title: TitleBlock,
               grid: GridSpec | None = None,
               layer: str = "도곽",
               frame: SheetFrameSpec | None = None) -> dict:
    """도곽·그리드·표제란을 **모델공간의 평면 좌표계**에 그린다.

    반환: 무엇을 그렸는지와 축척. `warnings` 가 비어 있지 않으면 사람이 봐야 한다.
    `notes` 는 경고까지는 아니지만 **확인이 필요한 판단**을 적어 둔 것이다.

    평면 좌표(mm 실척)에 그리므로 도곽 크기는 `용지 x 축척` 이다.

    레이어는 하나(`도곽`)로 둔다. 현장 표기는 `도각` 이지만
    (조사에서 `도곽` 레이어는 한 건도 없었다) 우리 파이프라인·검수표·시험이
    전부 `도곽` 을 보고 있어 바꾸면 그쪽이 다 깨진다.
    바꾸려면 `grade.py` 와 검수표를 같이 고쳐야 한다 - 지금 할 일이 아니다.
    """
    msp = doc.modelspace()
    if layer not in doc.layers:
        doc.layers.add(layer)
    spec = frame or SheetFrameSpec()

    bb = bbox(plan_polygons) if plan_polygons else None
    pw_mm = (bb[2] - bb[0]) if bb else 0.0
    ph_mm = (bb[3] - bb[1]) if bb else 0.0

    # **도곽은 평면이 아니라 시트에 그려진 것 전부를 감싸야 한다.**
    # 평면만 보면 범례·치수선처럼 옆에 붙는 것이 도곽 밖으로 새어 나간다.
    cb = _union(bb, content_bbox(msp, layer))
    cw = (cb[2] - cb[0]) if cb else pw_mm
    ch = (cb[3] - cb[1]) if cb else ph_mm
    # 그리드는 축척을 안 탄다(용지 기준 길이라). 자리를 미리 빼 둔다
    pad = (GRID_OVER_MM + 2 * grid.bubble_r_mm) if grid and bb else 0.0

    warnings: list[str] = []
    notes: list[str] = []
    s = title.scale_denom or fit_scale(cw, ch, title.paper, pad * 2, pad * 2)
    if s is None:
        # **도곽을 늘리지 않는다.** 실제 설계는 축척을 바꾸거나 도면을 나눈다.
        s = SCALES[-1]
        warnings.append(
            f"평면({pw_mm:.0f}x{ph_mm:.0f}mm)이 {title.paper} 에 "
            f"1/{s} 로도 들어가지 않는다. 축척을 바꾸거나 도면을 나눠야 한다")

    k = paper_factor(title.paper)
    u = k * s                          # A1 용지 mm -> 월드 mm
    _, ah = drawing_area_mm(title.paper)
    ax0, ay0, _, _ = A1_AREA
    if cb:
        # **가로는 왼쪽에 붙이고 세로만 가운데로 놓는다.**
        # 가로도 가운데로 놓아 봤다가 밟았다: 평면을 오른쪽으로 밀면 범례가
        # 제목란 띠를 덮는다. 렌더해서 눈으로 보고 알았다 - 시험은 못 잡았다.
        # `pad` 는 **용지 mm** 다. 월드로 옮길 때는 축척분모만 곱한다
        # (A1 좌표가 아니므로 `u = k * s` 를 곱하면 안 된다 - 한 번 틀렸다).
        pad_w = pad * s
        ox = cb[0] - pad_w - ax0 * u
        oy = cb[1] - pad_w - (ah * s - ch - 2 * pad_w) / 2 - ay0 * u
    else:
        ox = oy = 0.0

    used_template = False
    if spec.template_dxf:
        ents, tw = load_template_frame(spec.template_dxf)
        warnings.extend(tw)
        if ents:
            _draw_template(msp, ents, ox, oy, u, layer)
            used_template = True
            notes.append(
                f"도곽을 템플릿에서 읽었다({spec.template_dxf}). "
                "값 자리는 우리 실측 좌표를 쓴다 - 서식이 다르면 어긋난다")
    if not used_template:
        _draw_form(msp, ox, oy, u, layer, spec)

    n_axis = 0
    if grid and bb:
        n_axis = _draw_grid(msp, bb, grid, s, layer)

    warnings.extend(_place_values(msp, ox, oy, u, s, title, layer, notes))

    return {"scale_denom": s, "paper": title.paper,
            "paper_factor": round(k, 6),
            "plan_w_mm": round(pw_mm, 1), "plan_h_mm": round(ph_mm, 1),
            "axes": n_axis, "template": used_template,
            "warnings": warnings, "notes": notes}


# ── 좌표 변환 ────────────────────────────────────────────────────────────
def _pt(x: float, y: float, ox: float, oy: float, u: float):
    """A1 용지 mm -> 월드 mm."""
    return ox + x * u, oy + y * u


def _seg(msp, seg, ox, oy, u, layer):
    x0, y0, x1, y1 = seg
    msp.add_line(_pt(x0, y0, ox, oy, u), _pt(x1, y1, ox, oy, u),
                 dxfattribs={"layer": layer})


def _rect(msp, x0, y0, x1, y1, ox, oy, u, layer):
    msp.add_lwpolyline(
        [_pt(x0, y0, ox, oy, u), _pt(x1, y0, ox, oy, u),
         _pt(x1, y1, ox, oy, u), _pt(x0, y1, ox, oy, u)],
        close=True, dxfattribs={"layer": layer})


def _txt(msp, text, x, y, h_a1, ox, oy, u, layer, align="MIDDLE_LEFT"):
    """A1 용지 mm 좌표에 글자를 놓는다. 높이도 A1 용지 mm 로 준다."""
    import ezdxf

    if not text:
        return
    msp.add_text(text, height=h_a1 * u, dxfattribs={"layer": layer}
                 ).set_placement(_pt(x, y, ox, oy, u),
                                 align=getattr(
                                     ezdxf.enums.TextEntityAlignment, align))


# ── 도곽을 직접 그린다 (템플릿 없이도 나와야 한다) ────────────────────────
def _draw_form(msp, ox, oy, u, layer, spec: SheetFrameSpec) -> None:
    """예건사 서식을 좌표로 그린다. **칸 이름은 한글 위 영문 아래 두 줄.**"""
    if spec.paper_edge:
        _rect(msp, 0.0, 0.0, A1_W, A1_H, ox, oy, u, layer)
    _rect(msp, *A1_AREA, ox, oy, u, layer)
    _rect(msp, *A1_TITLE, ox, oy, u, layer)

    for seg in A1_TITLE_LINES:
        _seg(msp, seg, ox, oy, u, layer)
    if spec.center_marks:
        for seg in A1_CENTER_MARKS:
            _seg(msp, seg, ox, oy, u, layer)

    # 칸 이름. 로고 칸은 원도에도 이름이 없다 - 비워 둔다.
    for c in TITLE_CELLS:
        _txt(msp, c.ko, c.lab_x, c.lab_ko_y, A1_LABEL_H, ox, oy, u, layer)
        _txt(msp, c.en, c.lab_x, c.lab_en_y, A1_LABEL_H, ox, oy, u, layer)

    # 축척 접두 두 줄. `A1 :` `A3 :` 가 서식의 일부다(값이 아니다).
    for pre, y in A1_SCALE_ROWS:
        _txt(msp, pre, 787.15, y, A1_SCALE_H, ox, oy, u, layer, "MIDDLE_CENTER")

    # 개정표 머리글 - **맨 아래**. 개정 3줄이 그 위로 쌓인다.
    for name, x in A1_REV_HEAD:
        _txt(msp, name, x, A1_REV_HEAD_Y, A1_LABEL_H, ox, oy, u, layer,
             "MIDDLE_CENTER")
    # 개정 삼각형 3개. 값이 없어도 서식이라 그린다.
    for ry in A1_REV_ROW_Y:
        (x0, d0), (x1, d1), (x2, d2) = A1_REV_TRI
        p = [_pt(x0, ry + d0, ox, oy, u), _pt(x1, ry + d1, ox, oy, u),
             _pt(x2, ry + d2, ox, oy, u)]
        msp.add_lwpolyline(p, close=True, dxfattribs={"layer": layer})


# ── 표제란 값 ────────────────────────────────────────────────────────────
def _est_width(text: str, h: float) -> float:
    """글자 폭. **어림하지 말고 글꼴에 물어본다.**

    처음엔 한글 1.0h / 아스키 0.6h 로 어림했다. 실제보다 30% 작게 나와서
    제목란 밖으로 삐져나온 공사명을 못 잡았다(렌더해서 눈으로 보고 알았다).
    `OO제약 내용고형제 GMP 신축공사` 를 어림은 55.3mm, 실측은 76.9mm 로 낸다.
    칸 안폭이 76mm 라 어림으로는 통과하고 실측으로는 걸린다.

    맑은고딕이 없는 환경(리눅스 등)에서는 어쩔 수 없이 어림한다.
    그때 쓰는 배수는 위 실측에 맞춰 보정한 값이다.
    """
    if not text:
        return 0.0
    try:
        f = _FONT_CACHE.get(h)
        if f is None:
            from ezdxf.fonts import fonts
            f = _FONT_CACHE[h] = fonts.make_font(TITLE_FONT, h)
        return float(f.text_width(text))
    except Exception:                                # noqa: BLE001
        return sum(h * 1.4 if ord(c) > 0x2000 else h * 0.75 for c in text)


def _place_values(msp, ox, oy, u, s, title: TitleBlock, layer: str,
                  notes: list[str]) -> list[str]:
    """칸에 값을 놓는다. **비면 아무것도 안 그린다.**

    값을 만들어 넣지 않는다. `NO.` 를 우리가 `0` 으로 채우면
    승인본이라고 말하는 것이 된다.
    """
    warn: list[str] = []
    for c in TITLE_CELLS:
        if not c.key:
            continue
        if c.key == "note":
            warn.extend(_place_note(msp, c, title.note, ox, oy, u, layer))
            continue
        val = getattr(title, c.key, "")
        if not val:
            continue
        if c.key == "project_owner":
            # 예건사 서식에 **발주처명 칸이 없다.** 123~203 은 이름 없는 칸이고
            # 조사에서 로고·직인 자리로 **추정**했다. 여기 넣는 것은 우리 판단이다.
            notes.append(
                "발주처명을 이름 없는 칸(로고 자리로 추정)에 넣었다. "
                "그 칸이 무슨 칸인지 확정하지 못했다 - 발주처 확인 필요")
        cw = c.x1 - c.x0
        if _est_width(val, A1_VALUE_H) > cw - 4.0:
            warn.append(f"표제란 `{c.ko or c.key}` 값이 칸({cw:.0f}mm)을 넘친다: "
                        f"{val}")
        _txt(msp, val, (c.x0 + c.x1) / 2, c.val_y, A1_VALUE_H, ox, oy, u,
             layer, "MIDDLE_CENTER")

    # 축척 두 줄. 접두는 서식이 갖고 있고 값만 얹는다.
    a1v, a3v = scale_rows(title.paper, s)
    if not a1v and not a3v:
        warn.append(f"예건사 서식에 {title.paper} 판이 없다(A1/A3 뿐이다). "
                    "축척 칸을 비웠다")
    for (_, y), v in zip(A1_SCALE_ROWS, (a1v, a3v), strict=True):
        _txt(msp, v, A1_SCALE_VAL_X, y, A1_SCALE_H, ox, oy, u, layer)

    warn.extend(_place_revisions(msp, title.revisions, ox, oy, u, layer))
    return warn


def _place_note(msp, c: TitleCell, lines, ox, oy, u, layer) -> list[str]:
    """주석 칸. **제일 큰 칸(257mm)** 이라 여러 줄이 들어간다.

    줄간격은 표준표(줄간격 = 글자높이 x 2.0)를 따른다. 실측 근거는 없다 -
    발주처 도면은 주석이 블록 밖에 떠 있어서 서식에 자리가 없다.
    """
    if not lines:
        return []
    step = A1_NOTE_H * LINE_SPACING_F
    room = int((c.val_y - c.y0) / step)
    y = c.val_y
    for ln in lines[:room]:
        _txt(msp, ln, c.lab_x, y, A1_NOTE_H, ox, oy, u, layer)
        y -= step
    if len(lines) > room:
        return [f"주석이 {len(lines)}줄인데 칸에 {room}줄만 들어간다. "
                f"{len(lines) - room}줄을 못 그렸다"]
    return []


def _place_revisions(msp, revs, ox, oy, u, layer) -> list[str]:
    """개정 이력. 서식이 **아래에서 위로** 쌓게 생겼다. 3줄까지.

    최신이 앞(`revs[0]`)이고 그것을 맨 아래 줄(243)에 놓는다.
    실제 도면이 그렇다 - 머리글 바로 위가 최신이 아니라, 위로 갈수록 옛것이다.
    """
    if not revs:
        return []
    warn: list[str] = []
    for rev, ry in zip(revs, A1_REV_ROW_Y, strict=False):
        vals = (rev.no, rev.date, rev.description)
        for v, x in zip(vals, A1_REV_VAL_X, strict=True):
            _txt(msp, v, x, ry + 3.6, A1_LABEL_H, ox, oy, u, layer,
                 "MIDDLE_CENTER")
    if len(revs) > len(A1_REV_ROW_Y):
        warn.append(f"개정이 {len(revs)}건인데 서식에 칸이 "
                    f"{len(A1_REV_ROW_Y)}줄뿐이다. 나머지를 못 그렸다")
    return warn


# ── 템플릿 DXF ───────────────────────────────────────────────────────────
def load_template_frame(path) -> tuple[list[dict], list[str]]:
    """저장소 **밖** DXF 에서 도곽을 읽어 A1 용지 mm 로 정규화해 돌려준다.

    **블록 이름으로 찾지 않는다.** 이름이 `x-form` `X_FORM` `MAIN_FORM`
    `x-sheet` `xr_form` `종근당 sheet` 로 제각각이고, 이름으로 거르다가
    두 파일을 통째로 놓친 이력이 있다. **안에 든 칸 이름 개수**로 판정한다.

    후보는 모델스페이스와 모든 블록 정의다. 조건을 만족하는 것 중
    **넓이가 가장 작은 것**을 고른다 - 모델스페이스는 평면까지 다 품고 있어서
    칸 이름 개수만 보면 도곽 블록과 똑같이 나오기 때문이다(밟은 함정).

    함정 하나 더: 정규화 배율을 bbox 폭 / 841 로 잡는다. 종이 가장자리
    사각형이 없는 서식(`x-sheet` 계열)은 bbox 가 도면 영역까지라 6% 어긋난다.
    가로세로비로 걸러 낸다.
    """
    import ezdxf

    warn: list[str] = []
    try:
        doc = ezdxf.readfile(str(path))
    except OSError as e:
        return [], [f"템플릿 DXF 를 못 열었다({path}): {e}"]
    except ezdxf.DXFError:
        try:
            from ezdxf import recover
            doc, _ = recover.readfile(str(path))
        except Exception as e:                       # noqa: BLE001
            return [], [f"템플릿 DXF 가 깨졌다({path}): {e}"]

    best = None
    for name, ents in _candidates(doc):
        recs = _flatten(ents)
        hits = _score_labels(recs)
        if hits < FRAME_LABEL_MIN:
            continue
        bb = _recs_bbox(recs)
        if bb is None:
            continue
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        if w <= 0 or h <= 0:
            continue
        area = w * h
        if best is None or area < best[0]:
            best = (area, name, recs, bb, hits)

    if best is None:
        return [], [f"템플릿에서 도곽을 못 찾았다({path}). "
                    f"칸 이름이 {FRAME_LABEL_MIN}개 이상인 블록이 없다"]

    _, name, recs, bb, hits = best
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    ratio = w / h
    if abs(ratio / (A1_W / A1_H) - 1.0) > 0.01:
        warn.append(f"템플릿 도곽(`{name}`)의 가로세로비가 {ratio:.4f} 다. "
                    f"용지비 {A1_W / A1_H:.4f} 와 달라 크기가 어긋날 수 있다")
    f = A1_W / w                      # bbox 폭을 A1 폭으로 맞춘다
    out = [_scaled(r, bb[0], bb[1], f) for r in recs]
    warn.append(f"템플릿 도곽 `{name}` 을 썼다(칸 이름 {hits}개, "
                f"엔티티 {len(out)}개)")
    return out, warn


def _candidates(doc):
    """모델스페이스 + 모든 블록 정의. 익명 블록(`*D` `*U`)은 뺀다."""
    yield "<모델스페이스>", list(doc.modelspace())
    for blk in doc.blocks:
        n = blk.name
        if n.startswith("*"):
            continue
        yield n, list(blk)


def _flatten(entities, depth: int = 0) -> list[dict]:
    """INSERT 를 풀어 평평한 기록으로. **블록 안까지 판다.**

    조사에서 중첩 깊이가 0단 아니면 1단이었다(2단 이상 없음).
    그래도 3단까지 판다 - 다른 시설이 더 깊을 수 있다.
    """
    out: list[dict] = []
    for e in entities:
        t = e.dxftype()
        if str(getattr(e.dxf, "layer", "")).find(TEMPLATE_SKIP_LAYER) >= 0:
            continue                 # 발주처가 채운 값은 안 가져온다
        if t == "INSERT":
            if depth >= 3:
                continue
            try:
                out.extend(_flatten(e.virtual_entities(), depth + 1))
            except Exception:                        # noqa: BLE001
                continue
        elif t == "LINE":
            s, q = e.dxf.start, e.dxf.end
            out.append({"t": "line", "p": (s.x, s.y, q.x, q.y)})
        elif t == "LWPOLYLINE":
            out.append({"t": "poly",
                        "pts": [(p[0], p[1]) for p in e.get_points("xy")],
                        "closed": bool(e.closed)})
        elif t == "POLYLINE":
            out.append({"t": "poly",
                        "pts": [(v.dxf.location.x, v.dxf.location.y)
                                for v in e.vertices],
                        "closed": bool(e.is_closed)})
        elif t == "TEXT":
            p = e.dxf.insert
            out.append({"t": "text", "p": (p.x, p.y), "h": e.dxf.height,
                        "s": e.dxf.text, "ha": e.dxf.halign,
                        "va": e.dxf.valign})
        elif t == "MTEXT":
            p = e.dxf.insert
            out.append({"t": "text", "p": (p.x, p.y),
                        "h": e.dxf.char_height, "s": e.plain_text(),
                        "ha": 0, "va": 2})
        elif t == "CIRCLE":
            c = e.dxf.center
            out.append({"t": "circle", "p": (c.x, c.y), "r": e.dxf.radius})
        elif t == "ARC":
            c = e.dxf.center
            out.append({"t": "arc", "p": (c.x, c.y), "r": e.dxf.radius,
                        "a": (e.dxf.start_angle, e.dxf.end_angle)})
    return out


def _score_labels(recs) -> int:
    """서로 다른 칸 이름이 몇 개나 있나. **이것으로 도곽을 가린다.**"""
    seen = {r["s"].strip() for r in recs if r["t"] == "text"}
    return len(seen & FRAME_LABELS)


def _recs_bbox(recs):
    xs: list[float] = []
    ys: list[float] = []
    for r in recs:
        if r["t"] == "line":
            xs += [r["p"][0], r["p"][2]]
            ys += [r["p"][1], r["p"][3]]
        elif r["t"] == "poly":
            xs += [p[0] for p in r["pts"]]
            ys += [p[1] for p in r["pts"]]
        elif r["t"] in ("circle", "arc"):
            xs += [r["p"][0] - r["r"], r["p"][0] + r["r"]]
            ys += [r["p"][1] - r["r"], r["p"][1] + r["r"]]
        else:
            xs.append(r["p"][0])
            ys.append(r["p"][1])
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def _scaled(r: dict, mx: float, my: float, f: float) -> dict:
    """원점을 bbox 좌하단으로 옮기고 A1 용지 mm 로 줄인다."""
    def q(x, y):
        return ((x - mx) * f, (y - my) * f)
    o = dict(r)
    if r["t"] == "line":
        x0, y0, x1, y1 = r["p"]
        o["p"] = (*q(x0, y0), *q(x1, y1))
    elif r["t"] == "poly":
        o["pts"] = [q(x, y) for x, y in r["pts"]]
    else:
        o["p"] = q(*r["p"])
        if "h" in r:
            o["h"] = r["h"] * f
        if "r" in r:
            o["r"] = r["r"] * f
    return o


def _draw_template(msp, recs, ox, oy, u, layer) -> None:
    """정규화한 템플릿 도곽을 월드 좌표에 다시 그린다.

    블록으로 삽입하지 않고 **선·글자로 풀어서** 그린다.
    원본 블록 이름(`x-form`)·스타일 이름(`x-form$0$돋움`)·XREF 레이어 이름
    (`x-form$0$xref form`)이 우리 문서와 부딪히기 때문이다.
    엔티티가 63개뿐이라 풀어 그리는 값이 싸다.
    """
    import ezdxf

    va_map = {0: "BASELINE", 1: "BOTTOM", 2: "MIDDLE", 3: "TOP"}
    ha_map = {0: "LEFT", 1: "CENTER", 2: "RIGHT", 4: "MIDDLE"}
    for r in recs:
        t = r["t"]
        if t == "line":
            _seg(msp, r["p"], ox, oy, u, layer)
        elif t == "poly":
            if len(r["pts"]) < 2:
                continue
            msp.add_lwpolyline([_pt(x, y, ox, oy, u) for x, y in r["pts"]],
                               close=r.get("closed", False),
                               dxfattribs={"layer": layer})
        elif t == "text":
            if not r["s"]:
                continue
            va = va_map.get(r.get("va", 0), "BASELINE")
            ha = ha_map.get(r.get("ha", 0), "LEFT")
            name = "MIDDLE_CENTER" if (va, ha) == ("MIDDLE", "CENTER") \
                else f"{va}_{ha}" if va != "BASELINE" else ha
            try:
                align = getattr(ezdxf.enums.TextEntityAlignment, name)
            except AttributeError:
                align = ezdxf.enums.TextEntityAlignment.LEFT
            msp.add_text(r["s"], height=r["h"] * u,
                         dxfattribs={"layer": layer}).set_placement(
                _pt(*r["p"], ox, oy, u), align=align)
        elif t == "circle":
            msp.add_circle(_pt(*r["p"], ox, oy, u), r["r"] * u,
                           dxfattribs={"layer": layer})
        elif t == "arc":
            msp.add_arc(_pt(*r["p"], ox, oy, u), r["r"] * u,
                        r["a"][0], r["a"][1], dxfattribs={"layer": layer})


# ── 그리드 ───────────────────────────────────────────────────────────────
def _draw_grid(msp, bb, grid: GridSpec, s: float, layer: str) -> int:
    """축선·이름·스팬 치수. 글자 높이는 **축척에서 파생**한다.

    예전엔 `3.0 * s` 를 박아 뒀다. 표준표에 맞춰 `text_heights()` 로 옮겼다.
    """
    import ezdxf

    th = text_heights(s)
    x0, y0, x1, y1 = bb
    over = GRID_OVER_MM * s          # 축선이 평면 밖으로 나가는 길이
    n = 0

    x = x0
    xs = [x]
    for span in grid.x_spans:
        x += span
        xs.append(x)
    for i, gx in enumerate(xs):
        msp.add_line((gx, y0 - over), (gx, y1 + over),
                     dxfattribs={"layer": layer})
        msp.add_circle((gx, y1 + over + grid.bubble_r_mm * s),
                       grid.bubble_r_mm * s, dxfattribs={"layer": layer})
        msp.add_text(f"{grid.x_prefix}{i + 1}", height=th.axis,
                     dxfattribs={"layer": layer}).set_placement(
            (gx, y1 + over + grid.bubble_r_mm * s),
            align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        n += 1
    # 스팬 치수
    for i, span in enumerate(grid.x_spans):
        mid = (xs[i] + xs[i + 1]) / 2
        msp.add_text(f"{span:,.0f}", height=th.general,
                     dxfattribs={"layer": layer}).set_placement(
            (mid, y1 + over * 0.4),
            align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)

    y = y0
    ys = [y]
    for span in grid.y_spans:
        y += span
        ys.append(y)
    for i, gy in enumerate(ys):
        msp.add_line((x0 - over, gy), (x1 + over, gy),
                     dxfattribs={"layer": layer})
        msp.add_circle((x0 - over - grid.bubble_r_mm * s, gy),
                       grid.bubble_r_mm * s, dxfattribs={"layer": layer})
        msp.add_text(f"{grid.y_prefix}{i + 1}", height=th.axis,
                     dxfattribs={"layer": layer}).set_placement(
            (x0 - over - grid.bubble_r_mm * s, gy),
            align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        n += 1
    return n
