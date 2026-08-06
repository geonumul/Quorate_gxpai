"""**패스박스와 차압계.** 신규 (2026-07-31).

둘 다 **차압 경계에서 나온다.** 등급이 바뀌는 자리가 곧 그 둘이 필요한 자리다.

## 패스박스 - 물건은 사람 문으로 안 다닌다

경계마다 자재 갈래를 냈다(`csp.py`). 그런데 **작은 물건까지 자재전실로
옮기지는 않는다.** 실제 도면은 패스박스를 쓴다.

    `P/B 600*600`   개구부 데이터에서 2,446건 나왔다(가장 흔한 개구부)

그리고 **패스박스는 인터락이 필수**다(근거 4곳). 양쪽이 동시에 열리면
등급 경계가 뚫린다 - 문이 둘인 에어락과 같은 이유다.

## 차압계 - 차압이 설정된 곳에만

참고도면 시트3 이 차압계를 아날로그 21 / 디지털 7 로 구분해 놓았다.
**차압이 설정된 구간에만 단다.** 동압 구간에 달면 잴 것이 없다.

우리는 `airflow.py` 가 낸 화살표를 그대로 쓴다 - 화살표가 있는 곳이
차압이 관리되는 곳이고, 거기가 차압계 자리다.

## 하지 않는 것

- **패스박스 크기를 고르지 않는다.** 600x600 이 가장 흔하지만 무엇을
  옮기는지에 따라 다르다. 가장 흔한 값을 쓰되 '가장 흔한 값'이라고 적는다.
- 차압계 종류(아날로그·디지털)를 고르지 않는다. 발주처가 정한다.
- 마우스홀·에어커튼을 놓지 않는다. **언제 쓰는지 근거가 없다.**
  분진 이송이나 컨베이어 관통이 있어야 하는데 우리는 공정 설비를 모른다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# 패스박스 크기(mm). 개구부 데이터에서 가장 흔한 값이다.
#   **가장 흔하다는 것이 옳다는 뜻은 아니다** - 무엇을 옮기는지에 따라 다르다
PB_W_MM = 600.0
PB_H_MM = 600.0


@dataclass
class PassBox:
    pb_no: str
    a: str                       # 낮은 등급 쪽 방
    b: str                       # 높은 등급 쪽 방
    x: float
    y: float
    w_mm: float = PB_W_MM
    h_mm: float = PB_H_MM
    interlock_required: bool = True
    basis: str = ""


@dataclass
class Gauge:
    gauge_no: str
    a: str
    b: str
    x: float
    y: float
    diff_pa: float
    kind: str | None = None      # 아날로그 | 디지털. **모른다**
    basis: str = ""


@dataclass
class OpeningResult:
    pass_boxes: list[PassBox] = field(default_factory=list)
    gauges: list[Gauge] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def build(shapes, doors, assigns, arrows) -> OpeningResult:
    """자재 경계마다 패스박스를, 차압 구간마다 차압계를 놓는다."""
    by_no = {s.room_no: s for s in shapes}
    pa = {a.room_no: a.pressure_pa for a in assigns}
    res = OpeningResult()

    # ── 패스박스. **자재 갈래 경계**에 놓는다
    seq = 0
    for d in doors:
        sa, sb = by_no.get(d.a), by_no.get(d.b)
        if not sa or not sb:
            continue
        lanes = {getattr(sa, "lane", None), getattr(sb, "lane", None)}
        if "material" not in lanes:
            continue
        if sa.grade == sb.grade:
            continue                      # 등급이 같으면 경계가 아니다
        x, y = pa.get(d.a), pa.get(d.b)
        lo, hi = (d.a, d.b) if (x or 0) <= (y or 0) else (d.b, d.a)
        seq += 1
        res.pass_boxes.append(PassBox(
            pb_no=f"PB{seq:03d}", a=lo, b=hi, x=d.x, y=d.y,
            basis=("자재 갈래의 등급 경계다. 작은 물건을 자재전실로 옮기지 "
                   "않으려면 패스박스가 필요하다. **인터락 필수** - 양쪽이 "
                   "동시에 열리면 등급 경계가 뚫린다(근거 4곳)")))

    # ── 차압계. **화살표가 있는 곳이 차압이 관리되는 곳**이다
    for i, a in enumerate(arrows, start=1):
        res.gauges.append(Gauge(
            gauge_no=f"DPG{i:03d}", a=a.frm, b=a.to, x=a.x, y=a.y,
            diff_pa=a.diff_pa,
            basis=("차압이 설정된 구간에만 단다. 동압 구간에 달면 잴 것이 없다. "
                   "**종류(아날로그·디지털)는 발주처가 정한다** - "
                   "참고도면 시트3 이 21 : 7 로 섞어 쓴다")))

    res.notes = [
        f"패스박스 크기 {PB_W_MM:.0f}x{PB_H_MM:.0f} 는 **가장 흔한 값**이다"
        "(개구부 데이터 2,446건). 무엇을 옮기는지에 따라 달라진다",
        "**패스박스 인터락은 선택이 아니다.** 양쪽이 동시에 열리면 등급 경계가 "
        "뚫린다 - 문이 둘인 에어락과 같은 이유다",
        "마우스홀·에어커튼은 놓지 않았다. **언제 쓰는지 근거가 없다** - "
        "분진 이송이나 컨베이어 관통을 알아야 하는데 공정 설비를 모른다",
        "차압계는 화살표가 있는 자리에만 놓았다. 화살표가 바뀌면 같이 바뀐다",
    ]
    return res


def draw(msp, res: OpeningResult, pb_layer: str = "패스박스",
         dpg_layer: str = "차압계") -> tuple[int, int]:
    """패스박스는 네모, 차압계는 동그라미에 `DPG`."""
    import ezdxf

    for pb in res.pass_boxes:
        w, h = pb.w_mm / 2, pb.h_mm / 2
        msp.add_lwpolyline(
            [(pb.x - w, pb.y - h), (pb.x + w, pb.y - h),
             (pb.x + w, pb.y + h), (pb.x - w, pb.y + h)],
            close=True, dxfattribs={"layer": pb_layer})
        msp.add_text(f"P/B {pb.w_mm:.0f}*{pb.h_mm:.0f}", height=160.0,
                     dxfattribs={"layer": pb_layer}).set_placement(
            (pb.x, pb.y + h + 120.0),
            align=ezdxf.enums.TextEntityAlignment.CENTER)
    for g in res.gauges:
        msp.add_circle((g.x, g.y), radius=260.0,
                       dxfattribs={"layer": dpg_layer})
        msp.add_text("DPG", height=170.0,
                     dxfattribs={"layer": dpg_layer}).set_placement(
            (g.x, g.y - 85.0), align=ezdxf.enums.TextEntityAlignment.CENTER)
    return len(res.pass_boxes), len(res.gauges)
