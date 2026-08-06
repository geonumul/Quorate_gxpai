# -*- coding: utf-8 -*-
"""문(door)으로 **벽에 뚫린 구멍을 막는다**. flood-fill 이 옆방으로 새지 않게.

## 무엇이 문제였나

기준 시설 평면도에서 flood-fill 이 96방 중 **45방**만 잡았다(3F 는 38 중 9). 원인:
CAD 평면도는 **문 자리에 벽을 그리지 않는다.** 벽에 구멍이 뚫려 있으니 fill 이
그 구멍으로 옆방, 복도로 줄줄 새어나가 여러 방이 하나의 거대한 덩어리가 됐다.

`close_gap_mm`(모폴로지 닫기)로 메우려 했지만, 문 폭이 900~2000mm 라 그만큼 키우면
**작은 방(전실 2~4㎡)이 통째로 삼켜진다.** 실제로 그렇게 망가뜨렸다.
문 폭만큼의 틈은 문 자체로 막아야지, 뭉뚱그려 메울 수 없다.

## 문 블록이 답을 갖고 있다

기준 시설 평면도에는 문 블록이 102개 있다(`Panel Door 11` ×52, `Panel Door 12` ×33 …).
블록 안을 뜯어보니:

    ARC  중심(222837,6354) r=970  180°~270°     ← 문이 열리는 궤적
    LWPOLY (222837,6354)(222797,6354)(222797,5384)(222837,5384)   ← 열린 문짝

**호의 중심 = 경첩.** 호의 두 끝점 중
    - 하나는 **닫힌 위치** - 벽 구멍을 정확히 가로지른다
    - 하나는 **열린 위치** - 방 안쪽 허공을 가리킨다 (문짝이 그려진 곳)
경첩에서 닫힌 위치까지 선을 그으면 **구멍이 정확히 막힌다.**

## 어느 끝점이 닫힌 위치인가 - 벽에게 물어본다

각도로 추측하지 않는다(회전, 거울반사에 또 당한다. 화살표에서 겪었다).
**벽에 붙어 있는 쪽이 닫힌 위치다.** 닫힌 문의 끝은 반대쪽 문설주(벽)에 닿는다.
열린 문의 끝은 방 한가운데 떠 있다.
→ 이미 만들어 둔 **벽 격자**에서 각 끝점 주변에 벽이 있는지 세어 보고 고른다.
   틀리면 벽 격자가 알려준다. **자기검증이 되는 방법이다.**

## 호가 없는 문 - 블록으로 잡는다 (2026-07-24 추가)

여기까지가 예전 한계였다. *"호가 아예 없는 문 블록은 손대지 않는다."*

주사제 도면에서 그 한계가 드러났다. 문이 **블록으로만** 그려져 있다.

    판넬문 1000  380개    큐비클DOOR 100개    핸드도어 80개
    door_6 110개         점검문 800 30개     장애인화장실자동문 10개

**자동문, 미닫이문은 스윙 호가 없다.** 호로만 찾으면 원리적으로 못 잡는다.
그리고 이름에 폭까지 들어 있다(판넬문 **1000**, 점검문 **800**).

블록 안 기하의 **가장 먼 두 점**을 이으면 문틀을 가로지르는 선이 된다.
문 블록은 폭이 길고 두께가 얇은 직사각형이라 그 대각선이 곧 개구부 방향이다.

**자기검증은 그대로다.** 두 끝이 벽에 안 닿으면 **안 그린다.**
문이 아닌 블록(문서보관실 같은 이름)이 걸려도 벽에 안 닿으니 저절로 걸러진다.

## 한계 (정직하게)
- 미닫이문(`SD(W-1050)` = Sliding Door, 8개)은 호가 문짝의 궤적이 아니다.
  같은 규칙을 적용하면 엉뚱한 선을 그을 수 있다 → **양쪽 끝점 다 벽에서 멀면 그린다**
  대신 **아무것도 그리지 않는다**. 조용히 틀린 것보다 안 막는 게 낫다(그 방은 실패로 남는다).
- 막은 결과는 반드시 방 개수로 확인한다. **좋아지지 않으면 쓰지 않는다.**
"""
from __future__ import annotations

import math

import numpy as np

# 끝점 주변에서 벽을 찾을 반경(격자 칸). 문설주가 격자 한 칸에 정확히 안 떨어져도 잡히게.
_PROBE = 2
# 이 정도 벽 픽셀도 없으면 "벽에 안 닿았다"고 본다.
_MIN_WALL_HITS = 1


def iter_door_arcs(doc, door_layers: list[str], max_depth: int = 4):
    """문 레이어에 놓인 **블록 안까지 들어가** 호(ARC)를 세계좌표로 뽑는다.

    (center_x, center_y, radius, start_deg, end_deg) 를 내놓는다.

    블록 재귀가 꼭 필요하다. 문 기하는 블록 **정의 안**에 있다.
      모델스페이스만 훑으면 `Panel Door 11` 102개가 통째로 안 보인다.
      텍스트에서 똑같은 함정에 빠졌었다(dxftext.iter_label_texts).
    """
    from ezdxf.math import Matrix44

    # `*하니컴패널` 처럼 `*` 로 시작하고 뒤가 더 있으면 접미사 매칭이다(층별 XREF 대응).
    #   boundaries._iter_wall_segments 와 같은 규칙. 08_의료기기_C 문 레이어가
    #   'A-지상2층 평면도$0$DOOR' 처럼 층 접두가 붙어 접미사 하나로 층 전체를 잡는다.
    want = {lay.lower() for lay in door_layers if not lay.startswith("*")}
    suffixes = tuple(lay.lower()[1:] for lay in door_layers
                     if len(lay) > 1 and lay.startswith("*"))

    def walk(container, mat, parent_layer, depth):
        for e in container:
            t = e.dxftype()
            if t == "INSERT":
                if depth >= max_depth:
                    continue
                blk = doc.blocks.get(e.dxf.name)
                if blk is None:
                    continue
                m = e.matrix44()
                if mat is not None:
                    m = m @ mat
                # 블록 안 엔티티의 레이어가 '0' 이면 INSERT 의 레이어를 상속한다(CAD 규칙)
                yield from walk(blk, m, e.dxf.layer, depth + 1)
                continue

            if t != "ARC":
                continue
            lay = e.dxf.layer
            if lay == "0" and parent_layer:
                lay = parent_layer
            ll = lay.lower()
            if ll not in want and not (suffixes and ll.endswith(suffixes)):
                continue

            c, r = e.dxf.center, e.dxf.radius
            a0, a1 = e.dxf.start_angle, e.dxf.end_angle
            p0 = (c.x + r * math.cos(math.radians(a0)), c.y + r * math.sin(math.radians(a0)))
            p1 = (c.x + r * math.cos(math.radians(a1)), c.y + r * math.sin(math.radians(a1)))
            cc = (c.x, c.y)
            if mat is not None:
                cc = mat.transform((c.x, c.y, 0.0))
                q0 = mat.transform((p0[0], p0[1], 0.0))
                q1 = mat.transform((p1[0], p1[1], 0.0))
                cc, p0, p1 = (cc.x, cc.y), (q0.x, q0.y), (q1.x, q1.y)

                # **거울반사(xscale<0)면 호의 방향이 뒤집힌다.**
                #
                #   DXF 의 ARC 는 **항상 반시계**로 start_angle → end_angle 이다.
                #   그런데 거울반사된 블록 안에서는 세계좌표 기준으로 **시계방향**이 된다.
                #
                #   door_swing 은 `(a1 - a0) % 360` 으로 **늘 반시계**로 훑는다.
                #   → 거울반사된 90° 문이 **270° 부채꼴**로 뒤집혀 검사된다.
                #     문이 지나가지도 않는 반대편에서 기둥을 찾아내 **거짓 "못 열림"** 을 낸다.
                #
                #   화살촉에서 이미 당한 것과 **똑같은 함정**이다(28개 중 9개를 거꾸로 읽었다).
                #   → 반사면 두 끝점을 **맞바꾼다.** 그러면 반시계 훑기가 다시 맞는다.
                r0, r1 = mat.get_row(0), mat.get_row(1)
                if (r0[0] * r1[1] - r0[1] * r1[0]) < 0:      # 2×2 행렬식 < 0 = 반사
                    p0, p1 = p1, p0
            yield (cc, p0, p1)

    yield from walk(doc.modelspace(), None, None, 0)


# 문 블록 이름으로 볼 낱말. 프로파일 `boundaries.door_block_regex` 로 덮어쓸 수 있다.
#   '문서', '주문' 처럼 '문' 이 든 다른 낱말을 걸러야 한다.
DOOR_NAME_RE = r"(door|도어|(?<!문)문\s*\d|판넬문|점검문|방열문|자동문|방화문|양개|편개)"
_NOT_DOOR_RE = r"(문서|주문|부문|전문|방문객)"

# 문 블록의 개구부로 인정할 폭(mm). 이 밖이면 문이 아니다.
_BLOCK_SPAN_MIN, _BLOCK_SPAN_MAX = 500.0, 3000.0


def iter_door_block_spans(doc, door_layers: list[str], name_re: str | None = None,
                          max_depth: int = 4):
    """문 **블록**에서 개구부를 가로지르는 선분을 뽑는다. (p0, p1) 세계좌표.

    호(ARC)가 든 블록은 건너뛴다 - 그건 `iter_door_arcs` 가 더 정확하게 처리한다.
    여기서 잡는 것은 **자동문, 미닫이문처럼 스윙 호가 없는 문**이다.

    레이어로 거르지 않는다. 문 블록이 벽 레이어에 얹혀 있는 도면이 있어서
    레이어로 거르면 통째로 놓친다. 대신 **이름과 크기**로 거른다.
    """
    import re as _re

    from ..ingest.blockwalk import walk as _walk, world_point

    ok = _re.compile(name_re or DOOR_NAME_RE, _re.I)
    no = _re.compile(_NOT_DOOR_RE)

    for e, mat, _lay in _walk(doc, max_depth=max_depth, yield_inserts=True):
        if e.dxftype() != "INSERT":
            continue
        nm = str(e.dxf.name).split("$")[-1]
        if not ok.search(nm) or no.search(nm):
            continue
        blk = doc.blocks.get(e.dxf.name)
        if blk is None:
            continue
        m = e.matrix44()
        if mat is not None:
            m = m @ mat

        pts: list[tuple[float, float]] = []
        has_arc = False
        for c in blk:
            t = c.dxftype()
            if t == "ARC":
                has_arc = True
                break
            if t == "LINE":
                for q in (c.dxf.start, c.dxf.end):
                    pts.append(world_point(q, m))
            elif t == "LWPOLYLINE":
                for q in c.get_points():
                    pts.append(world_point(type("P", (), {"x": q[0], "y": q[1]})(), m))
        if has_arc or len(pts) < 2:
            continue

        # 가장 먼 두 점 = 개구부를 가로지르는 방향.
        # 문 블록은 폭이 길고 두께가 얇아 대각선이 곧 폭에 가깝다.
        best = None
        bd = 0.0
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                d = math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1])
                if d > bd:
                    bd, best = d, (pts[i], pts[j])
        if best is None or not (_BLOCK_SPAN_MIN <= bd <= _BLOCK_SPAN_MAX):
            continue
        yield best


def iter_door_leaf_lines(doc, door_layers, leaf_min: float, leaf_max: float,
                         max_depth: int = 4):
    """문 레이어의 **문짝 선**을 뽑는다(스윙 호도 문 블록도 없는 도면용). (p0, p1) 세계좌표.

    11_HACCP 은 문을 스윙 호가 아니라 **문짝 선**(~900mm LINE, ~944mm LWPOLYLINE)으로만
    그린다. 문 블록도 없다(0개). 그래서 iter_door_arcs, iter_door_block_spans 가 둘 다
    비어 door 인접이 0 이었다.

    문짝 선 하나는 **열린 문짝**이다. 한 끝(경첩)은 벽(문설주)에 닿고, 다른 끝은
    방 안 허공에 떠 있다. 이 함수는 문짝 선 자체를 돌려주고, **개구부 방향은
    door_barriers 가 벽 격자에게 물어 정한다**(각도로 추측하지 않는다 - 회전/거울에 당한다).

    길이로 거른다(leaf_min~leaf_max, 보통 700~1200mm). 문틀 짧은 선(300mm)이나
    긴 선은 문짝이 아니다.
    """
    from ..ingest.blockwalk import walk as _walk, world_point

    want = {lay.lower() for lay in door_layers if not lay.startswith("*")}
    suffixes = tuple(lay.lower()[1:] for lay in door_layers
                     if len(lay) > 1 and lay.startswith("*"))

    def _match(lay):
        ll = lay.lower()
        return ll in want or (suffixes and ll.endswith(suffixes))

    for e, mat, lay in _walk(doc, max_depth=max_depth):
        if not _match(lay):
            continue
        t = e.dxftype()
        pts: list[tuple[float, float]] = []
        try:
            if t == "LINE":
                pts = [world_point(e.dxf.start, mat), world_point(e.dxf.end, mat)]
            elif t == "LWPOLYLINE":
                raw = [world_point(type("P", (), {"x": q[0], "y": q[1]})(), mat)
                       for q in e.get_points("xy")]
                # 폴리라인은 가장 먼 두 점(문짝의 폭 방향)을 쓴다
                best, bd = None, 0.0
                for i in range(len(raw)):
                    for j in range(i + 1, len(raw)):
                        d = math.hypot(raw[i][0] - raw[j][0], raw[i][1] - raw[j][1])
                        if d > bd:
                            bd, best = d, (raw[i], raw[j])
                if best:
                    pts = list(best)
        except Exception:                       # noqa: BLE001
            continue
        if len(pts) != 2:
            continue
        L = math.hypot(pts[0][0] - pts[1][0], pts[0][1] - pts[1][1])
        if leaf_min <= L <= leaf_max:
            yield pts[0], pts[1]


def _wall_near(walls: np.ndarray, x: int, y: int, probe: int = _PROBE) -> int:
    """격자 (x,y) 둘레 probe 칸 안의 벽 픽셀 수."""
    h, w = walls.shape
    y0, y1 = max(0, y - probe), min(h, y + probe + 1)
    x0, x1 = max(0, x - probe), min(w, x + probe + 1)
    if y0 >= y1 or x0 >= x1:
        return 0
    return int(walls[y0:y1, x0:x1].sum())


def door_barriers(doc, door_layers: list[str], walls: np.ndarray,
                  minx: float, miny: float, cell: float,
                  block_name_re: str | None = None,
                  leaf_mm: tuple[float, float] | None = None
                  ) -> list[tuple[float, float, float, float]]:
    """문마다 **닫힌 위치** 선분을 하나씩 돌려준다(세계좌표 x0,y0,x1,y1).

    walls: 이미 벽만으로 만든 격자(1=벽). **이 격자에게 어느 쪽이 벽인지 물어본다.**

    leaf_mm: (최소, 최대) 문짝 폭 범위. 주면 **문짝 선** 경로를 켠다(opt-in).
      스윙 호도 문 블록도 없이 문짝 선으로만 그린 도면(11_HACCP)용.
    """
    out: list[tuple[float, float, float, float]] = []

    def g(p):
        return int((p[0] - minx) / cell), int((p[1] - miny) / cell)

    for c, p0, p1 in iter_door_arcs(doc, door_layers):
        gx0, gy0 = g(p0)
        gx1, gy1 = g(p1)
        h0 = _wall_near(walls, gx0, gy0)
        h1 = _wall_near(walls, gx1, gy1)

        if h0 < _MIN_WALL_HITS and h1 < _MIN_WALL_HITS:
            # 두 끝 다 벽에서 떨어져 있다 → 이 호는 여닫이문의 궤적이 아닐 수 있다
            # (미닫이문, 장식 호). **추측해서 그리지 않는다.**
            continue
        if h0 == h1:
            # 둘 다 벽에 똑같이 닿았다 → 어느 쪽이 닫힌 위치인지 못 가른다.
            #
            # 처음엔 여기서 그냥 건너뛰었다. 참고도면에서 호 85개 중 **3개**만 살아남았다.
            #   문을 3개만 찾으면 ADJ-001 이 "문이 없으니 위반 아님"으로 **진짜 위반을 숨긴다.**
            #   → 이럴 땐 **양쪽 다 그린다.** 하나는 벽 구멍을 막고, 다른 하나는 방 안으로
            #     뻗는 막다른 선이 된다(fill 이 돌아가므로 방을 쪼개지 않는다).
            #   막는 것이 목적이지 문짝을 그리는 것이 목적이 아니다.
            if h0 >= _MIN_WALL_HITS:
                out.append((c[0], c[1], p0[0], p0[1]))
                out.append((c[0], c[1], p1[0], p1[1]))
            continue

        closed = p0 if h0 > h1 else p1
        out.append((c[0], c[1], closed[0], closed[1]))

    # 호가 없는 문(자동문, 미닫이문)은 블록에서 잡는다.
    # **양 끝이 다 벽에 닿을 때만** 그린다. 문이 아닌 블록이 걸려도 여기서 걸러진다.
    for p0, p1 in iter_door_block_spans(doc, door_layers, block_name_re):
        gx0, gy0 = g(p0)
        gx1, gy1 = g(p1)
        if _wall_near(walls, gx0, gy0) < _MIN_WALL_HITS:
            continue
        if _wall_near(walls, gx1, gy1) < _MIN_WALL_HITS:
            continue
        out.append((p0[0], p0[1], p1[0], p1[1]))

    # 문짝 선 경로(opt-in). 스윙 호도 블록도 없이 문짝 선으로만 그린 도면(11_HACCP).
    #
    #   ★실측(11): 문짝 선 84개 중 54개가 **양끝 다 벽(문설주)에 닿는다** =
    #     문이 **닫힌 상태로, 개구부를 가로질러** 그려졌다. 그 선이 곧 개구부 스팬이다.
    #     18개는 한 끝만 벽(열린 문짝), 12개는 양끝 다 벽 아님(문짝 아님/stray).
    #
    #   그래서 iter_door_block_spans 와 **같은 기준**을 쓴다: 양끝이 다 벽에 닿는
    #   선만 개구부로 인정한다. 열린 문짝(한 끝만 벽)은 개구부 위치가 모호해
    #   추측하지 않는다(각도로 재구성하려다 회전/거울에 당한 전례가 있다).
    if leaf_mm:
        lo, hi = leaf_mm
        for p0, p1 in iter_door_leaf_lines(doc, door_layers, lo, hi):
            if _wall_near(walls, *g(p0)) < _MIN_WALL_HITS:
                continue
            if _wall_near(walls, *g(p1)) < _MIN_WALL_HITS:
                continue
            out.append((p0[0], p0[1], p1[0], p1[1]))
    return out
