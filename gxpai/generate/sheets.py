"""시트 종류를 넓힌다 - **차압도·환기횟수도·공조구분도.** 신규 (2026-07-30).

2026-08-01 개정: **전 시트를 `dxf_writer` 의 새 작도법으로 갈아 끼웠다.** 5절 참조.

## 왜 이 셋인가

실제 도면 세트를 보면 이 시트들이 **같은 평면에 값만 바꿔 얹는다.**

    -004/-005  청정도 구분도    등급별 색 + `(Grade D)`
    -005/-006  환기횟수 표시도   횟수별 색 + `22회/hr 이상`
    -006/-007  공조구분도       계통별 색 + `AHU-P-101`
    -008       실간차압도       방별 `45Pa` + 기류 화살표

그래서 **한 벌의 평면에 채움과 라벨만 갈아 끼우는 구조**로 만든다.
`dxf_writer.build_cleanliness_sheet` 가 하던 일을 일반화한 것이다.

## 값은 어디서 오나

질의서는 등급만 준다. Pa·회/hr·AHU 는 `assign.py` 가 등급에서 **배정**한다.
그것이 도면값이 아니라 배정값이므로 **시트에 그 사실을 적는다** -
범례 아래 한 줄로 "이 값은 등급에서 배정한 제안값" 이라고 쓴다.
도면이 스스로 출처를 밝히지 않으면 검수자가 확정값으로 읽는다.

## 하지 않는 것

- **값이 없는 방은 칠하지 않고 라벨도 안 붙인다.** 0Pa 로 채우면 동압이라고 말하는 것이 된다.
- 기류 화살표를 여기서 그리지 않는다. `airflow.draw_arrows` 몫이다.

## 5) 평면은 `dxf_writer` 가 그린다 - **여기서 다시 그리지 않는다**

예전에는 방마다 폴리라인 한 줄을 닫아 그렸다. `dxf_writer` 가 벽을 두께 있는
실체로 바꾼 뒤에도 **이 모듈만 옛 방식으로 남아** 있었다. 파이프라인은 전 시트를
여기서 뽑으므로 결과가 이랬다.

    청정도 구분도 한 장   벽 두 줄 + 문이 벽을 뚫음   (dxf_writer 경유 데모만)
    나머지 다섯 장 + 동선  방마다 폴리라인 한 줄, 문은 선 두 개

같은 도면 한 벌 안에서 작도법이 둘이면 검수자는 어느 쪽이 맞는지 알 수 없다.
그래서 `build_walls` -> `split_walls_at_doors` -> `draw_walls` / `draw_door` 를
그대로 부른다. **작도 규칙의 출처는 `dxf_writer` 하나여야 한다.**

## 6) 열림 방향은 `doors.py` 가 정한 것만 그린다

`draw_door` 는 개구부의 **+법선 쪽**으로 한결같이 연다. 그래서 여기서
개구부의 방향을 뒤집어 `swing_toward` 쪽이 +법선이 되게 만든 뒤 부른다.
`swing_basis == "unknown"` 인 문은 **문짝도 호도 안 그린다** - 개구부 양끝에
마감선(문설주)만 긋는다. 짐작으로 그리면 시공사가 그대로 단다.

## 7) 범례는 **평면 아래**에 놓는다

예전에는 평면 오른쪽 끝 +3,000mm 였다. 제목란이 우측 전체 세로 띠(80x558)로
바뀌면서 범례가 그 띠를 밟았다. `sheet_frame` 이 `content_bbox()` 로 재서
도곽을 맞추게 고쳐졌으니 겹치지는 않게 됐지만, **범례가 오른쪽에 있으면 그만큼
도면이 작아진다.** 실제로 `중요도 구분도` 한 장만 1/250 으로 떨어졌다 -
출처 주기 한 줄이 32m(실척) 짜리 한 덩어리였기 때문이다.

    평면 103,583 x 69,462mm, A1 도면영역 713 x 558mm(용지)
    1/200 에서 가로 여유 39,000mm / 세로 여유 42,000mm

가로가 빠듯하고 세로가 남는다. 평면이 도면영역보다 옆으로 길면 늘 그렇고,
위아래로 길면 반대가 된다. 그래서 자리를 고정하지 않고 **남는 쪽에 붙인다**
(`_legend_spot`). 도면영역 비율은 용지가 달라도 같으니 평면 비율만 보면
어느 쪽이 남는지 알 수 있다.

    평면이 옆으로 길다  -> 범례를 **평면 아래**로, 폭은 평면 폭 안에
    평면이 위아래로 길다 -> 범례를 **평면 오른쪽 위**로, 폭은 남는 여백 안에

범례가 평면의 bbox 를 키우지 못하므로 축척을 깎아먹지도, 제목란을 밟지도
못한다. 그래도 넘치면(항목 이름이 길거나 줄이 많으면) 경고를 남긴다.
시험이 이 불변식을 지킨다 - `범례가 축척을 깎지 않는다`.

## 8) 주기는 줄바꿈한다. 넘치면 **알린다**

출처 주기가 TEXT 한 개였다. 종이 오른쪽 끝을 125mm 넘겨도 아무도 안 알렸다.
이제 `sheet_frame._est_width` 로 **재서** 줄을 나눈다(도곽이 쓰는 자와 같은
자여야 한다 - 다른 자로 재면 여기선 안 넘고 도곽은 넘친다고 본다).
그래도 넘치는 줄이 있으면 `sheet_warnings(doc)` 에 남기고 로그로 알린다.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

from .assign import Assignment
from .detail import DIM_OFFSET_MM
from .dxf_writer import (
    DEFAULT_LAYERS,
    DOOR_COLOR,
    GRADE_COLORS,
    WALL_COLOR,
    Opening,
    RoomShape,
    SheetSpec,
    _add,
    _centroid,
    _dot,
    _perp,
    _rgb,
    build_walls,
    draw_door,
    draw_walls,
    inset_polygon,
    split_walls_at_doors,
)
from .sheet_frame import A1_AREA, _est_width

LOG = logging.getLogger(__name__)

# 도면영역 가로세로비. **용지가 달라도 같다** - 예건 서식의 A3 판은 A1 판을
#   0.4994 배로 줄인 것이라 비율이 보존된다(`sheet_frame.paper_factor`).
#   그래서 축척·용지를 몰라도 **어느 쪽이 빠듯한지**는 평면 비율만으로 안다
AREA_RATIO = (A1_AREA[2] - A1_AREA[0]) / (A1_AREA[3] - A1_AREA[1])

# 환기횟수 색. **도면에서 잰 등급색을 그대로 쓰지 않는다** - 다른 축이다.
#   실제 도면은 횟수 구간마다 색을 따로 준다(1116 `44회/hr 이상` 칸).
#   우리가 고른 값이므로 시설이 주면 프로파일이 이긴다.
ACH_COLORS: dict[str, str] = {
    "600": "#8484FC", "45": "#48A8C0", "35": "#90CC48",
    "22": "#FCFC00", "10": "#6CE4FC",
}
AHU_COLORS: tuple[str, ...] = ("#8484FC", "#48A8C0", "#90CC48", "#FCFC00",
                               "#6CE4FC", "#CCC0D8", "#FFB6C1", "#B0E0E6")

# ── 범례·문 글자 크기. **전부 축척에서 파생한다** ──────────────────────────
# 박아 놓은 800/1600/3000/120 을 걷어냈다. 어떤 축척에서도 종이 위 크기가 같아야
#   한다. 아래 배수는 S=200 에서 지금까지 쓰던 크기와 같아지도록 맞춘 값이고
#   `dxf_writer._draw_legend` 와 같은 비율이다 - 두 범례가 달라 보이면 안 된다.
LEGEND_BOX_F = 2.67          # 견본 상자 한 변 = 일반문자 높이 x 2.67
LEGEND_ROW_F = 1.6           # 줄 간격 = 상자 x 1.6
LEGEND_TEXT_DX_F = 1.4       # 견본 오른쪽 글자 자리 = 상자 x 1.4
NOTE_HEIGHT_F = 0.9          # 출처 주기 글자 = 일반문자 x 0.9
# 주기 한 줄의 **최저 폭**(일반문자 높이의 배수). 한글은 글자 폭이 높이와
#   거의 같으니 이 값이 곧 한 줄 글자 수 어림이다. 평면이 이보다 좁으면
#   이 폭을 쓴다 - 좁은 평면은 도면영역에 여유가 많아 폭을 조금 넓혀도 된다
NOTE_MIN_COLS = 40.0
# 주기 한 줄의 **최대 폭.** 여백이 넓다고 한 줄을 끝까지 늘이면 눈이 줄을
#   못 따라간다. 실시도면의 주기 칸이 종이 위 60~90mm 인 것과 비슷하게
#   맞췄다(S=200, 1/200 에서 이 값이 90mm 다). **우리가 고른 값이다**
NOTE_MAX_COLS = 60.0
DOOR_TAG_F = 0.8             # 문 번호 글자 = 일반문자 x 0.8


@dataclass
class SheetKind:
    """시트 한 종류. **무엇을 칠하고 무엇을 쓸지**만 다르다."""
    key: str
    title: str
    # `(Assignment|None, RoomShape) -> 값(str|None)`.
    #   **배정값만으로는 부족하다** - 천장고는 질의서가 준 값이라 도형에 실려 온다
    value_of: object
    color_of: object                 # 값 -> 색(hex|None)
    label_of: object                 # 값 -> **방 안에** 쓸 글자
    # 값 -> **범례에** 쓸 글자. 없으면 `label_of` 를 쓴다.
    #   실제 도면은 둘을 다르게 적는다 - 방 안에는 `(Grade D)`, 범례에는 `Grade D`.
    #   방 안 라벨은 방 이름 아래 딸린 것이라 괄호를 치고, 범례는 표제라 안 친다.
    #   한 함수로 뭉쳐 두니 범례가 `(Grade D)` 로 나왔다
    legend_label_of: object = None
    note: str = ""                   # 범례 아래 한 줄(출처 표시)

    def legend_text(self, v) -> str:
        f = self.legend_label_of or self.label_of
        return f(v)
    layers: dict = field(default_factory=dict)


def _grade_kind() -> SheetKind:
    return SheetKind(
        key="cleanliness", title="청정도 구분도",
        value_of=lambda a, s: a.grade if a else None,
        color_of=lambda v: GRADE_COLORS.get(v or ""),
        label_of=lambda v: f"(Grade {v})",
        legend_label_of=lambda v: f"Grade {v}",
        note="등급은 질의서에서 온 값이다",
    )


def _pressure_kind() -> SheetKind:
    def color(v):
        # 압력이 높을수록 진하게. 값 자체가 색을 정한다
        try:
            pa = float(v)
        except (TypeError, ValueError):
            return None
        steps = ["#F2F2F2", "#DFF0D8", "#BCE0A8", "#8FCB6E", "#5FB043",
                 "#3D8B2E", "#2A6B1F"]
        i = min(len(steps) - 1, int(pa // 12.5) + (1 if pa % 12.5 else 0))
        return steps[i]

    return SheetKind(
        key="pressure", title="실간차압도",
        value_of=lambda a, s: (None if not a or a.pressure_pa is None
                               else f"{a.pressure_pa:g}"),
        color_of=color,
        label_of=lambda v: f"{v}Pa",
        note=("이 압력은 **등급 계단으로 배정한 제안값**이다(12.5Pa 간격). "
              "같은 등급이라도 오염 흐름 경로에 따라 달라진다 - 확정값이 아니다"),
    )


def _ach_kind() -> SheetKind:
    return SheetKind(
        key="ach", title="환기횟수 표시도",
        value_of=lambda a, s: (None if not a or a.ach is None
                               else f"{a.ach:g}"),
        color_of=lambda v: ACH_COLORS.get(v or ""),
        label_of=lambda v: f"{v}회/hr 이상",
        note=("등급별 **설계요구값**(Design Requirements)이다. "
              "1068·1089 환기횟수 표시도 근거. 발열장비가 있는 방은 열부하가 정한다"),
    )


def _hvac_kind() -> SheetKind:
    def color(v):
        # **`hash()` 를 쓰지 않는다** - PYTHONHASHSEED 가 매번 달라 색이 바뀐다.
        #   같은 도면을 두 번 뽑았는데 계통 색이 달라지면 검수자가 다른 도면으로 읽는다.
        if not v:
            return None
        n = sum(ord(ch) * (i + 1) for i, ch in enumerate(v))
        return AHU_COLORS[n % len(AHU_COLORS)]

    return SheetKind(
        key="hvac", title="공조구분도",
        value_of=lambda a, s: a.ahu if a else None,
        color_of=color,
        label_of=lambda v: v,
        note=("계통 구분은 **구역 x 등급으로 나눈 초안**이다. "
              "실제 계통은 열부하·기계실 위치로 정해진다"),
    )


def _fmt(v):
    return None if v is None else f"{v:g}"


def _height_kind() -> SheetKind:
    """`-003 높이표시도`. **천장고는 배정하지 않는다 - 질의서가 준 것만 그린다.**

    등급으로 천장고를 정할 수 없다. 같은 Grade D 라도 타정기가 들어가면 4.5m,
    갱의실은 2.4m 다(도면이 방 이름 옆에 `(4.5m)` 로 적어 둔 이유가 그것이다).
    장비 높이가 정하는 값이라 우리가 고르면 지어내는 것이 된다.
    """
    # 높이 구간별 색. 낮을수록 옅다
    steps = ["#EAF3FB", "#C7E0F4", "#9CC9EA", "#6FAFDD", "#3F92CE"]

    def color(v):
        try:
            h = float(v)
        except (TypeError, ValueError):
            return None
        i = min(len(steps) - 1, max(0, int((h - 2.0) / 0.7)))
        return steps[i]

    return SheetKind(
        key="height", title="높이표시도",
        value_of=lambda a, s: _fmt(getattr(s, "ceiling_h_m", None)),
        color_of=color,
        label_of=lambda v: f"H={v}m",
        note=("천장고는 **질의서가 준 값**이다. 배정하지 않는다 - 같은 등급이라도 "
              "장비 높이가 정한다(타정실 4.5m, 갱의실 2.4m). "
              "값이 없는 방은 칠하지 않았다"),
    )


# 중요도 색. **위험이 높을수록 진하다.** 864 도면이 붉은 계열을 핵심지역에 쓴다
IMPORTANCE_COLORS: dict[str, str] = {
    "1": "#E06666", "2": "#F6B26B", "3": "#FFE599",
    "4": "#B6D7A8", "5": "#D9D9D9",
}


def _importance_kind() -> SheetKind:
    """중요도 구분도. **값은 `RoomShape.importance_level` 에 실려 온다.**

    다른 시트와 달리 `Assignment` 가 아니라 도형에서 읽는다 - 중요도는
    등급에서 계산하는 것이 아니라 **노출 여부**가 먼저 정하기 때문이다
    (864 범례의 우선순위 a-b-c).
    """
    from .importance import LEVELS

    return SheetKind(
        key="importance", title="중요도 구분도",
        value_of=lambda a, s: (None if getattr(s, "importance_level", None) is None
                               else str(s.importance_level)),
        color_of=lambda v: IMPORTANCE_COLORS.get(v or ""),
        label_of=lambda v: f"(LEVEL {v})",
        legend_label_of=lambda v: f"LEVEL {v} {LEVELS[int(v)][0]}",
        note=("분류 기준과 우선순위는 **864 중요도 구분도가 적어 놓은 것**이다 - "
              "a) 의약품 노출여부 b) 노출 정도 c) 청정도. "
              "**노출 여부를 방 이름으로 추정했다** - 제안이지 확정이 아니다. "
              "중요도(제품 품질)와 오염도(독성 노출)는 다른 축이다"),
    )


KINDS: dict[str, SheetKind] = {k.key: k for k in
                               (_grade_kind(), _pressure_kind(),
                                _ach_kind(), _hvac_kind(), _height_kind(),
                                _importance_kind())}


def count_values(rooms: list[RoomShape], assigns: list[Assignment],
                 kind: str) -> int:
    """이 시트가 **방에 적을 값을 몇 개나 갖고 있나.** 0 이면 빈 시트다.

    ## 왜 따로 세나

    `높이표시도` 가 방별 값 0개로 나갔다. 도곽·범례 제목·문·치수는 다 있으니
    파일만 보면 멀쩡한 시트다. **받는 사람은 시트가 있으니 값도 있다고 읽는다.**
    그래서 내보내기 **전에** 셀 수단이 필요하다.

    판정식을 `build_sheet` 과 **글자 그대로 같게** 둔다(`if v`). 다르게 두면
    "0건이라 걸렀는데 그렸으면 값이 있었을" 시트가 생긴다 - 세는 쪽과 그리는
    쪽이 어긋나는 것이 조용한 실패의 전형이다.
    """
    sk = KINDS[kind]
    amap = {a.room_no: a for a in assigns}
    return sum(1 for r in rooms if len(r.polygon) >= 3
               and sk.value_of(amap.get(r.room_no), r))


def sheet_warnings(doc) -> list[str]:
    """`build_sheet` 이 남긴 경고. **호출자가 안 물어도 로그로는 나간다.**

    `build_sheet` 은 `ezdxf` 문서 하나만 돌려주게 돼 있고(파이프라인·동선도가
    그렇게 부른다) 반환형을 바꾸면 그쪽이 깨진다. 그래서 문서에 붙여 두고
    여기로 꺼내 본다. 경고가 있는데 아무도 안 묻는 경우를 대비해
    `logging.WARNING` 으로도 한 번 흘린다 - **조용히 넘어가는 길은 없다.**
    """
    return list(getattr(doc, "gxpai_warnings", []))


def build_sheet(rooms: list[RoomShape], assigns: list[Assignment],
                kind: str, spec: SheetSpec | None = None, doors=None,
                empty_note: str = ""):
    """한 종류의 시트를 만든다. 평면은 같고 채움·라벨만 바뀐다.

    `doors` 를 주면 문을 그린다. **문은 모든 시트에 나온다** - 실제 도면이
    그렇다. 청정도 구분도에도 문이 그려져 있어야 어디로 드나드는지 보인다.
    안 주면 `spec.doors` 를 본다. 둘 다 없으면 **벽을 안 뚫는다** -
    없는 문을 지어내지 않는다.

    `empty_note` 는 **방별 값이 0건일 때** 범례에 적을 한 줄이다. 빈 시트를
    그래도 내보내기로 한 호출자가 준다. 안 주면 아무 말도 안 적는데,
    그건 `flows.py` 처럼 **다른 것을 얹어 채우는** 바탕 평면일 때뿐이다.

    ## 그리는 순서를 지켜라

    채움이 SOLID 해치라 **나중에 그린 것이 앞을 덮는다.** 벽·문을 먼저 그렸더니
    방 채움이 문짝과 호를 통째로 가린 적이 있다(`dxf_writer` 에서 밟았다).
    예외도 안 나고 엔티티 수도 맞아 시험으로는 안 잡힌다. 눈으로 보고서야 안다.
    채움 -> 벽 -> 문 -> 글자 -> 범례 순이다.
    """
    import ezdxf

    sk = KINDS[kind]
    sp = spec or SheetSpec(title=sk.title)
    amap = {a.room_no: a for a in assigns}
    dlist = list(doors if doors is not None else (sp.doors or []))

    doc = ezdxf.new(setup=True)
    doc.units = ezdxf.units.MM
    # **한글 글꼴 스타일을 먼저 만든다.** 안 만들면 AutoCAD 기본 `txt.shx` 로
    #   열려 방 이름이 통째로 네모가 된다. DXF 안 문자열은 멀쩡하니
    #   **파일을 열어 보기 전에는 모른다** - 시험이 문자열만 보면 초록이다
    sp.ensure_style(doc)
    msp = doc.modelspace()

    wall_layer = sp.layers.get("wall", DEFAULT_LAYERS["wall"])
    door_layer = sp.layers.get("door", DEFAULT_LAYERS["door"])
    for name in (*sp.layers.values(), door_layer):
        if name not in doc.layers:
            doc.layers.add(name)
    # 색이 곧 굵기다(CTB). 굵기는 엔티티에 안 넣는다 - 실시도면이 그렇다
    doc.layers.get(wall_layer).color = WALL_COLOR
    doc.layers.get(door_layer).color = DOOR_COLOR

    # ① 채움. **벽 안쪽 면까지만** 칠한다 - 방 폴리곤은 벽 중심선이라
    #    거기까지 칠하면 벽선 하나가 색 속에 묻힌다
    used: list[tuple[str, str]] = []      # (값, 색)
    drawn: list[tuple[RoomShape, str | None]] = []
    for r in rooms:
        if len(r.polygon) < 3:
            continue                      # 방이 아니다. 조용히 건너뛴다
        v = sk.value_of(amap.get(r.room_no), r)
        v = v if v else None              # `count_values` 와 **같은 판정식**
        drawn.append((r, v))
        col = sk.color_of(v) if v else None
        if v and col:
            h = msp.add_hatch(dxfattribs={"layer": sp.layers["fill"]})
            h.rgb = _rgb(col)
            h.paths.add_polyline_path(
                inset_polygon(r.polygon, sp.wall_thickness_mm / 2.0),
                is_closed=True)
            if (v, col) not in used:
                used.append((v, col))

    # ② 벽 -> ③ 문. 붙은 두 방은 벽 하나를 공유하고, 문 자리에서 끊긴다
    walls = build_walls(rooms, sp.wall_thickness_mm,
                        sp.exterior_wall_thickness_mm, sp.tol_mm)
    walls, openings = split_walls_at_doors(walls, dlist)
    draw_walls(msp, walls, wall_layer, sp.tol_mm)
    n_hole = _draw_doors(msp, openings, door_layer, sp, rooms)

    # ④ 글자
    n_val = 0
    for r, v in drawn:
        _room_label(msp, r, v, sk, sp)
        if v:
            n_val += 1

    # ⑤ 범례
    warn = _legend(msp, rooms, sp, sk, used, n_val, empty_note)
    if dlist and n_hole:
        # 경고가 아니라 **집계**다. 열림 방향을 모르는 문이 몇 개인지 도면을
        #   받는 사람이 알아야 한다. 문 일람표의 `방향판단` 과 같은 수다
        LOG.info("%s: 열림 방향을 모르는 문 %d개는 개구부만 그렸다",
                 sp.title, n_hole)
    doc.gxpai_warnings = warn
    for w in warn:
        LOG.warning("%s: %s", sp.title, w)
    return doc


# ─────────────────────────────────────────────── 글자
def _text(msp, s: str, xy, height: float, layer: str, sp: SheetSpec,
          align: str = "CENTER"):
    """글자 하나. **스타일을 붙이는 자리를 여기 하나로 모은다.**

    `add_text` 를 곳곳에서 부르면 언젠가 한 군데를 빠뜨린다. 그러면 그 글자만
    기본 `txt.shx` 로 열려 **네모**가 된다 - 문자열은 멀쩡하니 시험은 초록이고
    파일을 열어 봐야 보인다. 그래서 통로를 하나로 둔다.
    """
    import ezdxf

    return msp.add_text(
        s, height=height,
        dxfattribs={"layer": layer, "style": sp.text_style}
    ).set_placement(
        xy, align=getattr(ezdxf.enums.TextEntityAlignment, align))


def _room_label(msp, r: RoomShape, value: str | None, sk: SheetKind,
                sp: SheetSpec) -> None:
    """방 라벨. **실명 위, 실번호 아래, 그 아래 이 시트의 값.**

    쌓는 순서는 예건 CAD 표준표를 따른다(이름이 맨 위, 번호가 아래).
    줄간격은 `SheetSpec.line_gap_mm`(= 실명 높이 x 2.0)이고 **축척을 탄다** -
    예전엔 `text_height * 1.4` 가 박혀 있었다.
    """
    lx, ly = r.label_xy or _centroid(r.polygon)
    gap = sp.line_gap_mm
    name = r.name or r.room_no
    rows: list[tuple[str, float, str]] = [
        (name, sp.text_height_mm, sp.layers["room_name"])]
    # 이름과 번호가 같으면 두 번 안 쓴다. `RoomShape(no, no, ...)` 로 오는 데가 있다
    if r.room_no and r.room_no != name:
        rows.append((r.room_no, sp.grade_text_height_mm,
                     sp.layers["room_name"]))
    if value:
        rows.append((sk.label_of(value), sp.grade_text_height_mm,
                     sp.layers["grade"]))
    for i, (s, h, layer) in enumerate(rows):
        _text(msp, s, (lx, ly - gap * i), h, layer, sp)


# ─────────────────────────────────────────────── 문
def _draw_doors(msp, openings: list[Opening], layer: str, sp: SheetSpec,
                rooms: list[RoomShape]) -> int:
    """개구부마다 문을 그린다. 돌려주는 값은 **열림 방향을 모른 문의 수.**

    `draw_door` 는 개구부의 +법선 쪽으로 연다. 그래서 `swing_toward` 쪽이
    +법선이 되도록 개구부를 뒤집어 넘긴다(`_facing`).

    `swing_basis == "unknown"` 이면 **문짝도 호도 안 그린다.** 그건 `doors.py`
    가 "정하지 않았다"고 말한 것이고, 그림은 말보다 세다 - 그려 놓으면
    시공사가 그대로 단다. 대신 개구부 양 끝에 문설주 마감선을 긋는다.
    `split_walls_at_doors` 가 그 끝을 `cap=False` 로 열어 두기 때문에
    (문틀이 막는다는 전제) 안 그으면 벽이 뚫린 채로 남는다.
    """
    center = {r.room_no: (r.label_xy or _centroid(r.polygon))
              for r in rooms if len(r.polygon) >= 3}
    n_hole = 0
    for op in openings:
        d = op.door
        if d is not None and not getattr(d, "leaf", True):
            continue                    # 이어진 복도. 문이 아니다
        toward = getattr(d, "swing_toward", None) if d is not None else None
        basis = getattr(d, "swing_basis", "unknown") if d is not None \
            else "unknown"
        if basis == "unknown" or toward not in center:
            _draw_jambs(msp, op, layer)
            n_hole += 1
        else:
            draw_door(msp, _facing(op, center[toward]), layer)
        if d is not None and getattr(d, "door_no", ""):
            _door_tag(msp, op, d.door_no, layer, sp)
    return n_hole


def _facing(op: Opening, target) -> Opening:
    """`target` 쪽이 **+법선**이 되도록 개구부를 뒤집는다.

    `draw_door` 가 여는 쪽은 `_perp(u)` 다. 개구부를 뒤집으면(a<->b, u -> -u)
    법선도 뒤집힌다. 방향을 여기서 정하고 그리는 쪽은 손대지 않는다.
    """
    n = _perp(op.u)
    mid = ((op.a[0] + op.b[0]) / 2.0, (op.a[1] + op.b[1]) / 2.0)
    if _dot(n, (target[0] - mid[0], target[1] - mid[1])) >= 0:
        return op
    return Opening((op.b[0], op.b[1]), (op.a[0], op.a[1]),
                   (-op.u[0], -op.u[1]), op.thickness, op.door)


def _draw_jambs(msp, op: Opening, layer: str) -> None:
    """개구부 양 끝의 문설주 마감선. **문짝은 안 그린다.**"""
    n = _perp(op.u)
    t = op.thickness / 2.0
    for p in (op.a, op.b):
        msp.add_lwpolyline([_add(p, n, t), _add(p, n, -t)],
                           dxfattribs={"layer": layer})


def _door_tag(msp, op: Opening, no: str, layer: str, sp: SheetSpec) -> None:
    """문 번호. **열리는 반대쪽**에 놓는다 - 문짝과 호를 피한다."""
    h = sp.grade_text_height_mm * DOOR_TAG_F
    n = _perp(op.u)
    mid = ((op.a[0] + op.b[0]) / 2.0, (op.a[1] + op.b[1]) / 2.0)
    _text(msp, no, _add(mid, n, -(op.thickness / 2.0 + h)), h, layer, sp)


# ─────────────────────────────────────────────── 범례
def _legend(msp, rooms, sp: SheetSpec, sk: SheetKind,
            used: list[tuple[str, str]], n_val: int = -1,
            empty_note: str = "") -> list[str]:
    """범례 + **출처 한 줄.** 평면이 남긴 여백에 놓는다. 돌려주는 값은 경고 목록이다.

    ## [함정] 범례 제목을 `sk.title` 에서 뽑고 있었다

    `SheetKind` 의 제목은 **종류 이름**이지 시트 제목이 아니다. 호출자가
    제목을 따로 주면(`제조소 평면도`, `동선 종합도`) 도곽에는 그 이름이,
    범례에는 종류 이름(`청정도 구분도`)이 찍혀 **한 파일 안에서 시트 제목이
    두 값**이 됐다. 제목의 출처는 `SheetSpec.title` 하나여야 한다 -
    파이프라인이 도곽에 넣는 값과 같은 것이다.

    ## 자리 - **평면이 도곽에 남긴 여백**에 놓는다

    모듈 docstring 7절을 보라. 한 줄로 줄이면 **범례가 도곽을 키우면 안 된다.**
    도면영역 비율은 고정이라(모든 용지가 A1 을 배율로 줄인 것이다) 평면이
    옆으로 길면 가로가 빠듯하고 위아래로 길면 세로가 빠듯하다.
    빠듯한 쪽에 범례를 붙이면 축척이 한 단 떨어진다 - 실제로 `중요도 구분도`
    한 장만 1/250 으로 떨어졌다. 그래서 **남는 쪽**에 붙인다(`_legend_spot`).
    """
    warn: list[str] = []
    if not rooms:
        return warn
    xs = [p[0] for r in rooms for p in r.polygon]
    ys = [p[1] for r in rooms for p in r.polygon]
    if not xs:
        return warn

    gen = sp.grade_text_height_mm
    box = gen * LEGEND_BOX_F
    row = box * LEGEND_ROW_F
    x0, y, width, room_h, where = _legend_spot(xs, ys, sp, gen)
    top = y

    _text(msp, getattr(sp, "title", "") or sk.title, (x0, y),
          sp.title_height_mm, sp.layers["legend"], sp, "LEFT")
    y -= sp.title_height_mm * sp.line_gap_ratio

    for v, col in used:
        poly = [(x0, y), (x0 + box, y), (x0 + box, y - box), (x0, y - box)]
        msp.add_lwpolyline(poly, close=True,
                           dxfattribs={"layer": sp.layers["legend"]})
        h = msp.add_hatch(dxfattribs={"layer": sp.layers["legend"]})
        h.rgb = _rgb(col)
        h.paths.add_polyline_path(poly, is_closed=True)
        label = sk.legend_text(v)
        dx = box * LEGEND_TEXT_DX_F
        _text(msp, label, (x0 + dx, y - box * 0.7), gen,
              sp.layers["legend"], sp, "LEFT")
        if dx + _est_width(label, gen) > width:
            warn.append(f"범례 항목 `{label}` 이 범례 폭({width:,.0f}mm)을 "
                        "넘는다. 그만큼 도곽이 커지고 축척이 떨어진다")
        y -= row

    # 값이 하나도 없으면 **출처 주기를 적지 않는다.** 없는 값의 출처를 적으면
    #   값이 있다는 말이 된다. 대신 호출자가 준 `내용 없음` 한 줄을 적는다.
    #   `n_val` 을 안 주면(-1) 예전처럼 주기를 적는다 - 옛 호출자를 안 깬다
    note = sk.note if n_val != 0 else (empty_note or "")
    if note:
        nh = gen * NOTE_HEIGHT_F
        # 줄 길이는 **여백과 읽기 편한 폭 중 좁은 쪽**이다. 넘침 판정은
        #   여백(`width`)으로 한다 - 좁게 접은 것은 넘친 것이 아니다
        for i, ln in enumerate(_wrap("※ " + _plain(note), nh,
                                     min(width, gen * NOTE_MAX_COLS))):
            _text(msp, ln, (x0, y), nh, sp.layers["legend"], sp, "LEFT")
            w = _est_width(ln, nh)
            if w > width:
                # 낱말 하나가 통째로 폭보다 길 때만 여기 온다. **알리고 그린다** -
                #   안 그리면 출처가 사라지고, 조용히 그리면 종이를 넘긴다
                warn.append(f"범례 주기 {i + 1}번째 줄이 폭({width:,.0f}mm)을 "
                            f"{w - width:,.0f}mm 넘는다: {ln[:20]}…")
            y -= nh * sp.line_gap_ratio
    used_h = top - y
    if room_h is not None and used_h > room_h:
        warn.append(f"범례({where})가 쓸 수 있는 높이({room_h:,.0f}mm)보다 "
                    f"{used_h - room_h:,.0f}mm 길다. 도곽이 커지고 "
                    "축척이 한 단 떨어질 수 있다")
    return warn


def _legend_spot(xs, ys, sp: SheetSpec, gen: float):
    """범례 자리. `(왼쪽 x, 첫 줄 y, 쓸 수 있는 폭, 쓸 수 있는 높이, 어디)`.

    ## 왜 자리를 계산하나

    도곽은 **모델공간에 그려진 것 전부**를 감싼다(`sheet_frame.content_bbox`).
    그러니 범례를 평면 옆에 붙이면 그만큼 도곽이 커지고, 커진 만큼 축척이
    떨어진다. 실제로 그렇게 됐다 - 주기가 32m(실척)짜리 TEXT 한 개라
    `중요도 구분도` 한 장만 1/250 으로 내려갔다. 같은 벌인데 한 장만 축척이
    다르면 검수자는 도면을 겹쳐 볼 수 없다.

    도면영역 비율(713:558)은 **용지가 달라도 같다** - 예건 서식의 다른 용지는
    A1 을 배율로 줄인 것이기 때문이다. 그래서 평면 비율만 보면 어느 쪽이
    빠듯한지 알 수 있다.

        평면이 옆으로 길다  -> 가로가 빠듯 -> 범례를 **아래**로
        평면이 위아래로 길다 -> 세로가 빠듯 -> 범례를 **오른쪽**으로

    ## [주의] 여백 계산은 어림이다

    치수선(`detail.draw_dimensions`)과 축선(`sheet_frame._draw_grid`)도 평면
    밖으로 나가는데, 그 둘은 이 함수가 돈 **뒤에** 그려지고 축선 길이는 최종
    축척을 타서(축척은 도곽이 정한다) 여기서 정확히 못 뺀다. 치수선 자리
    (`DIM_OFFSET_MM`)만 빼 두고, 그래도 넘치면 `_legend` 가 경고를 남긴다.
    """
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    pw, ph = x1 - x0, y1 - y0
    pad = gen * 10.0                      # 평면에서 떨어지는 거리
    floor = gen * NOTE_MIN_COLS           # 주기 한 줄의 최저 폭
    margin = DIM_OFFSET_MM * 2            # 치수선이 평면 밖에서 쓰는 자리(어림)
    if pw <= 0 or ph <= 0:
        return x0, y0 - (DIM_OFFSET_MM + sp.line_gap_mm), floor, None, "아래"
    free_w = ph * AREA_RATIO - pw         # 세로에 축척을 맞췄을 때 남는 가로
    free_h = pw / AREA_RATIO - ph         # 가로에 맞췄을 때 남는 세로
    if free_w > free_h and free_w - pad - margin >= floor:
        # 오른쪽에 붙이면 **평면 높이 안**에서 끝나야 한다. 아래로 삐져나오면
        #   그쪽이 빠듯한 쪽이라 그만큼 축척이 떨어진다
        return x1 + pad, y1, free_w - pad - margin, ph, "오른쪽"
    return (x0, y0 - (DIM_OFFSET_MM + sp.line_gap_mm), max(pw, floor),
            free_h - margin, "아래")


def _plain(s: str) -> str:
    """도면에 적을 글자에서 **마크다운 강조를 뗀다.**

    주기 원문은 문서에도 쓰이는 것이라 `**굵게**` 가 섞여 있다. CAD 에는 굵게가
    없으니 별표가 글자 그대로 찍힌다 - 도면에 `**등급 계단으로**` 라고 적혀
    나갔다. 원문은 그대로 두고(시험·요약이 읽는다) **그릴 때만** 뗀다.
    """
    return s.replace("**", "")


def _wrap(text: str, height: float, width: float) -> list[str]:
    """글자 폭을 **재서** 줄을 나눈다. 어림하면 넘친 것을 못 잡는다.

    재는 자는 `sheet_frame._est_width` 다 - 도곽이 쓰는 것과 **같은 자**여야
    한다. 다른 자로 재면 여기선 안 넘는데 도곽은 넘친다고 보는 일이 생긴다.

    한글은 띄어쓰기가 드물어 낱말 단위로만 자르면 한 줄이 그대로 폭을 넘는다.
    그래서 낱말 하나가 혼자 폭을 넘으면 **글자 단위로** 자른다.
    """
    if width <= 0:
        return [text]
    out: list[str] = []
    cur = ""
    for word in text.split(" "):
        cand = f"{cur} {word}" if cur else word
        if _est_width(cand, height) <= width:
            cur = cand
            continue
        if cur:
            out.append(cur)
            cur = ""
        if _est_width(word, height) <= width:
            cur = word
            continue
        for ch in word:                 # 낱말 하나가 폭보다 길다
            if _est_width(cur + ch, height) > width and cur:
                out.append(cur)
                cur = ""
            cur += ch
    if cur:
        out.append(cur)
    return out
