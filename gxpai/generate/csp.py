"""**복도를 뼈대로 한 CSP 배치.** OR-Tools CP-SAT (모듈 ②). 신규 (2026-07-31).

## 격자 배치가 왜 부족했나

`layout_grid.py` 는 방을 줄줄이 늘어놓는다. 그러면 두 가지가 반드시 어긋난다.

    등급 급변    CNC 옆에 C 가 붙는다. 격자는 등급을 안 본다 (ADJ-001)
    복도 없음    실제 도면은 **복도가 뼈대**다. 방은 복도에 붙는다

리허설이 그것을 그대로 보여 줬다 - 위반 목록이 곧 이 모듈이 풀어야 할 제약이었다.

## 뼈대: 등급 구역마다 복도 하나

실제 도면이 그렇게 생겼다. 979 는 청정복도(C)와 퇴실복도(C)가 따로 있고,
1068 은 등급대마다 복도가 갈린다. 그래서 이렇게 짓는다.

    [NC 구역]--에어락--[CNC 구역]--에어락--[D 구역]--에어락--[C 구역]--에어락--[B 구역]
       복도NC            복도CNC          복도D           복도C          복도B

**등급 구역을 서열 순으로 잇는다.** 그러면 ADJ-001(등급 급변)이 구조적으로 안 난다 -
값을 맞춰서가 아니라 **한 칸 차이 나는 구역끼리만 닿게 만들어서**다.
그리고 그 사이에 전실을 넣으니 ADJ-007(완충구역)도 함께 풀린다.

건너뛴 등급이 있으면(D 다음이 바로 B) **에어락 하나로 안 된다.** 그때는
`grade_gap` 경고를 남긴다. 배치로 숨기지 않는다 - 설계자가 볼 문제다.

## CP-SAT 가 정하는 것: 복도를 낀 두 줄의 순서

구역 안에서는 방들이 다 같은 등급이라 등급 제약이 할 일이 없다.
대신 **공정 순서**가 남는다. 실제 도면은 공정 흐름대로 방을 늘어놓는다.

    칭량 -> 혼합 -> 과립 -> 건조 -> 정립 -> 타정 -> 코팅 -> 선별 -> 포장

그래서 CP-SAT 는 방을 복도 양쪽 자리에 넣되, **공정이 이어지는 방끼리 가깝게**
놓는 배치를 찾는다. 마주 보는 자리는 복도를 사이에 두므로 벽으로는 안 닿는다
(그래서 인접 규칙에도 안 걸린다). 그것이 실제 도면의 모습이다.

## 면적·천장고: 잰 값이 있으면 잰 값 (2026-08-01)

면적을 인원수·장비수량·보관량으로 **추정**해 왔다. 발주처 자료에 잰 값이
있으면 `place(metrics=...)` 로 넘긴다(`ingest/room_metrics.py`).
이름이 맞는 방만 바뀌고 나머지는 그대로 추정이다.

**어느 쪽인지 반드시 적는다.** `area_basis` 가 `"실측"` / `"추정"` 이고
`area_source` 에는 출처 시설까지 들어간다. 섞어 놓고 나중에 못 가리면
추정을 확정으로 읽게 된다.

## 건물 외곽: 받으면 그 안에, 안 받으면 크기를 알린다 (2026-08-01)

`place(site=(폭_mm, 깊이_mm))`. 주면 그 안에 들어가게 줄을 접고,
**못 들어가면 경고를 남기고 그대로 내보낸다** - 억지로 우겨 넣어 방을
겹치게 하지 않는다. 안 주면 `max_row_mm` 으로 접되 평면 크기와 채움률을
경고에 적는다. 전에는 아무도 안 알려서 채움률 33% 짜리 평면이 조용히 나갔다.

## 하지 않는 것

- **못 푸는 것을 푼 척하지 않는다.** 시간 안에 최적해를 못 찾으면 그 사실을
  `warnings` 에 적는다. 조용히 나쁜 배치를 내놓지 않는다.
- **대지를 지어내지 않는다.** 발주처가 안 주면 우리가 잡은 값임을 밝힌다.
- **방을 겹치지 않게 하는 것이 크기를 맞추는 것보다 먼저다.**
- OR-Tools 가 없으면 **터지지 않고** 공정 순서 정렬로 물러난다.
  다만 `solver='fallback'` 이라고 밝힌다. 어느 쪽으로 나온 배치인지 알아야 한다.
- 문을 아직 놓지 않는다. 그래서 `via_door` 는 여전히 None 이고, 문을 보는 규칙은
  판정하지 않는다. 그것이 맞다 - 없는 것을 있다고 하지 않는다.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..ingest.questionnaire import SpecRoom
from .dxf_writer import RoomShape
from .layout_grid import ASPECT, WALL_MM, area_for

# 등급 서열. 저장소 관례대로 **클수록 깨끗하다.**
RANK: dict[str, int] = {"A": 5, "B": 4, "C": 3, "D": 2,
                        "E": 1, "F": 1, "G": 1, "CNC": 1, "NC": 0}

# 복도 폭(mm). 실측 - 1116 주기 `주통로 2,400`, 일반 통로 1,800.
#   **좁게 잡으면 장비가 못 들어간다.** 주통로 값을 쓴다.
CORRIDOR_W_MM = 2_400.0
# 구역 사이 띄우기(mm). 에어락이 여기 들어간다
#   [주의] 이 값은 **아무 데서도 안 쓴다.** 구역을 벌리는 것은 경계 사슬의
#   길이뿐이다. 0 으로 놔둔 채 이름만 있으니 "구역 간격은 0 으로 정했다"로
#   읽힌다 - 사실은 그런 조절 손잡이가 없다. 저장소 전체 grep 으로 확인했다
ZONE_GAP_MM = 0.0
# 에어락 한 칸 크기(mm). 실측 - `AIR LOCK (3000x4000H)` (859 범례)
AIRLOCK_W_MM = 3_000.0

# 공정 흐름. **우리가 지은 순서가 아니라** 질의서 표의 공정 칸 순서이자
#   내용고형제 도면 세트가 실제로 늘어놓는 순서다(관찰기록 015).
PROCESS_FLOW: tuple[str, ...] = (
    "입고", "자재", "칭량", "혼합", "과립", "건조", "정립", "타정",
    "코팅", "선별", "충전", "공정검사", "포장", "보관", "출고",
)
# 사람 동선. 이 순서로 이어져야 한다(별표1 제4호 타목)
GOWN_FLOW: tuple[str, ...] = ("탈의", "샤워", "갱의", "전실")
# **사람 갈래가 아닌 전실.** `GOWN_FLOW` 에 `전실` 이 있어서 `물류전실` 이
#   사람 사슬로 들어갔다. 지엘라파 질의서에서 경계 사슬 41,873 mm 중
#   22,031 mm(53%)가 자재용 방이었다 - 물건이 사람 갱의 동선에 낀 것이다.
#   `csp.py` 주석은 "사람과 물건은 따로 들어간다"고 적어 놨는데 코드가 반대로 갔다.
#   `전실` 자체를 빼면 `무균전실` 을 못 알아본다. **앞 낱말로만** 가른다.
MATERIAL_WORDS: tuple[str, ...] = ("물류", "자재", "물품", "패스박스", "해치",
                                   "이송", "PASSBOX", "PASS BOX")

# CP-SAT 에 줄 시간(초). 넘으면 그때까지 가장 좋은 답을 쓰고 **그렇게 적는다**
SOLVER_SECONDS = 5.0

# 한 줄이 이보다 길어지면 접는다(mm). **우리가 고른 수가 아니라 대지가 정한다** -
#   발주처가 대지를 주면 그 값을 쓴다. 없으면 이 값을 쓰되 기본값임을 밝힌다.
#   30m 는 건축법 보행거리 기준이고, 복도 절반이 그 안에 들도록 잡은 값이다.
MAX_ROW_MM = 36_000.0


@dataclass
class PlaceResult:
    rooms: list[RoomShape]
    solver: str = ""                     # cp-sat | cp-sat(시간초과) | fallback
    warnings: list[str] = field(default_factory=list)
    zones: list[dict] = field(default_factory=list)
    # **넣었는데 안 놓인 방.** 비어 있어야 정상이다.
    #   비어 있지 않으면 그 방들은 도면에 없다 - 요약이 반드시 알려야 한다
    missing: list[str] = field(default_factory=list)


def _flow_index(room: SpecRoom) -> int | None:
    """이 방이 공정 흐름의 몇 번째인가. 모르면 None."""
    hay = f"{room.process or ''} {room.name}"
    for i, w in enumerate(PROCESS_FLOW):
        if w in hay:
            return i
    return None


def _gown_index(room: SpecRoom) -> int | None:
    """갱의 사슬의 몇 번째인가. 아니면 None.

    **`충전실` 은 `전실` 을 품는다.** 그냥 `in` 으로 보면 `무균충전실` 이
    갱의 사슬로 들어가 **구역 경계 에어락에 놓인다** - 무균 시설에서 가장
    중요한 방이 통로가 되는 것이다. 높이표시도에 충전실 천장고가 안 나와서
    발견했다(경계 사슬은 천장고를 안 싣는다).

    `_regime` 이 이미 같은 함정을 풀어 놨다(`변전실`·`발전실`도 마찬가지).
    낱말이 나온 자리가 부정 낱말에 삼켜졌는지 보는 함수를 그대로 쓴다.

    **자재용 방은 사람 사슬이 아니다.** `물류전실` 이 `전실` 때문에 여기로
    들어와 경계 사슬 절반을 차지했다. 물건이 갱의실을 지나면 교차오염이다.

    [어긋나는 곳] `compliance/checks/adj_002.is_gowning()` 은 여전히
    `물류전실` 을 관문으로 센다. 배치는 관문으로 안 쓰는데 규칙은 관문으로
    치니 **ADJ-002 가 거짓 통과할 수 있다.** 그 파일은 이번에 못 고쳤다 -
    `place()` 가 두 함수의 답이 갈리는 방을 세어 경고로 낸다.
    """
    from ..compliance.checks._regime import NOT_AIRLOCK, _occurs_unabsorbed

    hay = f"{room.process or ''} {room.name}".replace(" ", "").upper()
    if any(w.replace(" ", "").upper() in hay for w in MATERIAL_WORDS):
        return None
    negs = [w.upper() for w in NOT_AIRLOCK]
    for i, w in enumerate(GOWN_FLOW):
        if _occurs_unabsorbed(hay, w.upper(), negs):
            return i
    return None


def _order_within_zone(rooms: list[SpecRoom], seconds: float
                       ) -> tuple[list[int], str]:
    """구역 안 방들의 자리를 정한다. 돌려주는 것은 **자리 번호**(0..2n-1).

    자리 번호 `p` 는 `p // 2` 번째 칸의 `p % 2` 쪽(0=아래, 1=위)이다.
    공정이 이어지는 방끼리 **칸 거리**가 가깝게 만드는 것이 목표다.
    """
    n = len(rooms)
    if n <= 1:
        # **풀 것이 없다.** 여기서 "cp-sat" 이라고 답하면 한 방짜리 구역들이
        #   진짜로 물러난 구역을 가려 버린다(시험이 잡았다). 빈 문자열로 답한다
        return list(range(n)), ""

    # 흐름 순서를 아는 방들만 목적함수에 넣는다. 모르는 방은 자유롭게 놓인다
    flow = [_flow_index(r) for r in rooms]
    gown = [_gown_index(r) for r in rooms]
    pairs: list[tuple[int, int, int]] = []      # (i, j, 가중치)
    known = [i for i in range(n) if flow[i] is not None]
    known.sort(key=lambda i: flow[i])
    for a, b in zip(known, known[1:], strict=False):
        # 흐름이 멀수록 붙어 있을 이유가 약하다
        gap = flow[b] - flow[a]
        pairs.append((a, b, 10 if gap <= 1 else 3))
    gk = [i for i in range(n) if gown[i] is not None]
    gk.sort(key=lambda i: gown[i])
    for a, b in zip(gk, gk[1:], strict=False):
        pairs.append((a, b, 12))            # 갱의 사슬은 더 세게 묶는다

    try:
        from ortools.sat.python import cp_model
    except ImportError:
        return _fallback_order(rooms, flow, gown), "fallback"

    cols = math.ceil(n / 2)
    slots = cols * 2
    m = cp_model.CpModel()
    pos = [m.NewIntVar(0, slots - 1, f"p{i}") for i in range(n)]
    m.AddAllDifferent(pos)
    col = [m.NewIntVar(0, cols - 1, f"c{i}") for i in range(n)]
    for i in range(n):
        # 자리 -> 칸. `p // 2` 를 정수 나눗셈 제약으로 건다
        m.AddDivisionEquality(col[i], pos[i], 2)

    # **가깝게만 두면 순서가 뒤집힌다.** 칭량이 타정 오른쪽에 놓여도 거리는 같다.
    #   실제 도면은 공정 흐름을 한 방향으로 늘어놓는다 - 그것이 동선이다.
    #   그래서 흐름을 아는 방끼리는 **칸 순서를 강제**한다(같은 칸은 허용 -
    #   복도 마주 보는 두 자리는 같은 칸이다).
    for a, b in zip(known, known[1:], strict=False):
        m.Add(col[a] <= col[b])
    for a, b in zip(gk, gk[1:], strict=False):
        m.Add(col[a] <= col[b])

    terms = []
    for a, b, w in pairs:
        d = m.NewIntVar(0, cols, f"d{a}_{b}")
        m.AddAbsEquality(d, col[a] - col[b])
        terms.append(w * d)
    if terms:
        m.Minimize(sum(terms))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.num_search_workers = 4
    st = solver.Solve(m)
    if st == cp_model.OPTIMAL:
        return [solver.Value(p) for p in pos], "cp-sat"
    if st == cp_model.FEASIBLE:
        return [solver.Value(p) for p in pos], "cp-sat(시간초과)"
    # 못 풀었다. **조용히 아무 배치나 내지 않는다** - 물러난 사실을 밝힌다
    return _fallback_order(rooms, flow, gown), "fallback"


def _fallback_order(rooms, flow, gown) -> list[int]:
    """OR-Tools 가 없거나 못 풀었을 때. **공정 순서로 줄만 세운다.**"""
    n = len(rooms)
    key = [(flow[i] if flow[i] is not None else 99,
            gown[i] if gown[i] is not None else 99, i) for i in range(n)]
    order = [i for _, _, i in sorted(key)]
    pos = [0] * n
    for slot, i in enumerate(order):
        pos[i] = slot
    return pos


def _box(x0, y0, w, h) -> list[tuple[float, float]]:
    return [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]


def _metric_of(metrics, room: SpecRoom):
    """발주처 자료에서 이 방의 잰 값을 찾는다. 없으면 None.

    `metrics` 는 `ingest.room_metrics.RoomMetrics` 이거나
    `{방이름: {면적_m2, 천장고_m, ...}}` 인 평범한 dict 다. 둘 다 받는다 -
    쓰는 쪽이 우리 dataclass 를 꼭 써야 할 이유가 없다.
    """
    if metrics is None:
        return None
    get = getattr(metrics, "get", None)
    if get is None:
        return None
    m = get(room.name)
    if m is None:
        return None
    if isinstance(m, dict):
        # dict 로 받은 것은 `RoomMetric` 흉내만 낸다. 없는 칸은 None 이다
        class _D:
            area_m2 = m.get("면적_m2", m.get("area_m2"))
            ceiling_h_m = m.get("천장고_m", m.get("ceiling_h_m"))
            source = m.get("출처", m.get("source", "발주처 자료(출처 미기재)"))
        return _D()
    return m


def _dims(room: SpecRoom, metric=None) -> tuple[float, float, float, str, str]:
    """방 하나의 가로·세로(mm)와 면적(㎡)·근거·근거 종류.

    **실측과 추정을 섞어 놓고 나중에 못 가리면 안 된다.** 다섯째 값이
    `"실측"` / `"추정"` 이고, 넷째 값(`area_source`)에도 그 말이 들어간다.

    실측을 쓸 때도 **추정치를 지우지 않고 근거 문자열에 남긴다.** 둘이 얼마나
    벌어지는지가 그 자체로 정보고, `doors.py:236` 이 `area_source` 의
    `장비수량` 을 보고 문 폭을 정하기 때문이다 - 지우면 장비 반입문이
    조용히 일반문으로 바뀐다.
    """
    est_a, est_src = area_for(room)
    a_m2, src, basis = est_a, est_src, "추정"
    got = getattr(metric, "area_m2", None)
    if got:
        a_m2 = float(got)
        src = (f"실측 {a_m2:g}㎡ - {getattr(metric, 'source', '발주처 자료')}"
               f" [추정치는 {est_a:g}㎡ / {est_src}]")
        basis = "실측"
    h = math.sqrt(a_m2 * 1_000_000.0 / ASPECT)
    return h * ASPECT, h, a_m2, src, basis


def _fold(col_w: list[float], limit: float) -> list[list[int]]:
    """칸을 줄로 쪼갠다. **평균 칸폭으로 나누지 않는다.**

    전에는 `per = int(cols * limit / width)` 로 칸 수를 균등하게 잘랐다.
    칸폭이 4,427 부터 8,197 까지 제각각이라 D 구역에서 두 줄이 상한
    36,000 을 넘고(38,591 / 39,250) 한 줄은 반도 안 찼다(16,605).
    **접기를 걸어 놓고 상한을 넘긴 것이다.** 왼쪽부터 실제 폭을 더하며 끊는다.
    """
    if not col_w:
        return [[]]
    if not limit:
        return [list(range(len(col_w)))]
    chunks: list[list[int]] = []
    cur: list[int] = []
    w = 0.0
    for c, cw in enumerate(col_w):
        add = cw + (WALL_MM if cur else 0.0)
        if cur and w + add > limit:
            chunks.append(cur)
            cur, w, add = [], 0.0, cw
        cur.append(c)
        w += add
    if cur:
        chunks.append(cur)
    return chunks or [[]]


# 경계 사슬 한 칸의 깊이/폭 상한. 폭을 방 폭 그대로 쓰면 사슬이 x 를 42m 먹었고,
#   높이를 복도 반쪽(1,200)에 못 박아 **갱의실 면적이 26㎡ 에서 7.2㎡ 로 줄어**
#   그 값이 산출물에 그대로 나갔다. 이제 폭은 에어락 폭으로 묶고 깊이를 면적에서
#   낸다 - **그리는 면적과 적는 면적이 같아진다.** 다만 너무 홀쭉해지지 않게 상한을 둔다
LINK_ASPECT = 2.0


def _link_dims(a_m2: float) -> tuple[float, float]:
    """경계 사슬 한 칸의 폭·깊이(mm). 넓이는 `a_m2` 를 정확히 지킨다."""
    w = max(AIRLOCK_W_MM, math.sqrt(a_m2 * 1_000_000.0 / LINK_ASPECT))
    return w, a_m2 * 1_000_000.0 / w


def place(rooms: list[SpecRoom], *, rank: dict[str, int] | None = None,
          seconds: float = SOLVER_SECONDS,
          include_unneeded: bool = False,
          gowning_on_boundary: bool = True,
          max_row_mm: float = MAX_ROW_MM,
          metrics=None,
          site: tuple[float, float] | None = None) -> PlaceResult:
    """등급 구역을 서열 순으로 잇고, 구역마다 복도 양쪽에 방을 놓는다.

    `metrics`
        발주처가 준 **잰 값**(`ingest.room_metrics.load()` 의 결과나
        `{방이름: {면적_m2, 천장고_m}}` dict). 이름이 맞는 방은 그 면적·천장고를
        쓰고 나머지는 지금처럼 추정한다. **어느 쪽인지 `area_source` 와
        `area_basis` 에 반드시 적는다** - 섞이면 나중에 못 가린다.
        붙은 방 수와 못 붙인 이유는 `warnings` 에 센다.

    `site`
        건물 외곽 `(폭_mm, 깊이_mm)`. 주면 그 안에 들어가게 줄을 접고,
        **못 들어가면 경고를 남기고 그대로 내보낸다.** 억지로 우겨 넣어
        방을 겹치게 하지 않는다 - 겹친 도면은 도면이 아니다.
        안 주면 지금처럼 `max_row_mm` 으로 접되 **평면 크기와 채움률을
        경고에 적는다.** 전에는 아무도 안 알렸고, 그래서 채움률 33% 짜리
        평면이 조용히 나갔다.
    """
    rk = rank or RANK
    warnings: list[str] = []

    todo = [r for r in rooms if include_unneeded or r.needed]

    # **층을 한 장에 뭉개지 않는다.** 지금 배치기는 평면 한 장만 만든다.
    #   질의서가 층을 알려 줬는데 그대로 한 층에 늘어놓으면, 서로 다른 층 방이
    #   맞닿은 것으로 보여 인접 규칙과 피난 거리가 **전부 틀린 근거로 판정된다.**
    #   지금은 못 나눈다. 그러면 **못 나눈다고 크게 적는다** - 조용히 넘어가면
    #   산출물이 1층짜리 시설처럼 보인다(실제 시설은 2~5층이었다).
    floors = sorted({r.floor for r in todo if getattr(r, "floor", None)})
    if len(floors) > 1:
        warnings.append(
            f"**질의서에 층이 {len(floors)}개 있는데 한 평면에 배치했다**"
            f"({', '.join(floors)}). 배치기가 아직 층을 못 나눈다 - "
            "서로 다른 층 방이 맞닿은 것으로 보여 **인접 규칙과 피난 거리가 "
            "틀린 근거로 판정된다.** 층별로 나눠 돌리고 결과를 합쳐야 한다")
    # 등급 없는 방은 배치에서 뺀다. **모르는 등급을 아무 구역에 넣으면
    #   그 구역 등급을 그 방에 씌우는 것**이 된다
    ungraded = [r for r in todo if not r.grade or r.grade not in rk]
    todo = [r for r in todo if r.grade and r.grade in rk]
    if ungraded:
        warnings.append(
            f"등급을 모르는 방 {len(ungraded)}개를 배치에서 뺐다: "
            + ", ".join(r.name for r in ungraded[:6])
            + (" 등" if len(ungraded) > 6 else "")
            + ". **등급을 모르는 방을 아무 구역에 넣으면 그 구역 등급을 "
              "그 방에 씌우는 것이 된다**")

    zones = sorted({r.grade for r in todo}, key=lambda g: rk[g])
    # 서열이 두 칸 이상 벌어진 경계는 에어락 하나로 못 잇는다. **숨기지 않는다**
    for a, b in zip(zones, zones[1:], strict=False):
        if rk[b] - rk[a] > 1:
            warnings.append(
                f"등급 {a} 다음이 바로 {b} 다({rk[b] - rk[a]}단계). "
                "에어락 하나로 이을 수 없다 - 중간 등급 구역이 빠졌는지 "
                "발주처 확인이 필요하다")

    out: list[RoomShape] = []
    zone_info: list[dict] = []
    solvers: set[str] = set()
    seq = 0
    x_cursor = 0.0

    # ── 1차: 구역마다 자리를 풀고 치수만 잰다. **아직 그리지 않는다**
    #
    #   복도 y 를 구역마다 따로 잡았더니 복도들이 서로 다른 높이에 놓였다.
    #   그러면 전실이 한쪽 복도에만 닿는다 - **문이 하나인 전실은 에어락이 아니다.**
    #   문 배치기가 그 사실을 경고로 잡아 줘서 알았다.
    #   복도는 **하나의 직선**이어야 한다. 그래서 y 를 전 구역 공통으로 잡는다.
    #
    # **갱의실은 복도 옆이 아니라 구역 경계 위에 놓는다.**
    #   처음엔 갱의실을 일반 작업실처럼 복도 옆에 놨다. 그랬더니 동선을 그려 봤을 때
    #   사람이 `탈의실 -> 복도 -> 전실 -> 복도 -> 무균실` 로 **갱의실을 안 지나고**
    #   들어갔다. ADJ-002 는 전실도 관문으로 치니 울지 않았다 - 규칙은 통과하는데
    #   도면은 틀린 것이다. **동선도를 그려 봐야 보이는 결함**이었다.
    #   실제 시설은 갱의실이 곧 구역 경계다. 그래서 경계 사슬에 끼워 넣는다.
    gowns_by_zone: dict[str, list] = {}
    if gowning_on_boundary:
        # **첫 구역은 빼면 안 된다.** 경계 사슬은 `구역 -> 다음 구역` 사이에만 놓는데,
        #   `zones[0]` 은 앞 구역이 없어 그 갱의류가 **어디에도 안 놓인다.**
        #
        #   지엘라파 질의서에서 이것 때문에 방 8개가 조용히 사라졌다
        #   (칭량탈의실, 탈의실 남녀 각 2, 갱의실 남녀, 물류전실).
        #   `zones[0]` 이 CNC 라 탈의실이 통째로 증발했다.
        #   예외도 안 나고 요약은 "그린 방 64개"라 적었다 - 계단 도형이 섞여
        #   수가 오히려 늘어 보였다.
        #
        #   첫 구역의 갱의류는 **그 구역 안에 그냥 둔다.** 바깥에서 들어오는
        #   입구 순서(외부 -> 탈의 -> 갱의 -> 첫 구역)라 경계가 아니라 구역 내부다.
        for g in zones[1:]:
            gs = [r for r in todo if r.grade == g and _gown_index(r) is not None]
            gs.sort(key=_gown_index)
            gowns_by_zone[g] = gs

    # **배치와 규칙이 어긋나는 곳을 적는다.** `_gown_index` 는 자재용 전실을
    #   사람 사슬에서 뺐는데 `adj_002.is_gowning()` 은 여전히 관문으로 센다.
    #   그 파일은 이번에 못 고쳤다(다른 작업자 몫). **어긋난 채로 두되 숨기지 않는다** -
    #   규칙이 관문으로 치면 ADJ-002 가 그 방을 지난 경로를 통과로 읽는다.
    try:
        from ..compliance.checks.adj_002 import is_gowning as _is_gowning
    except Exception:                                    # pragma: no cover
        _is_gowning = None                               # type: ignore[assignment]
    if _is_gowning is not None:
        div = [r.name for r in todo
               if _gown_index(r) is None and _is_gowning(r.name)]
        if div:
            warnings.append(
                f"배치는 자재용 방 {len(div)}개를 사람 갱의 사슬에서 뺐는데"
                f"(`{', '.join(sorted(set(div))[:5])}`) "
                "**`adj_002.is_gowning()` 은 여전히 관문으로 센다.** "
                "규칙이 그 방을 관문으로 치면 ADJ-002(갱의실 우회)가 "
                "**거짓 통과**할 수 있다 - 두 함수를 맞춰야 한다")

    # 잰 값이 몇 방에 붙었나. **붙은 것과 못 붙인 것을 같이 센다**
    n_metric = 0
    metric_miss: list[str] = []

    def _measured(r: SpecRoom):
        nonlocal n_metric
        m = _metric_of(metrics, r)
        if m is not None and getattr(m, "area_m2", None):
            n_metric += 1
        elif metrics is not None:
            why = getattr(metrics, "why_not", lambda _n: "")(r.name) or "값이 없다"
            metric_miss.append(f"{r.name}({why})")
        return m

    plans = []
    for g in zones:
        # **`id()` 로 뺀다.** `SpecRoom` 은 평범한 dataclass 라 `__eq__` 가 필드
        #   전체를 본다. 이름·공정·비고가 똑같은 두 행이 있으면 `r not in ...` 이
        #   갱의실이 아닌 방까지 같이 뺐다. 지엘라파에서는 공정이 갈려 안 터졌을 뿐이다
        skip = {id(r) for r in gowns_by_zone.get(g, ())}
        grp = [r for r in todo if r.grade == g and id(r) not in skip]
        pos, solver_used = _order_within_zone(grp, seconds)
        solvers.add(solver_used)
        cols = math.ceil(len(grp) / 2)
        by_slot = {pos[i]: i for i in range(len(grp))}
        mets = [_measured(r) for r in grp]
        dims = [_dims(r, m) for r, m in zip(grp, mets, strict=True)]
        col_w = [0.0] * cols
        for slot, i in by_slot.items():
            col_w[slot // 2] = max(col_w[slot // 2], dims[i][0])
        h_lo = max([dims[by_slot[s]][1] for s in by_slot if s % 2 == 0],
                   default=0.0)
        h_up = max([dims[by_slot[s]][1] for s in by_slot if s % 2 == 1],
                   default=0.0)
        width = sum(col_w) + WALL_MM * max(0, cols - 1)
        plans.append({"grade": g, "grp": grp, "by_slot": by_slot,
                      "dims": dims, "mets": mets, "col_w": col_w, "h_lo": h_lo,
                      # 이 구역 줄 피치의 상한. 접기 전에 알아야 줄 수를 정할 수 있다
                      "pitch_max": h_lo + h_up + CORRIDOR_W_MM + 3 * WALL_MM,
                      "solver": solver_used, "zone_w": width})

    # ── 경계 사슬을 **먼저 잰다.** 대지 폭에서 사슬 몫을 빼야 구역에 줄 몫이 나온다
    #   (이름, 등급, 폭, 깊이, 근거, kind, 천장고)
    chains: list[list[tuple[str, str, float, float, str, str, object]]] = []
    for zi in range(max(0, len(zones) - 1)):
        g, nxt = zones[zi], zones[zi + 1]
        links: list[tuple[str, str, float, float, str, str, object]] = [(
            f"{g}-{nxt} 전실", g, AIRLOCK_W_MM, AIRLOCK_W_MM,
            "에어락 3,000(859 범례 `AIR LOCK (3000x4000H)`). "
            "**깊이는 폭과 같게 잡았다 - 범례가 준 것은 폭과 천장고뿐이다**",
            "airlock", None)]
        for r in gowns_by_zone.get(nxt, []):
            m = _measured(r)
            _w, _h, a_m2, src, _basis = _dims(r, m)
            lw, lh = _link_dims(a_m2)
            ch = r.attrs.get("ceiling_height_m")
            if ch is None and getattr(m, "ceiling_h_m", None):
                ch = float(m.ceiling_h_m)
            # **갱의실도 진짜 방이다.** 천장고를 안 실으면 높이표시도에서
            #   갱의실만 빠진다 - 경계에 놨다는 이유로 정보가 사라지면 안 된다
            links.append((r.name, nxt, lw, lh,
                          f"{src} (구역 경계에 놓았다)", "gowning", ch))
        chains.append(links)
    chain_w = [sum(x[2] for x in ln) + WALL_MM * max(0, len(ln) - 1)
               for ln in chains]

    # ── 줄 상한을 정한다. **대지를 받으면 대지가 정한다**(주석만 그렇게 적어 놓고
    #   대지를 받는 통로가 코드에 없었다). 안 받으면 `max_row_mm` 을 쓴다
    site_w = site_d = None
    if site:
        site_w, site_d = float(site[0]), float(site[1])

    # ── 줄 피치를 **구역마다 하나로 고정한다.** 전에는 줄마다 그 줄 방 높이로
    #   내려서 피치가 14,952 / 16,281 / 12,524 로 제각각이었다. 층고나 구조
    #   그리드 같은 고정 기준이 없으니 왼쪽 아래가 계단처럼 흘러내렸다.
    #
    #   전 구역 공통 하나로 잡아 봤더니 얕은 구역까지 가장 깊은 구역 피치를
    #   따라가 평면 깊이가 84m 에서 93m 로 **오히려 나빠졌다.** 구역 안에서만
    #   맞추면 된다 - 구역은 x 로 나란히 서니 y 가 서로 맞을 이유가 없다.
    def _apply(p: dict, lim: float) -> None:
        p["chunks"] = _fold(p["col_w"], lim)
        p["limit"] = lim
        by_slot, dims = p["by_slot"], p["dims"]
        pit = 0.0
        for a, b in zip(p["chunks"], p["chunks"][1:], strict=False):
            h_lo_now = max([dims[by_slot[c * 2]][1] for c in a
                            if c * 2 in by_slot], default=0.0)
            h_up_next = max([dims[by_slot[c * 2 + 1]][1] for c in b
                             if c * 2 + 1 in by_slot], default=0.0)
            pit = max(pit, h_lo_now + h_up_next + CORRIDOR_W_MM + 3 * WALL_MM)
        p["pitch"] = pit
        n = len(p["chunks"])
        rw = [sum(p["col_w"][c] for c in ch) + WALL_MM * max(0, len(ch) - 1)
              for ch in p["chunks"]]
        p["row_w"] = max(rw, default=0.0)
        # 그릴 때와 **같은 식으로** 센다. 여기서 어림하면 대지에 든다고 해 놓고
        #   실제로는 넘는 일이 난다 - 그러면 경고가 거짓말이 된다.
        #   오른쪽 세로 복도는 가장 긴 줄이 첫 줄이 아닐 때만 선다
        spines = 0
        if n > 1:
            last = max(i for i, w in enumerate(rw) if w >= p["row_w"] - 1.0)
            spines = 2 if last > 0 else 1
        p["draw_w"] = p["row_w"] + CORRIDOR_W_MM * spines
        # 이 구역이 먹는 깊이. 줄 사이는 피치, 첫 줄과 끝 줄은 방 깊이가 남는다
        p["draw_d"] = (n - 1) * pit + p["pitch_max"] - WALL_MM

    # ── **줄 수를 외접 사각형이 가장 작아지는 쪽으로 고른다.**
    #
    #   구역마다 같은 상한을 주면 CNC 는 2줄, D 는 5줄이 됐다. 줄 수가 다르면
    #   짧은 구역 아래가 통째로 빈다 - 채움률 33%의 큰 몫이 그 구멍이었다.
    #   그렇다고 깊이를 억지로 맞추면 CNC 가 8줄(한 줄에 칸 하나)로 접혀
    #   폭 10m x 깊이 97m 짜리 탑이 된다. **둘 다 실제 공장 모양이 아니다.**
    #
    #   그래서 줄 수를 어림으로 정하지 않는다. 구역마다 줄 수를 1..칸수 로
    #   **실제로 접어 보고** 폭·깊이를 재 둔 뒤, 구역 조합 중 외접 사각형
    #   넓이가 가장 작은 것을 고른다. 깊이 상한 Y 를 하나 정하면 구역마다
    #   답이 하나로 정해지므로(그 상한 안에서 가장 폭이 좁은 줄 수) 볼 것은
    #   Y 후보 수뿐이다. 구역이 여섯이어도 몇백 번이면 끝난다.
    #
    #   **줄 상한(보행거리)은 양보하지 않는다.** 상한을 지키는 답이 하나라도
    #   있으면 그 안에서만 고른다. 하나도 없으면(방 하나가 상한보다 넓다)
    #   전부를 후보로 두고 아래에서 경고를 낸다.
    opts: list[list[dict]] = []
    for p in plans:
        cols = max(1, len(p["col_w"]))
        mc = max(p["col_w"], default=0.0)
        by_rows: dict[int, dict] = {}
        for r in range(1, cols + 1):
            _apply(p, 0.0 if r == 1 else max(mc, p["zone_w"] / r))
            n = len(p["chunks"])
            cand = {"limit": p["limit"], "rows": n, "w": p["draw_w"],
                    "d": p["draw_d"], "row_w": p["row_w"],
                    # **한 줄에 칸이 둘은 있어야 한다.** 칸 하나짜리 줄은 복도가
                    #   방 두 개만 보고 끝난다. 그렇게 접으면 외접 사각형은 줄지만
                    #   복도가 줄 수만큼 늘어 도면이 탑이 된다(CNC 8줄 x 1칸,
                    #   폭 10m 깊이 97m 가 나왔다). 넓이만 보면 그것이 이긴다
                    "thin": n > max(1, cols // 2)}
            if n not in by_rows or cand["w"] < by_rows[n]["w"]:
                by_rows[n] = cand
        opts.append(list(by_rows.values()))

    def _ok(o: dict) -> bool:
        return not max_row_mm or o["row_w"] <= max_row_mm + 1.0

    chain_x = sum(chain_w) + 2 * WALL_MM * len(chains)

    def _search(pool: list[list[dict]]):
        """깊이 상한 Y 를 훑어 가장 작은 외접 사각형을 찾는다."""
        best = None
        for y in sorted({o["d"] for ops in pool for o in ops}):
            pick = []
            for ops in pool:
                cands = [o for o in ops if o["d"] <= y + 1.0]
                if not cands:
                    break
                pick.append(min(cands, key=lambda o: o["w"]))
            if len(pick) != len(pool):
                continue
            bw = sum(o["w"] for o in pick) + chain_x
            bd = max(o["d"] for o in pick)
            fits = (site_w is None or site_d is None
                    or (bw <= site_w + 1.0 and bd <= site_d + 1.0))
            key = (not fits, bw * bd)
            if best is None or key < best[0]:
                best = (key, fits, pick)
        return best

    # **보행거리(줄 상한)가 모양보다 세다.** 상한을 지키는 살진 답이 없으면
    #   홀쭉한 답이라도 쓴다. 그것도 없으면(방 하나가 상한보다 넓다) 전부를
    #   후보로 둔다 - 그때는 아래에서 상한을 넘었다고 적는다.
    #   대지를 받았으면 **드는 것이 먼저**다. 살진 답이 대지를 넘으면
    #   홀쭉한 답까지 내려가 본다
    fat = [[o for o in ops if _ok(o) and not o["thin"]] for ops in opts]
    thin = [[o for o in ops if _ok(o)] for ops in opts]
    chosen = None
    for pool in (fat, thin, opts):
        if not all(pool):
            continue
        got = _search(pool)
        if got is None:
            continue
        if chosen is None:
            chosen = got
        if got[1]:                      # 대지에 들었다(대지가 없으면 늘 참)
            chosen = got
            break
    if chosen is not None:
        for p, o in zip(plans, chosen[2], strict=True):
            _apply(p, o["limit"])

    for p in plans:
        lim = p["limit"]
        over = [i + 1 for i, ch in enumerate(p["chunks"])
                if sum(p["col_w"][c] for c in ch)
                + WALL_MM * max(0, len(ch) - 1) > lim + 1.0]
        if over and lim:
            # 칸 하나가 상한보다 넓으면 접어도 안 들어간다. **숨기지 않는다**
            warnings.append(
                f"{p['grade']} 구역 {len(over)}줄이 줄 상한 {lim:,.0f}mm 를 "
                "넘는다. 방 하나가 상한보다 넓다 - 접어서 풀 수 없다")

    # **아래쪽 줄에서 가장 높은 방** 위에 복도가 놓인다. 전 구역에서 가장 큰 값을 쓴다
    cor_y0 = max([p["h_lo"] for p in plans], default=0.0) + WALL_MM

    # ── 2차: 그린다
    #
    #   **뱀 모양을 버렸다.** 전에는 줄을 접을 때마다 방향을 뒤집어서
    #   홀수 줄은 왼쪽 고정, 짝수 줄은 오른쪽 고정이 됐다. 줄 길이가 다르니
    #   좌변이 최대 22,645mm 들쭉날쭉했고 그것이 **오른쪽 아래로 흘러내리는
    #   계단**의 정체였다. 게다가 접기가 짝수 번이면 방향이 -1 로 끝나서
    #   **다음 구역이 왼쪽으로 깔렸다**(지엘라파에서 D 구역 x0 이 CNC 보다
    #   26m 왼쪽이었다. `test_csp.py` 의 `xs == sorted(xs)` 가 깨지는 조건).
    #   이제 모든 줄의 좌변을 구역 좌변에 맞추고 방향은 늘 +1 이다.
    for zi, plan in enumerate(plans):
        g = plan["grade"]
        grp, by_slot, dims = plan["grp"], plan["by_slot"], plan["dims"]
        mets = plan["mets"]
        col_w, solver_used = plan["col_w"], plan["solver"]
        chunks = plan["chunks"]
        zone_x0 = x_cursor
        cor_nos: list[str] = []

        row_w = [sum(col_w[c] for c in ch) + WALL_MM * max(0, len(ch) - 1)
                 for ch in chunks]
        row_span = max(row_w, default=0.0)
        # 줄이 여럿이면 **양 끝에 세로 복도**가 선다(사다리꼴 동선).
        #   한쪽에만 세웠더니 계단 자리가 없어졌다 - `egress.py` 는 복도의
        #   좌·우 끝에만 계단을 놓는데, 줄 좌변을 다 맞추고 나니 그 끝이
        #   전 줄에서 같은 x 가 돼 **계단 하나로 합쳐졌다.** 그러면 아래 줄에서
        #   계단까지 줄 수만큼 돌아가야 해서 기준을 넘는 방이 20개에서 40개로
        #   늘었다. 배치를 고쳤는데 다른 축이 나빠진 것이다 - 지표 하나만 보면 못 본다.
        #   세로 복도는 구역 깊이 전체를 지나므로, 그 끝에 놓인 계단은 **모든 줄에서
        #   한 걸음**이다.
        spine = CORRIDOR_W_MM if len(chunks) > 1 else 0.0

        for ci, chunk in enumerate(chunks):
            cor_y = cor_y0 - ci * plan["pitch"]   # **구역 안에서 피치가 하나다**
            wid = [col_w[c] for c in chunk]
            row_x0 = zone_x0 + spine             # 모든 줄의 좌변을 맞춘다

            for k, c in enumerate(chunk):
                x = row_x0 + sum(wid[:k]) + WALL_MM * k
                for side in (0, 1):
                    i = by_slot.get(c * 2 + side)
                    if i is None:
                        continue
                    w, h, a_m2, src, basis = dims[i]
                    y = (cor_y + CORRIDOR_W_MM + WALL_MM) if side \
                        else (cor_y - WALL_MM - h)
                    seq += 1
                    sh = RoomShape(room_no=f"{seq:03d}", name=grp[i].name,
                                   grade=g, polygon=_box(x, y, w, h))
                    sh.area_source = src                  # type: ignore[attr-defined]
                    sh.area_basis = basis                 # type: ignore[attr-defined]
                    sh.area_m2_est = round(a_m2, 1)       # type: ignore[attr-defined]
                    sh.section = grp[i].section or ""     # type: ignore[attr-defined]
                    sh.kind = "room"                      # type: ignore[attr-defined]
                    # 천장고는 **질의서가 준 것이 먼저**고, 없으면 발주처 자료가
                    #   준 잰 값을 쓴다. 둘 다 없으면 None 이다 - 등급으로
                    #   배정할 수 없다(장비 높이가 정한다)
                    ch_m = grp[i].attrs.get("ceiling_height_m")
                    ch_src = "질의서" if ch_m is not None else ""
                    got = getattr(mets[i], "ceiling_h_m", None)
                    if ch_m is None and got:
                        ch_m = float(got)
                        ch_src = f"실측 - {getattr(mets[i], 'source', '')}"
                    sh.ceiling_h_m = ch_m                 # type: ignore[attr-defined]
                    sh.ceiling_source = ch_src            # type: ignore[attr-defined]
                    out.append(sh)

            # 이 줄의 복도. **줄 길이 그대로 둔다.**
            #   한때 전 줄을 구역 폭까지 늘였다. 세로 복도가 오른쪽에만 있어
            #   짧은 줄이 거기 못 닿으면 끊기기 때문이었다. 그런데 그러면 전 줄의
            #   오른쪽 끝이 같은 x 가 돼 **계단 자리가 하나로 합쳐진다.**
            #   세로 복도를 양 끝에 세우고 나서는 왼쪽 것 하나로 이미 이어지므로
            #   늘일 이유가 없다. 짧은 줄의 빈 오른쪽 끝이 곧 계단 자리다
            seq += 1
            nm = f"{g} 복도" if len(chunks) == 1 else f"{g} 복도{ci + 1}"
            length = row_w[ci] if len(chunks) > 1 else row_span
            cor = RoomShape(room_no=f"{seq:03d}", name=nm, grade=g,
                            polygon=_box(row_x0, cor_y, length,
                                         CORRIDOR_W_MM))
            cor.area_source = "복도폭 2,400(1116 주기 `주통로 2,400`)"  # type: ignore[attr-defined]
            cor.area_basis = "규정"                        # type: ignore[attr-defined]
            cor.area_m2_est = round(length * CORRIDOR_W_MM / 1e6, 1)   # type: ignore[attr-defined]
            cor.section = "복도"                           # type: ignore[attr-defined]
            cor.kind = "corridor"                          # type: ignore[attr-defined]
            out.append(cor)
            cor_nos.append(cor.room_no)

        # 줄이 여럿이면 **양 끝을 세로 복도로 잇는다.**
        #   전에는 줄마다 세로 복도를 냈고 뱀 모양이라 좌우로 튀었다.
        #   줄이 몇 개든 x 를 2.4m 씩만 먹고, 그 끝이 계단 자리가 된다
        zone_w_drawn = row_span + spine
        if len(chunks) > 1:
            top = cor_y0 + CORRIDOR_W_MM
            bot = cor_y0 - (len(chunks) - 1) * plan["pitch"]
            # 오른쪽 세로 복도는 **닿는 줄까지만** 내린다.
            #   줄 길이가 제각각인데 끝까지 내렸더니 아래 줄 옆이 통째로 비어
            #   40m 짜리 복도가 허공에 떠 있었다(렌더로 봤다. 시험은 못 잡는다).
            #   왼쪽 것은 전 줄이 닿으니 끝까지 내린다.
            last = max((i for i, w in enumerate(row_w)
                        if w >= row_span - 1.0), default=0)
            sides = [("좌", zone_x0, bot)]
            if last > 0:
                sides.append(("우", zone_x0 + spine + row_span,
                              cor_y0 - last * plan["pitch"]))
                zone_w_drawn += spine
            for side, lx, by in sides:
                seq += 1
                turn = RoomShape(
                    room_no=f"{seq:03d}", name=f"{g} 연결복도({side})", grade=g,
                    polygon=_box(lx, by, CORRIDOR_W_MM, top - by))
                turn.area_source = ("줄이 바뀌는 곳을 잇는 세로 복도. "
                                    "**접지 않으면 복도가 일자로 길어져 "
                                    "보행거리 기준을 못 맞춘다.** 양 끝에 두는 것은 "
                                    "계단이 붙을 자리를 남기기 위해서다 - "
                                    "한쪽만 두면 아래 줄에서 계단까지 "
                                    "줄 수만큼 돌아간다")  # type: ignore[attr-defined]
                turn.area_basis = "규정"                    # type: ignore[attr-defined]
                turn.area_m2_est = round(
                    CORRIDOR_W_MM * (top - by) / 1e6, 1)    # type: ignore[attr-defined]
                turn.section = "복도"                       # type: ignore[attr-defined]
                turn.kind = "corridor"                      # type: ignore[attr-defined]
                out.append(turn)
                cor_nos.append(turn.room_no)

        zone_info.append({"grade": g, "rooms": len(grp),
                          "x0": zone_x0, "width": zone_w_drawn,
                          "unfolded_w": plan["zone_w"],
                          "row_limit": plan["limit"],
                          "rows": len(chunks),
                          "corridor": cor_nos[0] if cor_nos else "",
                          "solver": solver_used})
        x_cursor = zone_x0 + zone_w_drawn + WALL_MM

        # 다음 구역과의 사이. **복도와 복도를 사슬로 잇는다.**
        #   다음 구역에 갱의실이 있으면 그것이 사슬이 된다(탈의 -> 갱의 -> 전실).
        #   없으면 그냥 전실 하나를 넣는다.
        #
        # **질의서에서 온 갱의실과 우리가 만든 전실을 구분한다.**
        #   둘 다 경계 사슬이지만, 갱의실은 진짜 방이라 동선의 출발·도착이
        #   될 수 있다. 하나로 뭉쳐 놨더니 동선 생성기가 갱의실을 못 찾아
        #   인동선이 통째로 사라졌고, '갱의 우회 없음'이라는 거짓 통과가 났다.
        #   **순서가 중요하다.** 전실을 갱의실 뒤에 놨더니 등급이
        #   `복도(NC) -> 탈의실(CNC) -> 전실(NC) -> 복도(CNC)` 로
        #   올라갔다 내려갔다 다시 올라갔다. 더러운 쪽에서 들어가 갱의하고
        #   깨끗한 쪽으로 나오는 것이 동선이니 **전실이 먼저**다.
        if zi + 1 < len(plans):
            nxt = plans[zi + 1]["grade"]
            links = chains[zi]

            # **사람과 물건은 따로 들어간다.** 경계를 두 갈래로 낸다.
            #   한 갈래만 냈더니 동선도에서 원자재와 제품이 **갱의실을 지나갔다.**
            #   실제 시설은 인원 에어락과 자재 에어락(패스박스)이 따로 있다.
            #   동선도를 그려 봐야 보이는 결함이었다 - 규칙은 울지 않았다.
            #
            # **깊이를 복도 반쪽(1,200)에 못 박지 않는다.** 그렇게 했더니
            #   면적 26㎡ 로 계산한 갱의실이 `6,033 x 1,200 = 7.2㎡` 로 그려지고
            #   그 7.2 가 `area_m2_est` 에 실려 나갔다. **3.6배 줄어든 채로다.**
            #   이제 폭은 에어락 폭으로 묶고 깊이를 면적에서 낸다 -
            #   사슬이 x 를 덜 먹고(41,873 -> 아래 `boundary_w`) 면적도 정직해진다.
            lane_h = CORRIDOR_W_MM / 2.0
            person_y = cor_y0 + lane_h         # 위 갈래: 사람
            mat_y = cor_y0                     # 아래 갈래: 물건

            x_person = x_cursor
            for nm, gr, wid, dep, src, knd, ch in links:
                seq += 1
                al = RoomShape(
                    room_no=f"{seq:03d}", name=nm, grade=gr,
                    polygon=_box(x_person, person_y, wid, max(dep, lane_h)))
                al.area_source = src                         # type: ignore[attr-defined]
                al.area_basis = "실측" if "실측" in src else "추정"  # type: ignore[attr-defined]
                al.area_m2_est = round(                       # type: ignore[attr-defined]
                    wid * max(dep, lane_h) / 1e6, 1)
                al.section = "에어락"                         # type: ignore[attr-defined]
                al.kind = knd                                 # type: ignore[attr-defined]
                al.lane = "person"                            # type: ignore[attr-defined]
                al.ceiling_h_m = ch                           # type: ignore[attr-defined]
                out.append(al)
                x_person += wid + WALL_MM

            boundary_w = x_person - WALL_MM - x_cursor
            seq += 1
            mat = RoomShape(
                room_no=f"{seq:03d}", name=f"{g}-{nxt} 자재전실", grade=g,
                polygon=_box(x_cursor, mat_y, boundary_w, lane_h))
            mat.area_source = ("자재 에어락. 인원 에어락과 **따로 낸다** - "
                               "물건이 갱의실을 지나면 안 된다")  # type: ignore[attr-defined]
            mat.area_basis = "규정"                           # type: ignore[attr-defined]
            mat.area_m2_est = round(boundary_w * lane_h / 1e6, 1)  # type: ignore[attr-defined]
            mat.section = "에어락"                            # type: ignore[attr-defined]
            mat.kind = "airlock"                              # type: ignore[attr-defined]
            mat.lane = "material"                             # type: ignore[attr-defined]
            out.append(mat)
            x_cursor = x_person

    # **가장 나쁜 것을 보고한다.** 한 구역이라도 물러났으면 그 배치는 최적이 아니다.
    #   좋은 쪽을 보고하면 "cp-sat 으로 풀었다"고 읽히고, 그건 사실이 아니다.
    solvers.discard("")                      # 풀 것이 없던 구역은 세지 않는다
    solver = ("fallback" if "fallback" in solvers
              else "cp-sat(시간초과)" if "cp-sat(시간초과)" in solvers
              else "cp-sat" if solvers else "")
    if solver == "fallback":
        n_fb = sum(1 for z in zone_info if z["solver"] == "fallback")
        warnings.append(f"등급 구역 {n_fb}개를 OR-Tools 로 못 풀어 "
                        "**공정 순서 정렬로 물러났다.** 배치가 최적이 아니다")
    # ── **입력과 출력을 센다.** 이게 없어서 방 8개가 조용히 사라졌다 ─────
    #
    #   지엘라파 질의서(등급 있는 방 58개)로 돌렸더니 **50개만 배치됐다.**
    #   CNC 탈의실 5, 갱의실 2, 물류전실 1 이 어디에도 안 놓였다.
    #
    #   원인: 갱의류를 `grp` 에서 빼 놓고 다시 놓는 쪽이 `zones[1..n-1]` 만 돈다.
    #   **`zones[0]` 의 갱의류는 아무 데도 안 간다.** 지엘라파는 `zones[0]=CNC` 라
    #   탈의실이 통째로 증발했다.
    #
    #   예외도 안 나고 0건도 아니었다. 요약은 "그린 방 64개"라고 적었다 -
    #   계단 도형이 섞여 수가 오히려 늘어 보였다. **누락이 완전히 가려졌다.**
    #
    #   저장소 시험이 이 경로를 한 번도 안 밟는다(시험 질의서는 전부
    #   `zones[0]` 에 갱의류가 없다). 그러니 **수를 세는 것 말고는 잡을 방법이 없다.**
    #   원인을 고치는 것과 별개로 이 검사는 남긴다 - 다음에 또 다른 경로로 샌다.
    #   **이름으로 센다.** 입력은 `SpecRoom`(방번호가 없다), 출력은 `RoomShape`
    #   (우리가 붙인 방번호). 둘을 잇는 것은 이름뿐이다.
    #   같은 이름이 여러 번 나오는 질의서가 있으므로 **개수까지 센다** -
    #   집합으로만 보면 `탈의실(여)` 둘 중 하나가 빠져도 안 잡힌다
    import collections as _c
    want = _c.Counter(r.name for r in todo)
    got = _c.Counter(getattr(r, "name", None) for r in out)
    lost = [(n, want[n] - got.get(n, 0)) for n in want if want[n] > got.get(n, 0)]
    if lost:
        names = ", ".join(f"{n}x{k}" if k > 1 else n for n, k in lost[:8])
        n_lost = sum(k for _n, k in lost)
        warnings.append(
            f"**배치에서 빠진 방 {n_lost}개**: {names}"
            + (" 외" if len(lost) > 8 else "")
            + f" (넣은 방 {len(todo)} -> 놓인 방 {sum(got.values())}). "
              "**도면에 없는 방이다.** 숨기지 말고 발주처에 알려야 한다")

    # ── 잰 값을 몇 방에 붙였나. **붙은 수와 못 붙인 이유를 같이 적는다** ──────
    if metrics is not None:
        for w in getattr(metrics, "warnings", []) or []:
            warnings.append(f"발주처 자료: {w}")
        # **거꾸로 겹치는 것도 있다.** 자료에는 `세척실` 이 하나인데 질의서에는
        #   셋이다. 그러면 한 방의 값이 세 방에 그대로 복사된다 - 자료 쪽 중복만
        #   막고 여기를 안 보면 반쪽이다
        dup = sorted({r.name for r in todo
                      if _metric_of(metrics, r) is not None
                      and sum(1 for q in todo if q.name == r.name) > 1})
        if dup:
            warnings.append(
                f"**질의서에 같은 이름이 여러 번 나오는 방 {len(dup)}개에 "
                f"자료의 한 값을 그대로 복사했다**({', '.join(dup[:6])}). "
                "자료에는 그 이름이 한 번뿐이라 어느 방 값인지 모른다 - "
                "질의서 쪽 방을 구별해 부르거나 발주처에 물어야 한다")
        warnings.append(
            f"발주처 자료의 **잰 면적을 방 {n_metric}개**에 붙였다"
            f"(못 붙인 방 {len(metric_miss)}개). "
            + ("못 붙인 이유: " + "; ".join(metric_miss[:5])
               + (" 외" if len(metric_miss) > 5 else "") + ". "
               if metric_miss else "")
            + "**붙은 방은 `area_basis='실측'`, 나머지는 `'추정'` 이다** - "
              "`area_source` 에 출처 시설이 그대로 적혀 있다")

    # ── 평면이 얼마나 큰가. **전에는 아무도 안 알렸다** ─────────────────────
    #
    #   채움률 32.9% 짜리 평면이 조용히 나갔다. 실제 공장은 그렇게 안 짓는다.
    #   대지를 받았으면 그 안에 드는지도 여기서 본다. **억지로 우겨 넣지 않는다** -
    #   방을 겹치게 만드느니 넘친다고 적고 그대로 내보낸다
    if out:
        bx0 = min(p[0] for r in out for p in r.polygon)
        bx1 = max(p[0] for r in out for p in r.polygon)
        by0 = min(p[1] for r in out for p in r.polygon)
        by1 = max(p[1] for r in out for p in r.polygon)
        bw, bd = bx1 - bx0, by1 - by0
        a_sum = sum(
            (max(p[0] for p in r.polygon) - min(p[0] for p in r.polygon))
            * (max(p[1] for p in r.polygon) - min(p[1] for p in r.polygon))
            for r in out) / 1e6
        fill = a_sum / (bw * bd / 1e6) * 100.0 if bw and bd else 0.0
        size = (f"평면 {bw / 1000:,.0f}m x {bd / 1000:,.0f}m, "
                f"방 면적합 {a_sum:,.0f}㎡, 채움률 {fill:.0f}%")
        if site_w is not None and site_d is not None:
            if bw > site_w + 1.0 or bd > site_d + 1.0:
                warnings.append(
                    f"**받은 대지 {site_w / 1000:,.0f}m x {site_d / 1000:,.0f}m "
                    f"를 넘었다** - {size}. 방을 겹치게 우겨 넣지 않고 그대로 "
                    "내보냈다. 방 수를 줄이거나 대지를 다시 받아야 한다")
            else:
                warnings.append(
                    f"대지 {site_w / 1000:,.0f}m x {site_d / 1000:,.0f}m 안에 "
                    f"들어갔다 - {size}")
        else:
            warnings.append(
                f"**대지를 못 받아 우리가 줄 상한 {max_row_mm:,.0f}mm 로 "
                f"접었다** - {size}. 이 크기는 우리가 정한 것이다. "
                "발주처가 대지를 주면 `place(site=(폭_mm, 깊이_mm))` 로 다시 돌려야 한다")

    return PlaceResult(rooms=out, solver=solver, warnings=warnings,
                       zones=zone_info,
                       missing=[n for n, k in lost for _ in range(k)])
