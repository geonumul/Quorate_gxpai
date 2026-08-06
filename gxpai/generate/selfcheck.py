"""생성한 배치를 **우리 규칙으로 스스로 검사한다.** 신규 (2026-07-30).

## 왜 이것이 필요한가

Stage 3(생성)의 차별점은 "그려 준다"가 아니라 **"규칙을 지키는 것을 그려 준다"** 다.
그리고 그 판정에 **검사 엔진과 같은 함수**를 써야 한다. 검사기와 생성기가 서로 다른
기준을 쓰면, 우리가 만든 도면을 우리 검사기가 위반이라고 하는 일이 생긴다.

그래서 `compliance/checks/*.evaluate()` 를 그대로 호출한다.
`_model.py` 가 처음부터 그렇게 설계돼 있다 - "Stage 3 생성에서 '만든 배치가 규칙을
지키는지' 자기검증에 같은 함수를 재사용".

## 인접을 폴리곤에서 만든다

검사 엔진은 `AdjPair(a, b, via_door)` 를 받는다. 생성 단계에는 DB 도 문도 없다.
그래서 **폴리곤 변이 맞닿는지**로 인접을 만든다.

    두 방의 변이 **평행하고, 겹치는 길이가 임계 이상**이면 인접이다.

`via_door` 는 **모른다**. 생성 단계에서 문을 아직 안 놓았으면 `None` 이다.
`ADJ-002`(갱의실 우회)는 `via_door=True` 인 쌍만 보므로 문을 놓기 전에는
**판정하지 않는다.** 그것이 맞다 - 문이 없으면 지나갈 수 없다.

## 무엇을 하지 않나

- **규칙을 새로 만들지 않는다.** 검사 엔진의 `evaluate()` 를 부른다.
- 규칙을 골라 끼우지 않는다. 호출자가 `rules` 로 준다(규칙 YAML 과 같은 설정).
- 위반이 있어도 **고치지 않는다.** 고치는 것은 `loop.py`(생성-검증-재시도) 몫이다.
  여기는 "무엇이 어긋났나"만 답한다.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from ..compliance.checks._model import AdjPair, RoomView
from .dxf_writer import RoomShape, _centroid

# 변이 맞닿았다고 볼 최소 겹침(mm). 문 하나 폭(900)보다 작게 잡아 벽 일부만
#   맞닿은 경우도 인접으로 본다. 실제 도면의 방들이 그렇게 생겼다.
MIN_OVERLAP_MM = 300.0
# 두 변이 같은 직선 위에 있다고 볼 허용 오차(mm). 도면 좌표 오차를 흡수한다.
COLINEAR_TOL_MM = 60.0


@dataclass(frozen=True)
class SelfCheckResult:
    rooms: int
    pairs: int
    violations: list[dict]
    # **판정 못 한 것은 위반도 통과도 아니다.** 셋째 칸이 필요하다.
    #   지금까지 규칙이 재료가 없어 `[]` 를 내면 산출물에서 통과와 구별되지 않았다.
    #   등급표가 없다, 층을 모른다, 면적을 모른다 - 전부 '통과'로 보였다
    blocked: list[dict] = field(default_factory=list)
    # **규칙마다 몇 건을 봤나.** `{rule_id: 적용 대상 수}`. 값이 `None` 이면 모른다.
    #
    #   실제 발주처 질의서로 돌렸을 때 위반 0건이 나왔는데, 뜯어 보니
    #   켠 규칙 4개 중 둘은 **볼 것이 아예 없었다.**
    #     ADJ-007  이 배치에 NC 방이 0개다. 검사 대상이 없다
    #     ADJ-001  등급이 D(rank2)와 CNC(rank1) 둘뿐이라 점프가 최대 1 이다.
    #              `max_jump=1` 이니 **구조적으로 위반이 나올 수 없다**
    #
    #   그런데 산출물은 "판정한 규칙 전부 통과" 라고 적었다.
    #   **0건은 "규칙 4개를 통과했다"가 아니라 "규칙 1개가 봤다"에 가까웠다.**
    #   [[silent-failure-patterns]] - 0건이 곧 안전이 아니다
    scope: dict[str, int | None] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        """**위반이 없다**는 뜻이지 다 확인했다는 뜻이 아니다. `complete` 를 같이 봐라."""
        return not self.violations

    @property
    def complete(self) -> bool:
        """판정을 다 했나. 못 한 것이 하나라도 있으면 `False`."""
        return not self.blocked

    def verdict(self) -> str:
        """사람이 읽을 한 줄. **통과를 통과라고만 말하지 않는다.**"""
        if self.violations and self.blocked:
            return (f"위반 {len(self.violations)}건, "
                    f"**판정 못 한 것 {len(self.blocked)}건**")
        if self.violations:
            return f"위반 {len(self.violations)}건. 나머지는 판정했다"
        if self.blocked:
            return (f"위반은 없는데 **{len(self.blocked)}건을 판정 못 했다.** "
                    "재료가 없어 못 본 것이지 통과가 아니다")
        # **볼 것이 없었던 규칙을 통과라고 말하지 않는다**
        b = self.blind()
        if b:
            n = sum(1 for v in self.scope.values() if v)
            return (f"위반 0건. 다만 **{', '.join(b)} 은 볼 것이 없었다** "
                    f"(적용 대상 0건). 실제로 판정한 규칙은 {n}개다")
        return "판정한 규칙 전부 통과"

    def blind(self) -> list[str]:
        """**켰는데 볼 것이 없었던 규칙.** 이걸 통과로 읽으면 안 된다."""
        return sorted(r for r, n in self.scope.items() if n == 0)

    def by_severity(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for v in self.violations:
            k = v.get("severity", "?")
            out[k] = out.get(k, 0) + 1
        return out


def _scope_of(rule_id: str, pairs, views, cfg: dict) -> int | None:
    """이 규칙이 **볼 것이 몇 건이었나**. 모르면 `None`.

    **모르는 규칙에 0 을 넣으면 안 된다.** 0 은 "볼 것이 없었다" 는 뜻이고,
    그건 "이 규칙은 아무것도 증명하지 않았다" 는 강한 말이다.
    셈하는 법을 모르면 `None`(모른다) 이다.

    지금은 우리가 실제로 켜는 규칙만 센다. 규칙이 늘면 여기도 같이 는다.
    """
    by_no = {v.room_no: v for v in views if v.room_no}
    rank = cfg.get("grade_rank") or {}

    if rule_id == "ADJ-001":
        # 등급이 2단 이상 벌어질 수 있는 쌍. **쓰인 등급의 폭이 좁으면 0 이다**
        mj = int(cfg.get("max_jump", 1))
        n = 0
        for p in pairs:
            a, b = by_no.get(p.a), by_no.get(p.b)
            if not (a and b and a.grade and b.grade):
                continue
            ra, rb = rank.get(a.grade), rank.get(b.grade)
            if ra is None or rb is None:
                continue
            n += 1 if abs(ra - rb) > 0 else 0
        # 쓰인 등급의 폭 자체가 `max_jump` 이하면 **구조적으로 위반이 안 난다**
        used = [rank[v.grade] for v in views if v.grade and v.grade in rank]
        if used and (max(used) - min(used)) <= mj:
            return 0
        return n

    if rule_id == "ADJ-007":
        # 청정구역과 바깥(NC 등)이 맞닿는 쌍. **NC 방이 없으면 0 이다**
        out = {g.upper() for g in (cfg.get("outside_grades") or ())}
        cln = {g.upper() for g in (cfg.get("clean_grades") or ())}
        if not out or not cln:
            return None
        n = 0
        for p in pairs:
            a, b = by_no.get(p.a), by_no.get(p.b)
            if not (a and b and a.grade and b.grade):
                continue
            ga, gb = a.grade.upper(), b.grade.upper()
            if (ga in cln and gb in out) or (gb in cln and ga in out):
                n += 1
        return n

    if rule_id == "ADJ-002":
        # 문으로 이어진 쌍만 본다
        return sum(1 for p in pairs if getattr(p, "via_door", None) is True)

    if rule_id == "PRES-002":
        # 양쪽 압력이 다 있는 쌍
        return sum(1 for p in pairs
                   if (by_no.get(p.a) and by_no.get(p.b)
                       and by_no[p.a].pressure_pa is not None
                       and by_no[p.b].pressure_pa is not None))

    return None                      # **모른다.** 0 을 넣지 않는다


def _edges(poly: list[tuple[float, float]]):
    n = len(poly)
    for i in range(n):
        yield poly[i], poly[(i + 1) % n]


def _seg_overlap(a0, a1, b0, b1) -> float:
    """같은 직선 위의 두 선분이 겹치는 길이. 안 겹치면 0.

    **수직·수평이 아닌 변도 다룬다.** 도면에 사선 벽이 있다(가나 프로젝트).
    그래서 축 정렬을 가정하지 않고 투영으로 잰다.
    """
    ax, ay = a1[0] - a0[0], a1[1] - a0[1]
    la = (ax * ax + ay * ay) ** 0.5
    if la < 1e-6:
        return 0.0
    ux, uy = ax / la, ay / la
    # b 가 a 의 직선 위에 있나 (양 끝의 수직거리)
    for p in (b0, b1):
        d = abs((p[0] - a0[0]) * (-uy) + (p[1] - a0[1]) * ux)
        if d > COLINEAR_TOL_MM:
            return 0.0
    # a 방향으로 투영해 구간 겹침을 잰다
    t0 = 0.0
    t1 = la
    s0 = (b0[0] - a0[0]) * ux + (b0[1] - a0[1]) * uy
    s1 = (b1[0] - a0[0]) * ux + (b1[1] - a0[1]) * uy
    lo, hi = min(s0, s1), max(s0, s1)
    return max(0.0, min(t1, hi) - max(t0, lo))


def adjacency_from_polygons(rooms: list[RoomShape],
                            min_overlap_mm: float = MIN_OVERLAP_MM
                            ) -> list[AdjPair]:
    """폴리곤 변이 맞닿는 방 쌍. `via_door` 는 **None**(문을 아직 모른다)."""
    out: list[AdjPair] = []
    for i in range(len(rooms)):
        for j in range(i + 1, len(rooms)):
            ra, rb = rooms[i], rooms[j]
            if len(ra.polygon) < 3 or len(rb.polygon) < 3:
                continue
            best = 0.0
            for a0, a1 in _edges(ra.polygon):
                for b0, b1 in _edges(rb.polygon):
                    best = max(best, _seg_overlap(a0, a1, b0, b1))
                    if best >= min_overlap_mm:
                        break
                if best >= min_overlap_mm:
                    break
            if best >= min_overlap_mm:
                out.append(AdjPair(a=ra.room_no, b=rb.room_no))
    return out


def to_room_views(rooms: list[RoomShape], assigns=None) -> list[RoomView]:
    """`RoomShape` -> 검사 엔진이 받는 `RoomView`.

    면적은 폴리곤에서 낸다(신발끈 공식). 압력·풍량·천장고는 **모른다** -
    생성 단계에서 아직 안 정했으면 None 이다. 그러면 그 규칙들은 판정하지 않는다.

    `assigns`(`assign.assign()` 결과)를 주면 배정한 차압을 실어 보낸다.
    **그때 `regime_source='generated'` 로 적는다** - 도면에서 읽은 값이 아니다.
    풍량은 **일부러 싣지 않는다.** 우리가 등급에서 배정한 환기횟수를 다시
    풍량으로 바꿔 넣으면 HVAC-001 은 우리가 넣은 수를 우리가 확인하는 꼴이 된다.
    그런 통과는 아무것도 증명하지 않는다.
    """
    amap = {a.room_no: a for a in (assigns or [])}
    out = []
    for r in rooms:
        area = None
        if len(r.polygon) >= 3:
            s = 0.0
            n = len(r.polygon)
            for i in range(n):
                x0, y0 = r.polygon[i]
                x1, y1 = r.polygon[(i + 1) % n]
                s += x0 * y1 - x1 * y0
            area = abs(s) / 2.0 / 1_000_000.0      # mm² -> m²
        cx, cy = r.label_xy or _centroid(r.polygon)
        a = amap.get(r.room_no)
        pa = getattr(a, "pressure_pa", None) if a else None
        out.append(RoomView(room_no=r.room_no, name=r.name, grade=r.grade,
                            plan_x=cx, plan_y=cy, pressure_pa=pa,
                            regime_source="generated" if pa is not None else None,
                            area_m2=area, grade_source="generated"))
    return out


def run(rooms: list[RoomShape],
        rules: list[tuple[str, Callable[[list[AdjPair], list[RoomView], dict],
                                        list[dict]]]],
        cfg_by_rule: dict[str, dict] | None = None,
        assigns=None, pairs: list[AdjPair] | None = None) -> SelfCheckResult:
    """규칙들을 생성 배치에 돌린다.

    `rules` 는 `(규칙id, evaluate 호출자)` 목록이다. 규칙을 여기서 고르지 않는다 -
    호출자가 준다. 규칙마다 인자 모양이 달라(rels 를 받는 것도 있다) 람다로 감싼다.

    위반의 `rule_id` 를 채워 돌려준다. 어느 규칙이 걸렸는지 모르면 고칠 수 없다.

    `pairs` 를 주면 그것을 쓴다. **문을 놓았으면 `via_door` 가 채워진 쌍**을
    줘야 한다 - 안 주면 여기서 폴리곤으로만 만들어 `via_door` 가 전부 None 이 되고,
    문을 보는 규칙(ADJ-002, FD-001)이 판정을 포기한다.
    """
    cfgs = cfg_by_rule or {}
    views = to_room_views(rooms, assigns)
    if pairs is None:
        pairs = adjacency_from_polygons(rooms)
    found: list[dict] = []
    blocked: list[dict] = []
    scope: dict[str, int | None] = {}
    for rid, fn in rules:
        # **몇 건을 봤나를 따로 센다.** 규칙 함수는 위반만 돌려주므로
        #   "볼 것이 없어서 0건" 과 "봤는데 다 통과" 를 구별할 수 없다
        scope[rid] = _scope_of(rid, pairs, views, cfgs.get(rid, {}))
        try:
            got = fn(pairs, views, cfgs.get(rid, {})) or []
        except Exception as e:      # noqa: BLE001
            # **규칙이 터진 것을 위반 0건으로 삼키지 않는다.** 그러면 조용히 통과한다.
            found.append({"rule_id": rid, "severity": "error",
                          "rooms": [],
                          "message": f"규칙 실행 중 오류: {type(e).__name__}: {e}",
                          "evidence": {"판단": "우리 버그다. 생성 결과가 아니라 "
                                             "규칙을 고쳐야 한다"}})
            continue
        for v in got:
            # **`판정: 못 함` 은 위반이 아니다.** 위반 목록에 섞으면 심각도 집계가
            #   틀리고, 빼 버리면 통과처럼 보인다. 따로 센다
            if v.get("판정") == "못 함" or v.get("severity") == "blocked":
                blocked.append({**v, "rule_id": rid})
            else:
                found.append({**v, "rule_id": rid})
    return SelfCheckResult(rooms=len(views), pairs=len(pairs),
                           violations=found, blocked=blocked, scope=scope)
