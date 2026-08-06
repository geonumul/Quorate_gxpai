"""DXF 생성기 - **청정도 구분도** 한 장부터. 신규 (2026-07-30).

2026-07-31 개정: **벽을 두께 있는 실체로 바꿨다.** 아래 3절 참조.

## 왜 청정도 구분도부터인가

우리가 도면 602장을 정독하면서 **범례를 가장 정확히 아는 시트**가 이것이다
(`docs/24_주기패널_설계기준_2026-07-30.md` 5절, 관찰기록 007·026).

    - 등급별 색이 프로젝트를 넘어 일관된다(픽셀로 재서 확인했다)
    - 범례 문구가 글자까지 같은 도면이 여럿이다
    - 방 이름 + 등급 + 채움색이면 시트가 성립한다. 압력·풍량 같은 추가 값이 필요 없다

그리고 이 시트가 **다른 시트의 바탕**이다. 차압도·환기횟수도·공조구분도는 같은 평면에
값만 바꿔 얹는다. 하나를 제대로 만들면 나머지는 채움과 라벨만 바뀐다.

## 색은 우리가 정하지 않았다 - 도면에서 **픽셀로 재서** 얻었다

`scripts/concept_color3.py` 가 범례 견본을 200dpi 로 굽고 최빈색을 뽑았다.
범례 견본이 **해치(빗금) 무늬**라 벡터 fill 로는 안 잡혀서 그렇게 했다.

    Grade A  #8484FC   Grade B  #48A8C0   Grade C  #90CC48   Grade D  #FCFC00
    CNC(E)   #6CE4FC   CNC(F)   #CCC0D8   NC       #9C9C9C

**시설마다 다를 수 있다.** 그래서 `palette` 를 인자로 받고, 위 값은 기본값일 뿐이다.
`criteria-are-per-project` - 기준값은 매번 발주처가 준다.

## 벽·문·글자는 **실시도면 5개 시설을 좌표로 실측한 값**을 따른다

근거는 `90_임시작업\\0728분석_2026-07-29\\out\\실시도면_작도법.md`(570줄)와
같은 폴더 `실시도면_작도법.csv`(1,485행)다. 아래 숫자는 전부 거기서 왔다.
**우리가 고른 값이 아니다.** 근거를 못 찾은 값은 인자로 빼고 기본값을 두지 않았다.

### 1) 축척이 1급 개념이다

예건종합건축사사무소의 사내 CAD 표준표가 `x-plan.dxf` 모델공간 **바깥에** 통째로
박혀 있었다. 글자 높이가 전부 **축척분모 S 의 배수**다.

    실명 = S x 1.8~2.0   일반문자 = S x 1.5   도면타이틀 = S x 3
    줄간격 = 글자높이 x 2.0

그래서 `SheetSpec.scale_denominator` 하나에서 모든 글자 크기를 파생시킨다.
예전에는 250·200·1.4·800 이 코드에 박혀 있었다. **그러면 어떤 축척에서도
글자가 안 맞는다** - A1 1/100 은 S=200(A3 기준), 1/150 은 S=300 이다.
단 이 표는 예건 세트 2곳(A·E)에만 있다. B·C·D 는 다른 설계사고 안 맞는다.
**축척과 글자 비율은 프로젝트마다 발주처가 준다.**

### 2) 벽은 두 줄이고 두께가 있다

5개 시설 전부 벽이 안쪽선 + 바깥선 **두 개의 평행선**이다. 최빈 두께 **50mm**
(크린판넬). C시설만 10,875쌍. 그 밖 200(조적·RC), 100/125/150(우레탄·내화판넬),
300/400(기둥). 12.5/25/75 는 벽이 아니라 석고보드 마감선이다.

**붙은 두 방은 벽 하나를 공유한다.** 예전처럼 방마다 폴리라인을 닫으면 그 자리에
선이 두 번 겹친다. 실시도면은 그렇게 안 한다(마이터 60~88%, T자 26%,
"선이 겹쳐 그어진 곳이 없다"). 그래서 **벽 목록을 먼저 만들고** 그린다.

### 3) 문은 벽을 뚫는다

문 블록 7종을 전수 검산했다.

    문틀 조각 2개 (40 x 벽두께, 스토퍼 홈 10 x 40) + 문짝(두께 40) + 호(ARC)
    문짝 길이 합 = W - 60      호 반지름 = 문짝 길이
    경첩은 개구부 끝에서 30 안쪽
    편개 LWPOLYLINE 3 + ARC 1 / 양개 LWPOLYLINE 4 + ARC 2

**문틀 조각의 첫 변이 벽 두께를 가로지르는 끝단 마감선**이라 별도 마감이 필요 없다.
그래서 개구부에서 벽을 끊고 그 끝에 문틀을 놓으면 끝난다.

시설 5곳 중 3곳(A·B·E)이 실제로 벽을 뚫고 2곳(C·D)은 문 기호를 벽 위에 얹기만 한다.
**우리는 뚫는 쪽을 따른다** - 다수이기도 하고 물리적으로 맞다. C·D 가 관례인지
작도 실수인지는 발주처에 물어야 한다(보류).

## 무엇을 하지 않나

- **치수·그리드·표제란을 여기서 그리지 않는다.** `sheet_frame.py` 몫이다.
- 방 폴리곤을 **만들지 않는다.** 받은 것을 그린다. 배치(CSP)는 `csp.py` 몫이다.
- 레이어 이름을 코드에 박지 않는다. 우리가 본 실제 도면은 설계사마다 다르다
  (`TXT`/`RM`/`ROOMNAME`, `크린판넬`/`판넬벽(내벽)`). `layers` 로 받는다.
- **선 굵기(lineweight)를 넣지 않는다.** 실시도면은 엔티티·레이어 전부
  BYLAYER/DEFAULT 로 두고 **색으로 굵기를 준다**(출력할 때 CTB 가 정한다).
  CTB 가 납품도서에 없어서 실제 mm 값을 모른다 - 받아야 한다(보류).
- **창·기둥·패스박스를 아직 안 그린다.** 근거는 모았으나 이번 판 범위 밖이다.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# 도면 범례에서 픽셀로 잰 등급색. **기본값이고 시설마다 다를 수 있다.**
GRADE_COLORS: dict[str, str] = {
    "A": "#8484FC",
    "B": "#48A8C0",
    "C": "#90CC48",
    "D": "#FCFC00",
    "E": "#6CE4FC",
    "F": "#CCC0D8",
    "CNC": "#6CE4FC",
    "NC": "#9C9C9C",
}

# 레이어 이름 기본값. 우리가 실제 도면에서 본 이름을 쓴다(만들어내지 않는다).
DEFAULT_LAYERS: dict[str, str] = {
    "wall": "크린판넬",          # 벽. 실측 t50 판넬(관찰기록 004)
    "door": "DOR",              # 문. 5개 시설이 DOR/DOOR/x-DOOR/c-door 를 쓴다
    "room_name": "RoomName",    # 방 이름. 참고도면이 쓰는 이름
    "grade": "Grade",           # 등급 글자. 참고도면이 쓰는 이름
    "fill": "청정도",            # 등급 채움
    "legend": "범례",
}

# 레이어 색(ACI). **실측값이다.** 판넬벽·문이 4(하늘), 조적 3, RC·기둥 2.
#   색이 곧 굵기다 - 위 docstring "선 굵기" 참조
WALL_COLOR = 4
DOOR_COLOR = 4

# ── 벽 (실시도면_작도법.md ① ─────────────────────────────────────────
# 크린판넬 벽 두께. 5개 시설 전부에서 최빈값이고 시방서 t50 과도 맞는다.
#   **그래도 프로젝트마다 발주처가 준다** - `SheetSpec.wall_thickness_mm` 로 받는다
WALL_THICKNESS_MM = 50.0
# 마이터 한계. 두 벽이 아주 좁은 각으로 만나면 교점이 무한히 멀어진다.
#   그때는 마이터를 포기하고 수직 오프셋 점으로 물러난다.
#   **4배는 우리가 고른 안전판**이지 실측값이 아니다(CAD 관례가 보통 2~10배)
MITER_LIMIT = 4.0

# ── 문 (실시도면_작도법.md ② - 블록 7종 전수 검산 ───────────────────
DOOR_FRAME_MM = 40.0        # 문틀 조각 길이(벽 방향). 실측 40 x 벽두께50
DOOR_LEAF_MM = 40.0         # 문짝 두께
DOOR_HINGE_INSET_MM = 30.0  # 경첩이 개구부 끝에서 안쪽으로 들어간 거리
DOOR_STOP_MM = 10.0         # 문틀 스토퍼 홈. 홈은 10 x 40 이다
# 양개로 갈리는 폭. 1000 이하는 편개(900->840, 1000->940),
#   1000 초과 1800 미만은 **불균등 양개**(큰 문짝 970 고정 + 나머지),
#   1800 이상은 균등 양개. 실측 6종이 전부 이 규칙으로 검산된다:
#   900=840 / 1000=940 / 1300=970+270 / 1500=970+470 / 1800=870+870 / 2000=970+970
DOOR_SINGLE_MAX_MM = 1_000.0
DOOR_EQUAL_MIN_MM = 1_800.0
DOOR_BIG_LEAF_MM = 970.0

# ── 글자 (실시도면_작도법.md ④ - 예건 CAD 표준표 ───────────────────
# 축척분모 S 에 곱할 배수다. **표에 적힌 값 그대로**다.
ROOM_NAME_RATIO = 1.8       # 실명. 표는 1.8~2.0 이고 아래쪽을 쓴다
GENERAL_TEXT_RATIO = 1.5    # 일반문자 및 모든문자
TITLE_RATIO = 3.0           # 도면타이틀 / 도면번호
LINE_GAP_RATIO = 2.0        # 줄간격 = 글자높이 x 2.0. 견본 실측 1.98/1.98/2.0
# 축척분모 S 기본값. 견본 도면이 A1 1/100 = **A3 1/200** 이라 200 이다.
#   시트마다 다르므로 `sheet_frame.fit_scale()` 이 낸 값을 넣어 주는 것이 맞다
DEFAULT_SCALE_DENOM = 200.0


@dataclass
class RoomShape:
    """그릴 방 하나. **폴리곤은 닫힌 좌표열**(mm)이다.

    폴리곤은 **벽 중심선**이다. 벽이 두께를 갖게 되면서 방의 실제 안목치수는
    폴리곤보다 벽 두께의 절반씩 작아진다. 면적 계산이 폴리곤을 쓰고 있으므로
    (`detail.py`) 그쪽은 중심선 면적이다 - 안목면적이 필요하면 따로 재야 한다.
    """
    room_no: str
    name: str
    grade: str | None
    polygon: list[tuple[float, float]]
    # 이름·등급 글자를 놓을 자리. 없으면 폴리곤 중심에 놓는다
    label_xy: tuple[float, float] | None = None
    # 중요도 LEVEL 1~5. **등급에서 계산되는 값이 아니라** 노출 여부가 먼저
    #   정한다(864 범례 우선순위 a-b-c). 그래서 `Assignment` 가 아니라 여기 실린다.
    #   `None` 은 '5(비관리)'가 아니라 **모른다**다
    importance_level: int | None = None


@dataclass
class SheetSpec:
    """시트 한 장의 설정. **축척이 여기의 1급 개념이다.**

    글자 높이를 안 주면 `scale_denominator` 에서 파생시킨다. 주면 그것이 이긴다 -
    예건 표준표는 설계사 하나의 표라 다른 설계사에는 안 맞는다.
    """
    title: str = "청정도 구분도"
    # **축척분모 S.** A3 출력 기준. 모든 글자 크기가 여기서 나온다
    scale_denominator: float = DEFAULT_SCALE_DENOM
    palette: dict[str, str] = field(default_factory=lambda: dict(GRADE_COLORS))
    layers: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_LAYERS))
    # None 이면 축척에서 파생한다. 숫자를 주면 그 값을 쓴다
    text_height_mm: float | None = None          # 실명
    grade_text_height_mm: float | None = None    # 등급·값 글자(= 일반문자)
    line_gap_ratio: float = LINE_GAP_RATIO
    # 벽 두께(mm). 크린판넬 실측 50
    wall_thickness_mm: float = WALL_THICKNESS_MM
    # 외벽 두께. **기본값을 두지 않는다** - 조적 200 을 봤지만 그건 그 시설 값이고
    #   외벽이 어디까지인지는 배치가 정한다. None 이면 내벽과 같은 두께로 그린다
    exterior_wall_thickness_mm: float | None = None
    # 문 목록(`generate/doors.py` 의 `Door`). 주면 벽을 뚫고 문을 그린다.
    #   **안 주면 벽을 안 뚫는다** - 없는 문을 지어내지 않는다
    doors: list = field(default_factory=list)
    # 등급이 없는 방을 어떻게 할지. **채우지 않는다**가 기본이다.
    #   모르는 것을 NC 로 칠하면 도면이 거짓말을 한다
    fill_unknown: bool = False
    # 좌표를 같은 점으로 볼 오차(mm). 실측 좌표가 0.1mm 단위까지 있어서
    #   1mm 면 충분하다. 이 값이 너무 크면 짧은 벽이 통째로 사라진다
    tol_mm: float = 1.0
    # **한글 글꼴.** 대표님이 정하신 것(2026-07-31): `HY울릉도L.ttf`.
    #   원본은 워크스페이스 `CAD자료` 아래 `00_강의자료_더안건축학원/폰트/` 에 있다.
    #
    #   **폰트 파일을 DXF 에 담지 않는다.** DXF 는 글꼴 **이름만** 적고
    #   CAD 가 시스템에서 찾는다. 그래서 저장소에 .ttf 를 넣을 이유가 없고,
    #   넣으면 배포 라이선스 문제가 생긴다.
    #
    #   [주의] **검수자 PC 에 이 글꼴이 없으면 다른 글꼴로 대체돼 보인다.**
    #   글자는 안 깨지지만 자간·줄바꿈이 달라진다. 납품 때 글꼴을 같이 준다.
    font_file: str = "HY울릉도L.ttf"
    text_style: str = "GXPAI"

    def ensure_style(self, doc) -> str:
        """문서에 텍스트 스타일을 만들고 이름을 돌려준다.

        **스타일을 안 만들면 AutoCAD 기본 글꼴(`txt.shx`)로 열린다.**
        그 글꼴에는 한글 글리프가 없어 방 이름이 통째로 네모가 된다.
        DXF 안 문자열은 멀쩡한데 화면만 깨지는 것이라 **파일을 열어 보기 전에는
        모른다.** 시험이 문자열만 보면 초록으로 지나간다.
        """
        if self.text_style not in doc.styles:
            doc.styles.add(self.text_style, font=self.font_file)
        return self.text_style

    def __post_init__(self) -> None:
        S = float(self.scale_denominator)
        if self.text_height_mm is None:
            self.text_height_mm = S * ROOM_NAME_RATIO
        if self.grade_text_height_mm is None:
            self.grade_text_height_mm = S * GENERAL_TEXT_RATIO

    @property
    def title_height_mm(self) -> float:
        """도면타이틀 = S x 3. 범례 제목에 쓴다."""
        return float(self.scale_denominator) * TITLE_RATIO

    @property
    def line_gap_mm(self) -> float:
        """줄간격 = 실명 높이 x 2.0."""
        return float(self.text_height_mm) * self.line_gap_ratio


@dataclass
class WallSeg:
    """벽 하나. **중심선 + 두께**다.

    `shared` 는 두 방이 공유하는 벽(내벽)이라는 뜻이다. 한 방만 접하면 외벽이다.
    `cap_a`/`cap_b` 는 그 끝에 **끝단 마감선**을 그을지다. 개구부에서 끊긴 끝은
    문틀 조각이 막으므로 긋지 않는다(실시도면 ②-2).
    """
    a: tuple[float, float]
    b: tuple[float, float]
    thickness: float = WALL_THICKNESS_MM
    shared: bool = False
    cap_a: bool = True
    cap_b: bool = True


@dataclass
class Opening:
    """벽에 뚫린 구멍 하나. 문 블록을 여기에 앉힌다."""
    a: tuple[float, float]       # 개구부 시작(벽 중심선 위)
    b: tuple[float, float]       # 개구부 끝
    u: tuple[float, float]       # a -> b 단위벡터
    thickness: float             # 그 벽의 두께
    door: object = None          # `doors.Door`. 없을 수도 있다


# ─────────────────────────────────────────────── 기하 도우미
def _dot(u, p) -> float:
    return u[0] * p[0] + u[1] * p[1]


def _unit(a, b):
    """a->b 단위벡터와 길이. 길이가 0 이면 `(None, 0.0)`."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < 1e-9:
        return None, 0.0
    return (dx / L, dy / L), L


def _perp(u):
    """왼쪽 법선. 진행방향 기준 왼쪽이다."""
    return (-u[1], u[0])


def _add(p, u, s):
    return (p[0] + u[0] * s, p[1] + u[1] * s)


def _intersect(p1, d1, p2, d2):
    """두 직선의 교점. 평행이면 None."""
    den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-12:
        return None
    t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
    return (p1[0] + d1[0] * t, p1[1] + d1[1] * t)


def _area2(poly) -> float:
    """폴리곤의 2배 부호면적. 양수면 반시계(CCW)."""
    s = 0.0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return s


def _centroid(poly: list[tuple[float, float]]) -> tuple[float, float]:
    """폴리곤 중심. 면적 가중(무게중심)으로 낸다.

    꼭짓점 평균을 쓰면 한쪽에 점이 몰린 L 자 방에서 중심이 벽으로 나간다.
    """
    n = len(poly)
    if n < 3:
        xs = [p[0] for p in poly] or [0.0]
        ys = [p[1] for p in poly] or [0.0]
        return (sum(xs) / len(xs), sum(ys) / len(ys))
    a = cx = cy = 0.0
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        cross = x0 * y1 - x1 * y0
        a += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    if abs(a) < 1e-9:            # 면적이 0 이면(직선) 꼭짓점 평균으로 물러난다
        return (sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n)
    a *= 0.5
    return (cx / (6 * a), cy / (6 * a))


def _rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.strip().lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# ─────────────────────────────────────────────── 벽 목록 만들기
def build_walls(rooms: list[RoomShape],
                thickness_mm: float = WALL_THICKNESS_MM,
                exterior_mm: float | None = None,
                tol: float = 1.0) -> list[WallSeg]:
    """방 폴리곤들에서 **벽 목록**을 뽑는다. 겹치는 벽이 하나로 합쳐진다.

    ## 왜 방마다 그리면 안 되나

    붙은 두 방은 벽 하나를 공유한다. 방마다 폴리라인을 닫아 그리면 그 자리에
    선이 **두 번** 그어진다. 실시도면 5개 시설 어디에도 겹쳐 그은 벽이 없다.
    화면으로는 티가 안 나는데 도면을 인쇄하면 선이 진해지고, 물량을 뽑으면
    벽 길이가 두 배가 된다. **조용한 실패**의 전형이다.

    ## 어떻게 합치나

    ① 모든 방의 변을 **같은 직선끼리** 묶는다(방향 + 원점거리로 키를 만든다).
    ② 그 직선 위에서 각 변을 1차원 구간으로 보고 **모든 끝점에서 자른다.**
    ③ 잘린 기본구간마다 그것을 덮는 변이 몇 개인지 센다. 1개 이상이면 벽 하나.
       -> 두 방이 공유한 구간은 덮개가 2 지만 **벽은 하나만** 나온다.

    ## 밟은 함정: T자 접합

    ②에서 자를 때 **같은 직선 위의 끝점만** 보면 T자 접합을 놓친다.
    가로벽 하나가 0~11000 인데 세로벽이 x=6000 에서 와 닿으면, 가로벽을 6000 에서
    안 자르면 그 점이 노드가 아니게 되고 세로벽 끝이 마감선으로 막혀 버린다
    (벽 한복판에 가로선이 하나 생긴다). 그래서 **다른 방의 꼭짓점이 이 직선 위에
    있으면 거기서도 자른다.**

    두 번째 함정: 직선 묶기를 반올림 키로 한다. 좌표가 정확히 안 맞고 tol 경계에
    걸치면 두 벽이 다른 직선으로 갈릴 수 있다. `csp.py` 가 정수 좌표를 내므로
    지금은 안 걸리지만, 사선 벽이 들어오면 여기부터 의심해야 한다.
    """
    edges = []
    verts: list[tuple[float, float]] = []
    for r in rooms:
        poly = r.polygon
        if len(poly) < 3:
            continue                    # 방이 아니다. 조용히 건너뛴다
        verts.extend(poly)
        n = len(poly)
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            u, L = _unit(a, b)
            if u is None:
                continue
            edges.append((a, b, u))

    groups: dict[tuple, dict] = {}
    for a, b, u in edges:
        # 방향 부호를 하나로 통일한다. (1,0) 과 (-1,0) 은 같은 직선이다
        cu = u if (u[0] > 1e-9 or (abs(u[0]) <= 1e-9 and u[1] > 0)) \
            else (-u[0], -u[1])
        c = cu[0] * a[1] - cu[1] * a[0]         # 원점에서 이 직선까지 부호거리
        key = (round(cu[0], 6), round(cu[1], 6), round(c / tol))
        g = groups.setdefault(key, {"u": cu, "p0": a, "iv": []})
        s0, s1 = _dot(cu, a), _dot(cu, b)
        g["iv"].append((min(s0, s1), max(s0, s1)))

    walls: list[WallSeg] = []
    for g in groups.values():
        u, p0 = g["u"], g["p0"]
        base = _dot(u, p0)
        c0 = u[0] * p0[1] - u[1] * p0[0]
        cuts = set()
        for lo, hi in g["iv"]:
            cuts.add(round(lo / tol))
            cuts.add(round(hi / tol))
        for v in verts:                         # T자 접합 (위 docstring 참조)
            if abs((u[0] * v[1] - u[1] * v[0]) - c0) <= tol:
                cuts.add(round(_dot(u, v) / tol))
        ordered = sorted(cuts)
        for i in range(len(ordered) - 1):
            lo, hi = ordered[i] * tol, ordered[i + 1] * tol
            if hi - lo <= tol:
                continue
            mid = (lo + hi) / 2.0
            cov = sum(1 for a_, b_ in g["iv"] if a_ - tol <= mid <= b_ + tol)
            if cov == 0:
                continue                        # 방 사이 빈 곳. 벽이 아니다
            t = thickness_mm if (cov >= 2 or exterior_mm is None) else exterior_mm
            walls.append(WallSeg(_add(p0, u, lo - base), _add(p0, u, hi - base),
                                 t, shared=cov >= 2))
    # 순서를 고정한다. 같은 입력이면 같은 DXF 가 나와야 검수자가 대조할 수 있다
    walls.sort(key=lambda w: (round(w.a[0], 3), round(w.a[1], 3),
                              round(w.b[0], 3), round(w.b[1], 3)))
    return walls


def split_walls_at_doors(walls: list[WallSeg], doors,
                         tol: float = 60.0
                         ) -> tuple[list[WallSeg], list[Opening]]:
    """**문 자리에서 벽을 끊는다.** 남은 벽과 개구부 목록을 돌려준다.

    끊긴 끝은 `cap=False` 다 - 문틀 조각의 첫 변이 벽 두께를 가로지르는 끝단
    마감선이라 우리가 따로 막을 필요가 없다(실시도면 ②-2).

    복도끼리 잇는 `leaf=False` 문은 **문이 아니라 이어진 공간**이다(`doors.py`).
    폭이 벽 길이만큼이라 양쪽 조각이 다 사라지고 벽이 통째로 없어진다.
    그게 맞다 - 복도가 꺾이는 곳에 벽이 있으면 안 된다.

    허용오차 60mm 는 `doors.py._shared_wall` 과 같은 값이다. 두 방 경계가 그
    정도까지 어긋나도 같은 벽으로 보기 때문에, 문도 같은 잣대로 벽을 찾아야
    한다. 다르게 두면 문은 놓였는데 벽은 안 뚫리는 방이 생긴다.
    """
    cur = list(walls)
    openings: list[Opening] = []
    for d in doors:
        idx = _wall_for_door(cur, d, tol)
        if idx is None:
            continue                    # 벽을 못 찾았다. 벽은 그대로 둔다
        w = cur.pop(idx)
        u, L = _unit(w.a, w.b)
        if u is None:
            continue
        s = _dot(u, (d.x, d.y)) - _dot(u, w.a)
        half = float(d.width_mm) / 2.0
        s0, s1 = max(0.0, s - half), min(L, s + half)
        if s1 - s0 < 1.0:               # 개구부가 이 벽 밖이다. 되돌린다
            cur.insert(idx, w)
            continue
        pa, pb = _add(w.a, u, s0), _add(w.a, u, s1)
        if s0 > 1.0:
            cur.append(WallSeg(w.a, pa, w.thickness, w.shared,
                               cap_a=w.cap_a, cap_b=False))
        if L - s1 > 1.0:
            cur.append(WallSeg(pb, w.b, w.thickness, w.shared,
                               cap_a=False, cap_b=w.cap_b))
        openings.append(Opening(pa, pb, u, w.thickness, d))
    cur.sort(key=lambda w: (round(w.a[0], 3), round(w.a[1], 3),
                            round(w.b[0], 3), round(w.b[1], 3)))
    return cur, openings


def _wall_for_door(walls: list[WallSeg], d, tol: float) -> int | None:
    """이 문이 앉을 벽의 첨자. 없으면 None.

    문 중심이 벽 중심선 위에 있고 **방향이 맞아야** 한다. 방향을 안 보면
    네거리에서 세로벽에 가로문이 붙는다.
    """
    horiz = bool(getattr(d, "horizontal", True))
    best, best_gap = None, None
    for i, w in enumerate(walls):
        u, L = _unit(w.a, w.b)
        if u is None:
            continue
        if horiz and abs(u[1]) > 0.1:
            continue
        if (not horiz) and abs(u[0]) > 0.1:
            continue
        s = _dot(u, (d.x, d.y)) - _dot(u, w.a)
        if s < -tol or s > L + tol:
            continue
        foot = _add(w.a, u, min(max(s, 0.0), L))
        off = math.hypot(d.x - foot[0], d.y - foot[1])
        if off > tol:
            continue
        # 문이 벽 가운데에 가장 깊이 들어가는 벽을 고른다. 끝점에서 두 벽이
        #   맞닿으면 둘 다 후보가 되는데, 반쯤 걸친 쪽에 뚫으면 문이 반만 열린다
        gap = min(s, L - s)
        if best_gap is None or gap > best_gap:
            best, best_gap = i, gap
    return best


# ─────────────────────────────────────────────── 벽 그리기 (마이터)
def wall_faces(walls: list[WallSeg], tol: float = 1.0):
    """벽 목록 -> **면선 좌표**. `[((p, q), 종류), ...]`.

    종류는 `"face"`(벽면 두 줄) 또는 `"cap"`(끝단 마감선)이다.

    ## 마이터를 어떻게 내나

    노드(벽 끝점이 모이는 자리)마다 들어오는 반변을 **각도로 정렬**한다.
    반시계로 이웃한 두 반변 사이 구역의 경계는 `앞 반변의 왼쪽 면선` 과
    `뒤 반변의 오른쪽 면선` 이다. 그 둘의 교점이 그 구역의 마이터 점이다.

    이 방식이면 모서리(2갈래)·T자(3갈래)·네거리(4갈래)를 **한 규칙으로** 푼다.
    실시도면에서 마이터 60~88%, T자 26% 가 나온 그 접합들이다.

    벽이 하나뿐인 끝(막다른 끝)은 교점이 안 나온다. 그때는 수직으로 자른
    끝면을 쓰고, `cap` 이 켜져 있으면 마감선을 하나 긋는다. 개구부에서 끊긴
    끝은 `cap=False` 라 안 긋는다 - 문틀이 막는다.
    """
    def key(p):
        return (round(p[0] / tol), round(p[1] / tol))

    nodes: dict[tuple, list[tuple[int, int]]] = {}
    for i, w in enumerate(walls):
        nodes.setdefault(key(w.a), []).append((i, 0))
        nodes.setdefault(key(w.b), []).append((i, 1))

    pts: dict[tuple, tuple[float, float]] = {}     # (벽, 끝, 'L'|'R') -> 점
    caps: list[tuple] = []
    for inc in nodes.values():
        N = walls[inc[0][0]].a if inc[0][1] == 0 else walls[inc[0][0]].b
        half = []
        for (i, e) in inc:
            w = walls[i]
            far = w.b if e == 0 else w.a
            near = w.a if e == 0 else w.b
            u, _ = _unit(near, far)
            if u is None:
                continue
            half.append((math.atan2(u[1], u[0]), i, e, u))
        if not half:
            continue
        half.sort(key=lambda h: h[0])
        m = len(half)
        for j in range(m):
            _, i1, e1, d1 = half[j]
            _, i2, e2, d2 = half[(j + 1) % m]
            t1 = walls[i1].thickness / 2.0
            t2 = walls[i2].thickness / 2.0
            n1, n2 = _perp(d1), _perp(d2)
            p1 = _add(N, n1, t1)                # 반변 1 의 왼쪽 면선
            p2 = _add(N, n2, -t2)               # 반변 2 의 오른쪽 면선
            X = _intersect(p1, d1, p2, d2) if m > 1 else None
            if X is not None and math.hypot(X[0] - N[0], X[1] - N[1]) \
                    > MITER_LIMIT * max(t1, t2) * 2.0:
                X = None                        # 너무 뾰족하다. 마이터를 포기한다
            if X is None:
                pts[(i1, e1, "L")] = p1
                pts[(i2, e2, "R")] = p2
            else:
                pts[(i1, e1, "L")] = X
                pts[(i2, e2, "R")] = X
        if m == 1:
            i, e = half[0][1], half[0][2]
            cap = walls[i].cap_a if e == 0 else walls[i].cap_b
            if cap:
                caps.append((pts[(i, e, "L")], pts[(i, e, "R")]))

    out = []
    for i, w in enumerate(walls):
        u, _ = _unit(w.a, w.b)
        if u is None:
            continue
        n = _perp(u)
        t = w.thickness / 2.0
        # a 쪽 반변은 방향 u, b 쪽 반변은 방향 -u 다. 그래서 벽의 +n 면은
        #   a 에서는 '왼쪽', b 에서는 '오른쪽' 이 된다. 여기를 바꾸면 면이 꼬인다
        la = pts.get((i, 0, "L"), _add(w.a, n, t))
        rb = pts.get((i, 1, "R"), _add(w.b, n, t))
        ra = pts.get((i, 0, "R"), _add(w.a, n, -t))
        lb = pts.get((i, 1, "L"), _add(w.b, n, -t))
        out.append(((la, rb), "face"))
        out.append(((ra, lb), "face"))
    out.extend((c, "cap") for c in caps)
    return out


def draw_walls(msp, walls: list[WallSeg], layer: str, tol: float = 1.0) -> int:
    """벽 면선을 모델공간에 긋는다. 그은 선 수를 돌려준다.

    LWPOLYLINE 2점으로 긋는다. 실시도면이 벽을 LWPOLYLINE 으로 그린다.
    **색·굵기를 엔티티에 주지 않는다** - 레이어(BYLAYER)가 정한다.
    """
    n = 0
    for (p, q), _kind in wall_faces(walls, tol):
        msp.add_lwpolyline([p, q], dxfattribs={"layer": layer})
        n += 1
    return n


# ─────────────────────────────────────────────── 문 그리기
def door_leaves(width_mm: float) -> list[float]:
    """개구부 폭 -> **문짝 길이 목록.** 합은 항상 `W - 60` 이다.

    실측 6종 전수 검산:
    900=840 / 1000=940 / 1300=970+270 / 1500=970+470 / 1800=870+870 / 2000=970+970
    """
    total = float(width_mm) - 2 * DOOR_HINGE_INSET_MM
    if total <= 0:
        return []
    if width_mm <= DOOR_SINGLE_MAX_MM:
        return [total]
    if width_mm >= DOOR_EQUAL_MIN_MM:
        return [total / 2.0, total / 2.0]
    small = total - DOOR_BIG_LEAF_MM
    if small < 1.0:                     # 1000 을 갓 넘긴 폭. 편개로 둔다
        return [total]
    return [DOOR_BIG_LEAF_MM, small]


def draw_door(msp, op: Opening, layer: str) -> None:
    """개구부 하나에 **문 블록**을 그린다.

    구성(실시도면 ② - 블록 7종 전수 검산):

        문틀 조각 2개 : 40(벽방향) x 벽두께. 스토퍼 홈 10 x 40
        문짝          : 두께 40, 길이 = `door_leaves()`. 90도 열린 채로 그린다
        호(ARC)       : 중심 = 경첩, 반지름 = 문짝 길이, 90도 사분원

    편개는 LWPOLYLINE 3 + ARC 1, 양개는 LWPOLYLINE 4 + ARC 2 가 된다.
    실측 블록의 조각 수와 같다.

    ## 확정 아닌 것: **어느 쪽으로 열리나**

    문짝이 좌·우 어느 쪽으로 열리는지, 어느 방 쪽으로 열리는지 우리는 **모른다.**
    그건 피난 방향과 실내 배치가 정한다(기준 시설에서 문 방향 반전을 한 번 밟았다).
    여기서는 벽의 +법선 쪽으로 한결같이 열리게 그린다. **그림일 뿐 확정이 아니다** -
    문 일람표(`doors.to_schedule`)에도 종류·인터락이 빈칸으로 남아 있다.
    스토퍼 홈이 어느 면에 남는지도 이 열림 방향을 따라간다.
    """
    d = op.door
    if d is not None and not getattr(d, "leaf", True):
        return                          # 복도 연속. 문이 아니다 - 아무것도 안 그린다
    u = op.u
    n = _perp(u)                        # 열림 쪽(+법선). 위 docstring 참조
    L = math.hypot(op.b[0] - op.a[0], op.b[1] - op.a[1])
    t = op.thickness
    if L <= 2 * DOOR_FRAME_MM:
        return                          # 문틀 두 개도 못 들어간다. 구멍만 남긴다

    def P(s, q):
        """개구부 지역좌표 (s = 벽방향, q = 두께방향, +가 열림 쪽)."""
        return (op.a[0] + u[0] * s + n[0] * q, op.a[1] + u[1] * s + n[1] * q)

    # ① 문틀 조각 2개. 첫 변이 벽 두께를 가로지르는 **끝단 마감선**이다
    rebate = min(DOOR_LEAF_MM, t - DOOR_STOP_MM)     # 홈 깊이(두께 방향)
    for s0, sgn in ((0.0, 1.0), (L, -1.0)):
        f = s0 + sgn * DOOR_FRAME_MM
        h = s0 + sgn * DOOR_HINGE_INSET_MM
        if rebate <= 0:
            # 벽이 스토퍼(10)보다 얇다. 홈을 못 판다 - 네모로 둔다
            pts = [P(s0, -t / 2), P(s0, t / 2), P(f, t / 2), P(f, -t / 2)]
        else:
            pts = [P(s0, -t / 2), P(s0, t / 2),
                   P(h, t / 2), P(h, t / 2 - rebate),
                   P(f, t / 2 - rebate), P(f, -t / 2)]
        msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})

    # ② 문짝 + ③ 호. 경첩은 개구부 끝에서 30 안쪽, **열림 쪽 벽면 위**에 있다
    leaves = door_leaves(L)
    ends = [(DOOR_HINGE_INSET_MM, 1.0)]
    if len(leaves) == 2:
        ends.append((L - DOOR_HINGE_INSET_MM, -1.0))
    for (s_h, sgn), leaf in zip(ends, leaves, strict=True):
        hinge = P(s_h, t / 2)
        # 문짝: 경첩에서 벽방향으로 두께 40, 열림 쪽으로 문짝 길이만큼
        v = (u[0] * sgn, u[1] * sgn)
        c0 = hinge
        c1 = _add(hinge, v, DOOR_LEAF_MM)
        c2 = _add(c1, n, leaf)
        c3 = _add(hinge, n, leaf)
        msp.add_lwpolyline([c0, c1, c2, c3], close=True,
                           dxfattribs={"layer": layer})
        # 호: 닫힌 자리(벽방향 v)에서 열린 자리(법선 n)까지 90도
        a_closed = math.degrees(math.atan2(v[1], v[0])) % 360.0
        a_open = math.degrees(math.atan2(n[1], n[0])) % 360.0
        if abs(((a_closed - a_open) % 360.0) - 90.0) < 1.0:
            start, end = a_open, a_closed
        else:
            start, end = a_closed, a_open
        msp.add_arc(hinge, leaf, start, end, dxfattribs={"layer": layer})


# ─────────────────────────────────────────────── 등급 채움
def inset_polygon(poly, d: float):
    """폴리곤을 **안쪽으로 d 만큼** 줄인다. 등급 채움이 벽을 안 덮게 한다.

    방 폴리곤은 벽 중심선이다. 거기까지 칠하면 채움이 벽의 절반을 덮어
    벽선 하나가 색 속에 묻힌다. 실시도면의 채움은 **벽 안쪽 면**에서 멈춘다.

    변마다 안쪽으로 민 직선을 만들고 이웃 직선과 교차시킨다.
    L 자 방(오목한 꼭짓점)도 이 방법이면 맞는다. 다만 방이 벽 두께보다 얇으면
    폴리곤이 뒤집힌다 - 그때는 **원래 폴리곤으로 물러난다.** 뒤집힌 채움을
    그리면 도면에 없는 모양이 생긴다.

    ## [함정] 부호면적으로는 뒤집힘을 못 잡는다

    처음엔 결과 폴리곤의 부호면적이 뒤집혔는지만 봤다. 그런데 30mm 방을 25mm
    줄이면 x 도 y 도 같이 뒤집혀서 **부호면적이 그대로 양수**로 남는다. 겉보기
    멀쩡한 20mm 짜리 사각형이 나오고 시험도 통과한다. 예외도 안 나고 0건도 아닌데
    틀리는 자리다. 그래서 **변마다 방향이 뒤집혔는지**를 본다 - 그건 못 속인다.
    """
    n = len(poly)
    if n < 3 or d <= 0:
        return list(poly)
    a0 = _area2(poly)
    if abs(a0) < 1e-9:
        return list(poly)
    sgn = 1.0 if a0 > 0 else -1.0       # CCW 면 왼쪽이 안쪽
    lines = []
    for i in range(n):
        u, _ = _unit(poly[i], poly[(i + 1) % n])
        if u is None:
            return list(poly)
        nn = _perp(u)
        lines.append((_add(poly[i], nn, sgn * d), u))
    out = []
    for i in range(n):
        p1, d1 = lines[i - 1]
        p2, d2 = lines[i]
        X = _intersect(p1, d1, p2, d2)
        out.append(X if X is not None else p2)
    for i in range(n):
        u, _ = _unit(out[i], out[(i + 1) % n])
        if u is None or _dot(u, lines[i][1]) <= 0:
            return list(poly)           # 변이 뒤집혔다. 원래대로 둔다
    a1 = _area2(out)
    if a1 * a0 <= 0 or abs(a1) < abs(a0) * 0.05:
        return list(poly)               # 찌그러졌다. 원래대로 둔다
    return out


# ─────────────────────────────────────────────── 시트
def build_cleanliness_sheet(rooms: list[RoomShape],
                            spec: SheetSpec | None = None):
    """청정도 구분도 DXF 문서를 만들어 돌려준다(저장은 호출자가 한다).

    반환: `ezdxf` Drawing

    그리는 것
      ① **벽** - 방들이 공유하는 벽을 하나로 합치고 두께를 줘 두 줄로 긋는다
      ② **문** - `spec.doors` 가 있으면 벽을 뚫고 문틀·문짝·호를 그린다
      ③ 등급 채움 (SOLID 해치, 등급별 트루컬러). **벽 안쪽 면까지만** 채운다
      ④ 방 이름 / 실번호 / 등급 글자. 글자 높이는 **축척에서 나온다**
      ⑤ 우측 범례 (등급별 견본 + 이름)

    **등급이 없는 방은 채우지 않는다.** 모르는 것을 칠하면 도면이 거짓말을 한다.
    """
    import ezdxf

    sp = spec or SheetSpec()
    doc = ezdxf.new(setup=True)
    doc.units = ezdxf.units.MM
    # **한글 글꼴 스타일을 먼저 만든다.** 안 만들면 AutoCAD 기본 `txt.shx` 로
    #   열려 방 이름이 통째로 네모가 된다. DXF 안 문자열은 멀쩡하니
    #   **파일을 열어 보기 전에는 모른다** - 시험이 문자열만 보면 초록이다
    sp.ensure_style(doc)
    msp = doc.modelspace()

    wall_layer = sp.layers.get("wall", DEFAULT_LAYERS["wall"])
    door_layer = sp.layers.get("door", DEFAULT_LAYERS["door"])
    for key in ("wall", "room_name", "grade", "fill", "legend"):
        name = sp.layers[key]
        if name not in doc.layers:
            doc.layers.add(name)
    if door_layer not in doc.layers:
        doc.layers.add(door_layer)
    # 색이 곧 굵기다(CTB). 굵기는 엔티티에 안 넣는다 - 실시도면이 그렇다
    doc.layers.get(wall_layer).color = WALL_COLOR
    doc.layers.get(door_layer).color = DOOR_COLOR

    # **그리는 순서가 중요하다.** 채움이 SOLID 해치라 나중에 그린 것이 앞을 덮는다.
    #   벽·문을 먼저 그렸더니 방 채움이 **문짝과 호를 통째로 가렸다** - 문이 그려져
    #   있는데 화면에는 없다. 예외도 안 나고 엔티티 수도 맞아서 시험으로는 안 잡힌다.
    #   눈으로 보고서야 알았다. 채움 -> 벽 -> 문 -> 글자 순으로 얹는다
    used: list[str] = []
    for r in rooms:
        if len(r.polygon) < 3:
            continue                    # 방이 아니다. 조용히 건너뛴다
        color = sp.palette.get(r.grade or "")
        if color and (r.grade or sp.fill_unknown):
            h = msp.add_hatch(dxfattribs={"layer": sp.layers["fill"]})
            h.rgb = _rgb(color)
            h.paths.add_polyline_path(
                inset_polygon(r.polygon, sp.wall_thickness_mm / 2.0),
                is_closed=True)
            if r.grade and r.grade not in used:
                used.append(r.grade)

    # 벽 목록 -> 문 자리에서 끊기 -> 그리기
    walls = build_walls(rooms, sp.wall_thickness_mm,
                        sp.exterior_wall_thickness_mm, sp.tol_mm)
    walls, openings = split_walls_at_doors(walls, sp.doors or [])
    draw_walls(msp, walls, wall_layer, sp.tol_mm)
    for op in openings:
        draw_door(msp, op, door_layer)

    for r in rooms:
        if len(r.polygon) >= 3:
            _room_label(msp, r, sp)

    _draw_legend(msp, rooms, sp, used)
    return doc


def _room_label(msp, r: RoomShape, sp: SheetSpec) -> None:
    """방 라벨. **실명이 위, 실번호가 아래.** 줄간격 = 글자높이 x 2.0.

    예건 CAD 표준표가 쌓는 순서를 다섯 가지로 적어 놨는데 공통은 하나다 -
    이름이 맨 위, 번호가 아래. **면적은 안 쓴다**(5개 시설 어디에도 없다.
    면적은 `A-011 면적산출표` 같은 별도 시트에서 다룬다).

    등급 글자는 실시 평면도에 없다 - 실시도면은 등급을 채움색으로만 보인다.
    그런데 이 시트는 **청정도 구분도**라 등급이 주인공이고, 색맹·흑백 출력에서
    색만으로는 못 읽는다. 그래서 실번호 아래 한 줄로 남겼다.
    """
    import ezdxf

    lx, ly = r.label_xy or _centroid(r.polygon)
    gap = sp.line_gap_mm
    name = r.name or r.room_no
    rows: list[tuple[str, float, str]] = [
        (name, sp.text_height_mm, sp.layers["room_name"])]
    # 이름과 번호가 같으면 두 번 안 쓴다. `RoomShape(no, no, ...)` 로 오는 데가 있다
    if r.room_no and r.room_no != name:
        rows.append((r.room_no, sp.grade_text_height_mm,
                     sp.layers["room_name"]))
    if r.grade:
        rows.append((f"(Grade {r.grade})", sp.grade_text_height_mm,
                     sp.layers["grade"]))

    for i, (text, h, layer) in enumerate(rows):
        msp.add_text(text, height=h,
                     dxfattribs={"layer": layer, "style": sp.text_style}
                     ).set_placement(
            (lx, ly - gap * i),
            align=ezdxf.enums.TextEntityAlignment.CENTER)


def _draw_legend(msp, rooms: list[RoomShape], sp: SheetSpec,
                 used: list[str]) -> None:
    """우측 범례. **쓰인 등급만** 싣는다.

    실제 도면도 그렇게 한다 - 864 내용고형제 작업소는 제형에 맞는 표만 실었다
    (관찰기록 024). 안 쓰는 등급을 실으면 검수자가 있는 줄 알고 찾는다.

    견본 상자 크기와 평면에서 떨어진 거리는 **실측 근거가 없다.** 우리 배치다.
    다만 축척에서 파생시켜 어떤 축척에서도 같은 비율로 나오게 했다
    (S=200 에서 지금까지 쓰던 800/3000 과 같은 크기가 되도록 맞췄다).
    """
    import ezdxf

    if not rooms:
        return
    xs = [p[0] for r in rooms for p in r.polygon]
    ys = [p[1] for r in rooms for p in r.polygon]
    if not xs:
        return
    gen = sp.grade_text_height_mm
    box = gen * 2.67
    x0 = max(xs) + gen * 10.0
    y = max(ys)
    gap = box * 1.6

    msp.add_text(sp.title, height=sp.title_height_mm,
                 dxfattribs={"layer": sp.layers["legend"],
                             "style": sp.text_style}
                 ).set_placement((x0, y + gap),
                                 align=ezdxf.enums.TextEntityAlignment.LEFT)
    for g in used:
        color = sp.palette.get(g)
        if not color:
            continue
        poly = [(x0, y), (x0 + box, y), (x0 + box, y - box), (x0, y - box)]
        msp.add_lwpolyline(poly, close=True,
                           dxfattribs={"layer": sp.layers["legend"]})
        h = msp.add_hatch(dxfattribs={"layer": sp.layers["legend"]})
        h.rgb = _rgb(color)
        h.paths.add_polyline_path(poly, is_closed=True)
        msp.add_text(f"Grade {g}", height=gen,
                     dxfattribs={"layer": sp.layers["legend"],
                                 "style": sp.text_style}
                     ).set_placement((x0 + box * 1.4, y - box * 0.7),
                                     align=ezdxf.enums.TextEntityAlignment.LEFT)
        y -= gap


def save(doc, path) -> None:
    """저장. **덮어쓰기 전에 부모 폴더를 만든다.**"""
    from pathlib import Path

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(p)
