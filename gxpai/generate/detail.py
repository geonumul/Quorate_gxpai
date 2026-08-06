"""**실시도면 항목** - 치수선·벽체 일람·면적표·도면 목록. 신규 (2026-07-31).

## 실시도면이 개념설계와 다른 점

개념설계는 "어느 방이 어느 등급인가"를 말한다. 실시도면은 **시공할 수 있어야** 한다.
그러려면 치수가 있어야 하고, 벽이 무엇으로 만들어지는지 적혀 있어야 한다.

    치수선      실 크기, 통로폭, 개구부 폭      건축도면 전체
    벽체 일람   두께·심재                     `THK150 64K그라스울 판넬`
    면적표      실별 면적, 연면적              `용적률산정용 연면적 3,926.32㎡`
    도면 목록   시트 인덱스                   `명 축척 NONE 1/100`

## 우리가 낼 수 있는 것과 없는 것을 가른다

치수와 면적은 **폴리곤에서 그대로 나온다.** 우리가 만든 배치니까 정확히 안다.
그런데 벽체 사양(심재·내화)은 **모른다.** 도면에서 본 값이 있지만 그것은
그 시설의 값이지 이 시설의 값이 아니다.

    낼 수 있다  치수, 면적, 도면 목록          <- 우리 배치에서 나온다
    모른다      심재, 내화등급, 마감, 레벨      <- 발주처가 정한다

**모르는 것은 일람표에 빈칸으로 둔다.** 도면에서 본 값을 기본값으로 채우면
검수자가 확정으로 읽고 그대로 시공한다.

## 면적은 두 가지다

    실면적(내벽 안쪽)   폴리곤 그대로
    연면적(용적률용)    벽 두께와 코어를 포함해야 한다 - **우리는 모른다**

우리 폴리곤은 벽 중심선이 아니라 실 경계다. 그래서 연면적을 낼 수 없다.
합계를 내되 **'실면적 합계'라고 이름 붙이고 연면적이 아니라고 적는다.**
그 둘을 섞으면 용적률 계산이 틀어진다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# 치수선을 놓을 자리(mm). 평면 바깥으로 이만큼 뺀다
DIM_OFFSET_MM = 1_500.0
DIM_TEXT_MM = 220.0
# 치수를 적을 최소 길이(mm). 이보다 짧으면 글자가 겹친다
DIM_MIN_MM = 800.0


@dataclass
class AreaRow:
    room_no: str
    name: str
    grade: str | None
    kind: str
    width_mm: float
    depth_mm: float
    area_m2: float
    source: str


@dataclass
class DetailResult:
    areas: list[AreaRow] = field(default_factory=list)
    walls: list[dict] = field(default_factory=list)
    sheets: list[dict] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _bbox(poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def area_table(shapes) -> list[AreaRow]:
    """실별 면적표. **폴리곤에서 그대로 낸다.**"""
    out: list[AreaRow] = []
    for s in shapes:
        if len(s.polygon) < 3:
            continue
        x0, y0, x1, y1 = _bbox(s.polygon)
        # 신발끈 공식. 직사각형이 아니어도 맞는다
        a = 0.0
        n = len(s.polygon)
        for i in range(n):
            ax, ay = s.polygon[i]
            bx, by = s.polygon[(i + 1) % n]
            a += ax * by - bx * ay
        out.append(AreaRow(
            room_no=s.room_no, name=s.name, grade=s.grade,
            kind=getattr(s, "kind", "room"),
            width_mm=round(x1 - x0, 1), depth_mm=round(y1 - y0, 1),
            area_m2=round(abs(a) / 2.0 / 1_000_000.0, 2),
            source=getattr(s, "area_source", "") or ""))
    return out


def area_summary(rows: list[AreaRow]) -> dict:
    """합계. **연면적이라고 부르지 않는다.**

    우리 폴리곤은 벽 중심선이 아니라 실 경계다. 벽 두께와 코어(계단·EV)가
    빠져 있어 **용적률 산정용 연면적이 될 수 없다.** 이름을 정확히 붙인다.
    """
    by_kind: dict[str, float] = {}
    for r in rows:
        by_kind[r.kind] = by_kind.get(r.kind, 0.0) + r.area_m2
    return {
        "실면적 합계(㎡)": round(sum(r.area_m2 for r in rows), 2),
        "종류별(㎡)": {k: round(v, 2) for k, v in sorted(by_kind.items())},
        "실 수": len(rows),
        "판단": ("**연면적이 아니다.** 우리 폴리곤은 벽 중심선이 아니라 실 경계이고, "
               "벽 두께와 코어(계단·EV·PS)가 빠져 있다. 용적률 산정에 쓰면 안 된다 - "
               "그 값은 건축 설계가 낸다"),
    }


def wall_schedule(shapes, cfg: dict | None = None) -> list[dict]:
    """벽체 일람표. **두께만 우리가 알고 사양은 모른다.**

    도면에서 `THK150 64K그라스울 판넬`, 클린판넬 t50 을 봤지만 그것은
    그 시설의 값이다. 기본값으로 채우면 검수자가 확정으로 읽는다.
    """
    c = cfg or {}
    from .layout_grid import WALL_MM

    kinds = {getattr(s, "kind", "room") for s in shapes}
    rows = [{
        "구분": "실간 칸막이벽",
        "두께(mm)": c.get("partition_mm", WALL_MM),
        "심재": None, "마감": None, "내화등급": None,
        "근거": "우리 배치가 쓴 벽 두께. **심재·내화는 발주처가 정한다**",
    }]
    if "corridor" in kinds:
        rows.append({
            "구분": "복도 경계벽",
            "두께(mm)": c.get("partition_mm", WALL_MM),
            "심재": None, "마감": None, "내화등급": None,
            "근거": "같은 두께로 놓았다. 실제로는 다를 수 있다",
        })
    rows.append({
        "구분": "외벽",
        "두께(mm)": None, "심재": None, "마감": None, "내화등급": None,
        "근거": "**우리는 외벽을 만들지 않는다.** 건축 설계가 정한다",
    })
    return rows


def sheet_index(sheet_paths, drawing_no: str = "",
                scale_denom: int | None = None) -> list[dict]:
    """도면 목록(시트 인덱스). 실시도면 필수 항목이다."""
    out = []
    for i, p in enumerate(sheet_paths):
        name = getattr(p, "stem", str(p))
        out.append({
            "순번": i + 1,
            "도면명": name,
            "도면번호": _bump(drawing_no, i),
            "축척": (f"1/{scale_denom}" if scale_denom else None),
            "비고": None,
        })
    return out


def _bump(base: str, i: int) -> str:
    if not base or i == 0:
        return base
    head, _, tail = base.rpartition("-")
    if not head or not tail.isdigit():
        return base
    return f"{head}-{int(tail) + i:0{len(tail)}d}"


def draw_dimensions(msp, shapes, layer: str = "치수") -> int:
    """평면 바깥에 **전체 폭·깊이 치수선**을 놓고, 방마다 크기를 적는다.

    실제 도면처럼 치수선 사슬을 다 놓지는 않는다. **지금 내는 것은
    실 크기와 전체 크기뿐**이고, 그것을 점검표에 정확히 적는다.
    """
    import ezdxf

    if not shapes:
        return 0
    xs = [p[0] for s in shapes for p in s.polygon]
    ys = [p[1] for s in shapes for p in s.polygon]
    if not xs:
        return 0
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    n = 0

    # 전체 폭 (평면 아래)
    yd = y0 - DIM_OFFSET_MM
    msp.add_line((x0, yd), (x1, yd), dxfattribs={"layer": layer})
    msp.add_text(f"{x1 - x0:,.0f}", height=DIM_TEXT_MM * 1.4,
                 dxfattribs={"layer": layer}).set_placement(
        ((x0 + x1) / 2, yd + DIM_TEXT_MM),
        align=ezdxf.enums.TextEntityAlignment.CENTER)
    n += 1
    # 전체 깊이 (평면 왼쪽)
    xd = x0 - DIM_OFFSET_MM
    msp.add_line((xd, y0), (xd, y1), dxfattribs={"layer": layer})
    msp.add_text(f"{y1 - y0:,.0f}", height=DIM_TEXT_MM * 1.4,
                 dxfattribs={"layer": layer}).set_placement(
        (xd - DIM_TEXT_MM, (y0 + y1) / 2),
        align=ezdxf.enums.TextEntityAlignment.CENTER)
    n += 1

    # 방마다 `가로 x 세로`
    for s in shapes:
        if len(s.polygon) < 3:
            continue
        a0, b0, a1, b1 = _bbox(s.polygon)
        w, d = a1 - a0, b1 - b0
        if w < DIM_MIN_MM or d < DIM_MIN_MM:
            continue                      # 글자가 겹친다. **억지로 적지 않는다**
        msp.add_text(f"{w:,.0f} x {d:,.0f}", height=DIM_TEXT_MM,
                     dxfattribs={"layer": layer}).set_placement(
            ((a0 + a1) / 2, b0 + DIM_TEXT_MM * 0.6),
            align=ezdxf.enums.TextEntityAlignment.CENTER)
        n += 1
    return n


def build(shapes, sheet_paths=None, drawing_no: str = "",
          scale_denom: int | None = None, cfg: dict | None = None
          ) -> DetailResult:
    rows = area_table(shapes)
    return DetailResult(
        areas=rows,
        walls=wall_schedule(shapes, cfg),
        sheets=sheet_index(sheet_paths or [], drawing_no, scale_denom),
        notes=[
            "치수는 **우리 배치에서 나온 값**이다. 실제 시공 치수는 구조·설비 "
            "간섭 검토 뒤에 정해진다",
            "벽체 심재·내화등급·마감은 **비워 뒀다.** 도면에서 본 값을 채우면 "
            "그 시설의 값을 이 시설에 씌우는 것이 된다",
            "면적 합계는 **실면적**이지 연면적이 아니다",
        ])
