"""**기류 화살표·에어락 유형·인터락 위치.** 신규 (2026-07-31).

셋 다 **이미 가진 것에서 나온다.** 새로 물어볼 것이 없다.

    기류 방향   차압에서 나온다. 높은 데서 낮은 데로 흐른다
    에어락 유형  양쪽 등급에서 나온다. 등급이 다르면 Cascade 다
    인터락      에어락이면 요구된다(별표1 제4호 파목)

## 기류 화살표 - 차압이 방향을 정한다

1068·1089 범례가 화살표를 두 종류로 나눈다.

    실선 화살표   차압이 설정된 구간(기류 방향이 관리된다)
    점선/없음     차압계 설치가 요구되지 않는 위치

그래서 **차압이 같은 두 방 사이에는 화살표를 그리지 않는다.** 동압 구간이다.
그리지 않는 것이 정보다 - 아무 데나 화살표를 그리면 "여기 기류가 관리된다"고
말하는 것이 된다.

## 에어락 유형 - 등급이 정한다

859/771/994/1077 범례가 네 유형을 준다.

    Cascade                  한쪽이 높고 한쪽이 낮다. **등급이 다를 때**
    Cascade-by-equilibration 같은 방향인데 중간에 평형
    Bubble                   에어락이 양쪽보다 **높다**
    Sink                     에어락이 양쪽보다 **낮다**

그리고 **Bubble/Sink 는 양쪽 등급이 같을 때만** 쓴다(`_airlock.SAME_GRADE_ONLY`).
우리 경계 에어락은 등급이 다른 구역을 잇는다. 그러니 **Cascade** 다.
그것 말고는 우리가 고를 수 없다 - 고르면 지어내는 것이다.

## 인터락 - 에어락이면 요구된다

별표1 제4호 파목. 에어락 양쪽 문이 동시에 열리면 에어락이 아니다.
우리는 에어락을 만들었으니 **인터락이 필요한 자리를 안다.**
다만 **어떤 장치인지는 모른다**(전기식·기계식·경보). 위치만 표시한다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# 화살표 크기(mm)
ARROW_LEN_MM = 1_200.0
ARROW_HEAD_MM = 300.0
# 차압이 이만큼 넘게 차이 나야 방향이 있다고 본다(Pa).
#   도면 주기가 동압을 정상으로 인정하므로 **0 차이는 방향이 없다**
MIN_DIFF_PA = 0.1


@dataclass
class Arrow:
    """기류 화살표 하나. **높은 데서 낮은 데로.**"""
    frm: str                     # 방 번호(고압)
    to: str                      # 방 번호(저압)
    x: float
    y: float
    dx: float                    # 방향 단위벡터
    dy: float
    diff_pa: float
    basis: str = "차압 배정값에서 냈다"


@dataclass
class AirflowResult:
    arrows: list[Arrow] = field(default_factory=list)
    airlocks: list[dict] = field(default_factory=list)
    interlocks: list[dict] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _centre(shape):
    xs = [p[0] for p in shape.polygon]
    ys = [p[1] for p in shape.polygon]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def build(shapes, doors, assigns) -> AirflowResult:
    """문마다 기류 방향을, 에어락마다 유형과 인터락을 낸다.

    **등급 서열(rank)을 받지 않는다.** 방향은 차압이 정하고, 에어락 유형은
    '양쪽 등급이 같은가 다른가'만 보면 된다. 안 쓰는 인자를 두면 다음 사람이
    그것으로 무언가 정해지는 줄 안다.
    """
    pa = {a.room_no: a.pressure_pa for a in assigns}
    by_no = {s.room_no: s for s in shapes}
    res = AirflowResult()

    # ── 기류 화살표. **차압이 방향을 정한다**
    for d in doors:
        a, b = pa.get(d.a), pa.get(d.b)
        if a is None or b is None:
            continue                     # 압력을 모르면 방향도 모른다
        if abs(a - b) < MIN_DIFF_PA:
            continue                     # **동압 구간에는 안 그린다**
        hi, lo = (d.a, d.b) if a > b else (d.b, d.a)
        cx, cy = _centre(by_no[hi])
        tx, ty = _centre(by_no[lo])
        n = ((tx - cx) ** 2 + (ty - cy) ** 2) ** 0.5 or 1.0
        res.arrows.append(Arrow(
            frm=hi, to=lo, x=d.x, y=d.y,
            dx=(tx - cx) / n, dy=(ty - cy) / n,
            diff_pa=round(abs(a - b), 1)))

    # ── 에어락 유형. **등급이 다르면 Cascade 다**
    for s in shapes:
        if getattr(s, "kind", "") not in ("airlock", "gowning"):
            continue
        nb = sorted({d.b if d.a == s.room_no else d.a
                     for d in doors if s.room_no in (d.a, d.b)})
        grades = sorted({by_no[n].grade for n in nb
                         if n in by_no and by_no[n].grade})
        if len(grades) >= 2:
            kind, why = "Cascade", (
                "양쪽 등급이 다르다. **Bubble/Sink 는 양쪽 등급이 같을 때만** "
                "쓴다(859/771/994/1077 범례). 그러니 Cascade 말고는 없다")
        else:
            kind, why = None, (
                "양쪽 등급이 같다. Cascade / Bubble / Sink 가 다 가능하다 - "
                "**공정이 정한다. 우리가 고르면 지어내는 것이다**")
        res.airlocks.append({
            "방번호": s.room_no, "이름": s.name, "유형": kind,
            "이웃 등급": grades, "근거": why})

    # ── 인터락. **에어락이면 요구된다**
    for al in res.airlocks:
        cnt = sum(1 for d in doors if al["방번호"] in (d.a, d.b))
        res.interlocks.append({
            "방번호": al["방번호"], "이름": al["이름"], "문 수": cnt,
            "요구": cnt >= 2,
            "장치": None,
            "근거": ("고시 별표1 제4호 파목 - 에어락 양쪽 문이 동시에 열리면 "
                   "에어락이 아니다. **어떤 장치인지(전기식·기계식·경보)는 "
                   "모른다 - 위치만 표시한다**"),
        })

    res.notes = [
        "화살표는 **배정한 차압에서 낸 방향**이다. 차압이 바뀌면 방향도 바뀐다",
        "**동압 구간에는 화살표를 안 그린다.** 안 그리는 것이 정보다 - "
        "아무 데나 그리면 '여기 기류가 관리된다'고 말하는 것이 된다",
        "에어락 유형은 등급이 다를 때만 정해진다. 같으면 비워 둔다",
    ]
    return res


def draw_arrows(msp, arrows, layer: str = "기류") -> int:
    """화살표를 그린다. 실선 하나 + 머리 두 선."""
    n = 0
    for a in arrows:
        x0, y0 = a.x - a.dx * ARROW_LEN_MM / 2, a.y - a.dy * ARROW_LEN_MM / 2
        x1, y1 = a.x + a.dx * ARROW_LEN_MM / 2, a.y + a.dy * ARROW_LEN_MM / 2
        msp.add_line((x0, y0), (x1, y1), dxfattribs={"layer": layer})
        # 머리 - 진행 방향에서 좌우로 벌린다
        px, py = -a.dy, a.dx
        for s in (1, -1):
            msp.add_line(
                (x1, y1),
                (x1 - a.dx * ARROW_HEAD_MM + px * ARROW_HEAD_MM * 0.5 * s,
                 y1 - a.dy * ARROW_HEAD_MM + py * ARROW_HEAD_MM * 0.5 * s),
                dxfattribs={"layer": layer})
        n += 1
    return n


def draw_interlocks(msp, interlocks, shapes, layer: str = "인터락") -> int:
    """인터락이 필요한 자리에 표시를 놓는다. **장치 종류는 안 적는다.**"""
    import ezdxf

    by_no = {s.room_no: s for s in shapes}
    n = 0
    for it in interlocks:
        if not it["요구"]:
            continue
        s = by_no.get(it["방번호"])
        if not s:
            continue
        cx, cy = _centre(s)
        msp.add_circle((cx, cy), radius=350.0, dxfattribs={"layer": layer})
        msp.add_text("ITL", height=250.0,
                     dxfattribs={"layer": layer}).set_placement(
            (cx, cy - 125.0), align=ezdxf.enums.TextEntityAlignment.CENTER)
        n += 1
    return n
