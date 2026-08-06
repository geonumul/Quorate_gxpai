"""**피난 계단과 비상 출구.** 신규 (2026-07-31).

## 왜 이것 없이는 못 넘어가나

    비상탈출동선   `-017/-018` 시트. 계단이 없으면 도착지가 없다
    EGR-001       피난 보행거리. 계단이 없으면 잴 대상이 없어 **늘 0건**

그 0건은 '안전하다'가 아니라 '못 쟀다'였다. 계단을 만들어야 규칙이 일한다.

## 어디에 놓나 - **법이 자리를 정한다**

계단 위치를 우리가 고르지 않는다. **보행거리 기준이 고르게 한다.**
796/921 비상탈출동선 주기가 조문을 직접 인용한다.

    건축법시행령 제34조 1항
      거실의 각 부분에서 계단에 이르는 보행거리 : **30m 이하**
      (내화구조 또는 불연재료 건축물 **50m 이하**)

**우리는 내화구조인지 모른다.** 그래서 **30m(엄한 쪽)** 을 쓴다.
발주처가 내화구조라고 하면 50m 로 완화되고 계단이 줄 수 있다.

## 자리는 복도 줄의 **빈 끝**이다

여기까지 세 번 고쳤다. 고친 과정이 곧 이유다.

1. 처음엔 "기준을 넘는 방이 없어질 때까지 **먼 방 근처**에 계단을 더 놓는" 식.
   그 자리가 **건물 한가운데**라 방과 겹쳤다. 겹친 도면은 도면이 아니다.
   건물 한가운데에 계단을 꽂으려면 코어(계단·EV·PS)를 설계해야 하는데 못 한다.
2. 그래서 **띠의 양 끝 둘로** 줄였다. 그런데 `csp` 가 띠를 접기 시작하자
   그 자리에 **세로 연결복도**가 있어 또 겹쳤다.
3. 지금은 **복도의 y 띠 안, 빈 끝**에 놓는다. 방은 복도 위아래에 있으니
   복도 띠 안에는 방이 없다. 자리마다 실제로 비었는지 확인하고(`_free`) 놓는다.

그리고 **줄마다** 본다. 띠를 접으면 줄이 여럿인데, 아래 줄에서 끝 계단까지
가려면 꺾어 올라갔다 다시 내려와야 한다. 접기만 하고 계단을 양 끝에만 두면
**보행거리가 오히려 나빠진다**(10 -> 12 로 늘어나는 것을 봤다).
줄의 빈 끝에 놓되 **기준을 맞추면 멈춘다** - 필요 없는 계단은 낭비다.

그래도 못 맞추면 **계단을 더 놓아 가리지 않고 못 맞췄다고 적는다.**
그 수가 곧 "이 배치가 아직 길다"는 뜻이다.

## 하한으로 잰다 - 그래서 계단이 부족할 수 있다

`egr_001` 과 같은 방식이다. 우리에게는 보행 경로가 없고 방 중심점뿐이라
**중심점을 이은 거리는 실제 보행거리보다 항상 짧거나 같다.**

    하한으로 30m 를 넘으면   -> 확실히 계단이 더 필요하다
    하한이 30m 안이면       -> **실제로는 넘을 수 있다**

그러니 우리가 놓은 계단 수는 **최소치**다. 실제 설계에서 더 필요할 수 있다.
산출물에 그렇게 적는다.

## 하지 않는 것

- **계단 크기·형식을 정하지 않는다.** 직통계단인지 특별피난계단인지는
  층수와 용도가 정한다. 우리는 층을 하나만 다룬다.
- 방화구획을 만들지 않는다. 그건 면적과 층으로 정해진다.
- 계단을 **청정구역 안에 놓지 않는다.** 피난은 바깥으로 나가는 것이고,
  청정구역을 관통하는 피난로는 오염 통제와 충돌한다.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field

# 보행거리 기준(mm). 건축법시행령 제34조 1항.
#   **내화구조면 50m 다.** 우리는 모르므로 엄한 쪽을 쓴다
TRAVEL_LIMIT_MM = 30_000.0
TRAVEL_LIMIT_FIREPROOF_MM = 50_000.0
# **공장은 더 열린다.** 조문을 직접 읽고 알았다(2026-07-31). 건축법 시행령 제34조 1항 단서.
#
#   "자동화 생산시설에 스프링클러 등 자동식 소화설비를 설치한 공장으로서
#    국토교통부령으로 정하는 공장인 경우에는 그 보행거리가 **75미터**
#    (무인화 공장인 경우에는 **100미터**) 이하가 되도록 설치할 수 있다"
#
# 우리는 30m / 내화 50m 만 알고 있었다. **제약공장이 여기 해당하면 우리 규칙이
# 거짓 위반을 낸다** - 합법인 설계를 위반이라고 말하는 것이 위반을 놓치는 것보다
# 나쁘다(설계자가 우리를 안 믿게 된다).
#
# 다만 **기본값으로 쓰지 않는다.** 세 조건이 다 맞아야 한다.
#   ① 자동화 생산시설  ② 스프링클러 등 자동식 소화설비  ③ 국토교통부령이 정하는 공장
# ③은 건축법 시행규칙을 봐야 하고, ①②는 발주처가 답할 일이다. **프로파일이 켠다.**
TRAVEL_LIMIT_FACTORY_MM = 75_000.0
TRAVEL_LIMIT_UNMANNED_MM = 100_000.0
# 계단 칸 크기(mm). 실제 크기는 층수·폭 계산이 정한다 - **자리만 잡는다**
STAIR_W_MM = 3_000.0
STAIR_D_MM = 6_000.0
# 계단을 몇 개까지. 이보다 많이 필요하면 **배치가 잘못된 것**이다
MAX_STAIRS = 6


@dataclass
class Stair:
    room_no: str
    name: str
    polygon: list[tuple[float, float]]
    serves: list[str] = field(default_factory=list)   # 이 계단으로 나가는 방
    basis: str = ""


@dataclass
class EgressResult:
    stairs: list[Stair] = field(default_factory=list)
    far_rooms: list[dict] = field(default_factory=list)   # 아직 먼 방
    limit_mm: float = TRAVEL_LIMIT_MM
    notes: list[str] = field(default_factory=list)


def _centre(poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def _graph(doors):
    g: dict[str, set[str]] = {}
    for d in doors:
        g.setdefault(d.a, set()).add(d.b)
        g.setdefault(d.b, set()).add(d.a)
    return g


def _dist_to_any(g, pos, starts: set[str], targets: set[str]) -> dict[str, float]:
    """각 방에서 **가장 가까운 목표까지의 하한 거리.**

    문 그래프를 따라 가되 길이는 중심점 사이 직선을 더한다.
    직선은 실제 보행로보다 짧으므로 이 값은 **하한**이다.
    """
    best: dict[str, float] = {t: 0.0 for t in targets if t in pos}
    q = deque(best)
    while q:
        cur = q.popleft()
        for nxt in g.get(cur, ()):
            if nxt not in pos:
                continue
            d = best[cur] + math.dist(pos[cur], pos[nxt])
            if nxt not in best or d < best[nxt] - 1e-6:
                best[nxt] = d
                q.append(nxt)
    return {s: best.get(s, math.inf) for s in starts}


def _habitable(shape) -> bool:
    """건축법상 **거실**인가. 복도·계단·기계실은 거실이 아니다."""
    from ..compliance.checks.egr_001 import NOT_HABITABLE, _has

    if getattr(shape, "kind", "room") != "room":
        return False
    return not _has(shape.name, NOT_HABITABLE)


def _limit(fireproof: bool, factory: str | bool = False) -> float:
    """보행거리 한도. **완화는 켜야 적용된다.**

    `factory` 는 `False` / `True`(자동화 공장 75m) / `"unmanned"`(무인화 100m).
    """
    if factory == "unmanned":
        return TRAVEL_LIMIT_UNMANNED_MM
    if factory:
        return TRAVEL_LIMIT_FACTORY_MM
    return TRAVEL_LIMIT_FIREPROOF_MM if fireproof else TRAVEL_LIMIT_MM


def place_stairs(shapes, doors, *, fireproof: bool = False,
                 factory: str | bool = False,
                 limit_mm: float | None = None) -> EgressResult:
    """보행거리 기준을 만족할 때까지 계단을 놓는다.

    `fireproof=True` 면 50m 로 완화된다. **기본은 모른다고 보고 30m** 다.

    `factory` 는 제34조 1항 단서의 공장 완화(75m, 무인화 100m)다.
    **기본이 아니다** - 자동화 생산시설 + 자동식 소화설비 + 국토교통부령이 정하는
    공장, 셋이 다 맞아야 한다. 프로파일이 켠다.
    """
    lim = limit_mm or _limit(fireproof, factory)
    res = EgressResult(limit_mm=lim)
    if factory and not limit_mm:
        res.notes.append(
            f"**공장 완화를 적용했다({lim / 1000:g}m).** 건축법 시행령 제34조 1항 단서. "
            "자동화 생산시설·자동식 소화설비·국토교통부령이 정하는 공장, "
            "**셋이 다 맞아야 한다** - 발주처 확인 없이 이 값을 쓰면 안 된다")
    if not shapes:
        return res

    pos = {s.room_no: _centre(s.polygon) for s in shapes}
    g = _graph(doors)
    rooms = [s for s in shapes if _habitable(s)]
    if not rooms:
        res.notes.append("거실로 볼 방이 없다. 계단을 놓지 않았다")
        return res

    corridors = [s for s in shapes if getattr(s, "kind", "") == "corridor"]
    if not corridors:
        res.notes.append("복도가 없어 계단을 놓을 자리를 못 정했다")
        return res

    from .csp import RANK

    corridors.sort(key=lambda c: RANK.get(c.grade or "", 0))
    # 자리 후보: 복도마다 왼쪽 끝과 오른쪽 끝. **비었는지 확인하고 놓는다.**
    #   왜 이렇게 됐는지는 모듈 주석에 적어 뒀다(세 번 고쳤다).
    cands: list[tuple[float, object]] = []
    for c in corridors:
        xs = [p[0] for p in c.polygon]
        cands.append((min(xs) - STAIR_W_MM - 50.0, c))
        cands.append((max(xs) + 50.0, c))

    def _free(ax: float, host) -> bool:
        """그 자리에 다른 도형이 없나. **겹친 도면은 도면이 아니다.**"""
        ys = [p[1] for p in host.polygon]
        y0, y1 = min(ys), max(ys)
        for s in shapes:
            sx = [p[0] for p in s.polygon]
            sy = [p[1] for p in s.polygon]
            if (min(max(sx), ax + STAIR_W_MM) - max(min(sx), ax) > 1.0
                    and min(max(sy), y1) - max(min(sy), y0) > 1.0):
                return False
        return True

    stair_nos: set[str] = set()
    placed_x: list[float] = []
    for ax, host in cands:
        if len(res.stairs) >= MAX_STAIRS:
            break
        if not _free(ax, host):
            continue
        if any(abs(ax - u) < STAIR_W_MM for u in placed_x):
            continue
        # 이미 기준을 맞췄으면 더 놓지 않는다. **필요 없는 계단은 낭비다**
        if stair_nos:
            now = _dist_to_any(g, pos, {r.room_no for r in rooms}, stair_nos)
            if not [1 for d in now.values() if d > lim]:
                break
        ys = [p[1] for p in host.polygon]
        y0, y1 = min(ys), max(ys)
        no = f"ST{len(res.stairs) + 1:02d}"
        st = Stair(
            room_no=no, name=f"피난계단{len(res.stairs) + 1}",
            polygon=[(ax, y0), (ax + STAIR_W_MM, y0),
                     (ax + STAIR_W_MM, y1), (ax, y1)],
            basis=("건축법시행령 제34조 1항 - 거실에서 계단까지 보행거리 "
                   f"{lim / 1000:.0f}m 이하. **복도 줄의 빈 끝**에 놓았다 - "
                   "건물 한가운데 계단을 꽂으려면 코어를 설계해야 한다"))
        res.stairs.append(st)
        placed_x.append(ax)
        pos[no] = _centre(st.polygon)
        g.setdefault(no, set()).add(host.room_no)
        g.setdefault(host.room_no, set()).add(no)
        stair_nos.add(no)

    # 마지막으로 아직 먼 방을 남긴다. **숨기지 않는다**
    far = _dist_to_any(g, pos, {r.room_no for r in rooms}, stair_nos)
    name = {s.room_no: s.name for s in shapes}
    for no, d in sorted(far.items(), key=lambda t: -t[1]):
        if d > lim:
            res.far_rooms.append({
                "방번호": no, "이름": name.get(no, no),
                "하한거리(m)": round(d / 1000.0, 1),
                "기준(m)": lim / 1000.0,
                "판단": "**하한으로도 기준을 넘는다.** 확실한 위반이다",
            })
    for st in res.stairs:
        st.serves = [no for no, d in far.items() if d <= lim]

    res.notes = [
        f"보행거리 기준 {lim / 1000:.0f}m "
        + ("(내화구조로 보고 완화)" if lim > TRAVEL_LIMIT_MM
           else "(**내화구조인지 몰라 엄한 쪽을 썼다.** 내화구조면 50m 로 완화된다)"),
        "**중심점을 이은 하한 거리**로 쟀다. 실제 보행거리는 이보다 길다 - "
        "그러니 우리가 놓은 계단 수는 **최소치**이고 실제로는 더 필요할 수 있다",
        "계단 크기·형식(직통·특별피난)은 정하지 않았다. **층수와 용도가 정한다**",
        f"계단 {len(res.stairs)}개를 **복도 줄의 빈 끝**에 놓았다. 건물 한가운데 "
        "계단을 꽂으려면 코어(계단·EV·PS)를 설계해야 하는데 우리는 못 한다",
    ]
    if res.far_rooms:
        res.notes.append(
            f"**{len(res.far_rooms)}개 방이 아직 기준을 넘는다.** 계단을 더 놓아 "
            "가리지 않았다 - 이 수가 곧 '배치가 아직 길다'는 뜻이다. "
            "구역까지 접거나 내화구조로 가면 풀린다")
    return res


def to_shapes(res: EgressResult):
    """계단을 `RoomShape` 로. 평면에 같이 그려야 동선이 이어진다."""
    from .dxf_writer import RoomShape

    out = []
    for st in res.stairs:
        s = RoomShape(room_no=st.room_no, name=st.name, grade=None,
                      polygon=st.polygon)
        s.kind = "stair"                          # type: ignore[attr-defined]
        s.section = "피난"                         # type: ignore[attr-defined]
        s.area_source = st.basis                  # type: ignore[attr-defined]
        xs = [q[0] for q in st.polygon]
        ys = [q[1] for q in st.polygon]
        s.area_m2_est = round(                          # type: ignore[attr-defined]
            (max(xs) - min(xs)) * (max(ys) - min(ys)) / 1e6, 1)
        out.append(s)
    return out
