"""**기둥.** 그리드 교점에 선다. 신규 (2026-07-31).

## 무엇을 하고 무엇을 안 하나

실시도면 점검표의 `구조 종류·기둥` 은 두 가지다.

    구조 종류   철근콘크리트조 / 일반철골조 / 철골철근콘크리트조
    기둥        어디에 몇 개, 어느 크기

**구조 종류는 발주처가 준다.** 설계개요 시트에 적히는 값이고 구조설계가 정한다.
우리가 고를 수 없다. 안 주면 빈칸으로 둔다.

**기둥 자리는 우리가 안다.** 그리드를 우리가 그리고 있고, 기둥은 그리드
교점에 선다 - 그게 그리드를 긋는 이유다. 1116 이 `X1~X10 / 18000 6000 12000`
처럼 스팬을 적어 놓았고 그 교점마다 기둥이 있다.

## [원칙] 크기를 정하지 않는다

기둥 단면(600x600 인지 800x800 인지)은 **구조계산이 정한다.** 층수·하중·
스팬이 정하는 값이고 우리는 셋 다 모른다. 자리만 잡고 크기는 비운다.

`utility.py` 의 "수량과 세부 위치는 상세설계에서", `observation.py` 의
"CCTV 위치는 기본설계에서" 와 같은 자리다. **도면이 스스로 어디까지인지 말한다.**

## [함정] 방 안에 기둥이 서면 방이 아니다

그리드 교점이 방 한가운데면 그 방은 기둥이 관통한다. 실제 설계에서는
벽을 기둥에 맞추거나 기둥을 피해 방을 잡는다. 우리 배치는 그리드를 나중에
씌우므로 **겹칠 수 있다.**

겹친 것을 조용히 그리면 도면이 거짓말이 된다. **세어서 낸다** -
그 수가 곧 "이 배치가 그리드와 안 맞는다"는 뜻이다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# 기둥 표시 크기(mm). **실제 단면이 아니다** - 자리를 보이려고 그리는 상징이다.
#   실제 크기는 구조계산이 정한다. 이 값을 단면으로 읽으면 안 된다
MARK_MM = 600.0


@dataclass
class Column:
    tag: str                       # X3-Y2
    x: float
    y: float
    inside: str = ""               # 이 기둥이 관통하는 방(있으면 문제다)


@dataclass
class StructureResult:
    columns: list = field(default_factory=list)
    clashes: list = field(default_factory=list)   # 방을 관통하는 기둥
    kind: str = ""                                # 구조 종류. **발주처가 준다**
    notes: list = field(default_factory=list)


# 경계에서 이 안쪽이면 **벽에 붙은 기둥**으로 본다. 관통이 아니다.
#   벽 두께가 50~150mm 이고 기둥은 벽선에 맞춰 세운다 - 그 폭을 넘게 잡았다
ON_EDGE_MM = 300.0


def _on_edge(poly, x: float, y: float, tol: float = ON_EDGE_MM) -> bool:
    """점이 폴리곤 변 위(또는 그 근처)인가.

    **모서리·벽에 선 기둥은 정상이다.** 실제 설계가 벽을 기둥에 맞추므로
    그것을 관통이라 부르면 외곽 교점이 전부 문제로 잡혀 수가 무의미해진다.
    """
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        ln = (dx * dx + dy * dy) ** 0.5
        if ln < 1e-9:
            continue
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (ln * ln)))
        px, py = ax + t * dx, ay + t * dy
        if ((x - px) ** 2 + (y - py) ** 2) ** 0.5 <= tol:
            return True
    return False


def _inside(poly, x: float, y: float) -> bool:
    """점이 폴리곤 **안쪽**인가. 변 위는 안쪽이 아니다.

    광선 교차법은 꼭짓점에서 답이 흔들린다. 그리드 교점은 방 모서리와
    자주 겹치므로(우리가 방을 격자로 놓는다) **변 판정을 먼저** 한다.
    """
    n = len(poly)
    if n < 3:
        return False
    if _on_edge(poly, x, y):
        return False              # 벽에 붙은 기둥. 관통이 아니다
    ok = False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            ok = not ok
        j = i
    return ok


def build(shapes, grid, kind: str = "") -> StructureResult:
    """그리드 교점에 기둥을 세운다. **크기는 안 정한다.**

    `kind` 는 구조 종류. 발주처가 주면 적고, 없으면 빈칸이다 -
    설계개요 판독으로 참고 시설 값을 알지만 **그건 남의 시설 값**이다.
    """
    res = StructureResult(kind=kind)
    if not shapes or grid is None:
        res.notes.append("그리드나 방이 없어 기둥을 세우지 않았다")
        return res
    xs_all = [p[0] for s in shapes for p in s.polygon]
    ys_all = [p[1] for s in shapes for p in s.polygon]
    if not xs_all:
        return res

    x = min(xs_all)
    xs = [x]
    for span in getattr(grid, "x_spans", []) or []:
        x += span
        xs.append(x)
    y = min(ys_all)
    ys = [y]
    for span in getattr(grid, "y_spans", []) or []:
        y += span
        ys.append(y)
    if len(xs) < 2 or len(ys) < 2:
        res.notes.append(
            "**그리드 스팬이 없다.** 축선이 없으면 기둥 자리를 못 정한다 - "
            "발주처가 스팬을 주거나 우리가 대지에서 잡아야 한다")
        return res

    px = getattr(grid, "x_prefix", "X")
    py = getattr(grid, "y_prefix", "Y")
    for i, gx in enumerate(xs):
        for j, gy in enumerate(ys):
            c = Column(tag=f"{px}{i + 1}-{py}{j + 1}", x=gx, y=gy)
            for s in shapes:
                if getattr(s, "kind", "room") == "corridor":
                    continue          # 복도를 지나는 기둥은 흔하다
                if _inside(s.polygon, gx, gy):
                    c.inside = s.name or s.room_no
                    res.clashes.append(
                        {"기둥": c.tag, "방": c.inside,
                         "판단": "기둥이 방을 관통한다. 실제 설계에서는 벽을 "
                               "기둥에 맞추거나 기둥을 피해 방을 잡는다"})
                    break
            res.columns.append(c)

    res.notes = [
        "**기둥 단면 크기를 정하지 않았다.** 층수·하중·스팬이 정하는 값이고 "
        "구조계산이 한다. 도면의 사각형은 자리를 보이는 상징이지 단면이 아니다",
        "기둥은 **그리드 교점**에 세웠다. 1116 `X1~X10 / 18000 6000 12000` 처럼 "
        "스팬이 있으면 그 교점마다 기둥이 선다 - 그게 그리드를 긋는 이유다",
    ]
    if not kind:
        res.notes.append(
            "**구조 종류가 없다.** 철근콘크리트조인지 철골조인지는 발주처가 "
            "준다. 참고 시설 값을 아는 것과 이 시설 값을 아는 것은 다르다")
    if res.clashes:
        res.notes.append(
            f"**기둥이 방을 관통하는 곳 {len(res.clashes)}개.** 우리 배치가 "
            "그리드를 나중에 씌우기 때문이다. 조용히 그리면 도면이 거짓말이 "
            "된다 - 그 수가 곧 '이 배치가 그리드와 안 맞는다'는 뜻이다")
    return res


def draw(msp, res: StructureResult, layer: str = "구조") -> int:
    """기둥을 그린다. **관통하는 것도 그린다** - 숨기면 문제가 안 보인다."""
    n = 0
    h = MARK_MM / 2.0
    for c in res.columns:
        msp.add_lwpolyline(
            [(c.x - h, c.y - h), (c.x + h, c.y - h),
             (c.x + h, c.y + h), (c.x - h, c.y + h)],
            close=True, dxfattribs={"layer": layer})
        n += 1
    return n


def to_table(res: StructureResult) -> dict:
    return {
        "구조 종류": res.kind or None,          # **발주처가 준다**
        "기둥": [{"부호": c.tag, "x": round(c.x, 1), "y": round(c.y, 1),
                "단면": None,                   # **구조계산이 정한다**
                "관통하는 방": c.inside or None} for c in res.columns],
        "방을 관통하는 기둥": res.clashes,
        "읽을 때": res.notes,
    }
