# -*- coding: utf-8 -*-
"""방 경계 폴리곤 - 벽 기반 flood-fill. **구현 (2026-07-13).**

무엇을 하나
  벽 선분을 격자에 태운 뒤(rasterize), 방 라벨 좌표에서 **번져나가기(flood-fill)** 하여
  그 방이 차지하는 영역을 얻는다. 거기서 **면적**과 **정확한 인접**을 계산한다.

왜 필요한가 (이게 없으면 못 켜는 규칙들)
  - ADJ-001  : 인접이 지금 '최근접 k개' 근사라 오탐/누락이 난다
  - PRES-002 : 인접 실 쌍의 차압 비교
  - PRES-003 : 봉쇄실 ↔ **인접 복도** 비교 ← 복도가 진짜 옆에 있는지 알아야 한다
  - 장비 귀속: 지금 nearest(376/418) → contains 로 승격

전략 (기존 문서의 3전략 중 3번)
  1) 닫힌 폴리라인이 방 외곽 → **이 도면엔 없다**(크린판넬 = 얇은 벽 단면, 면적 ~0)
  2) XREF 원본의 방 폴리곤 → **없다**
  3) **벽 LINE 을 격자에 태우고 flood-fill** ← 이걸 구현한다

문(door)이 뚫려 있으면 옆방으로 새어나간다
  CAD 평면도는 문 자리에 벽이 끊겨 있다. 그대로 fill 하면 두 방이 하나로 합쳐진다.
  → `door_layers` 의 선분도 **장벽으로 함께 태운다**(문틀, 문짝 선, 스윙 호).
  → 그래도 남는 틈은 `close_gap_mm` 만큼 **모폴로지 닫기**로 메운다.
  두 값 모두 프로파일에서 온다. 하드코딩 금지.

한계(정직)
  - 격자 해상도(`cell_mm`)보다 얇은 틈은 못 막고, 그보다 좁은 통로는 막힌다. 트레이드오프다.
  - fill 이 도면 전체로 번지면(=벽이 안 닫힘) 그 방은 **버린다**(면적 상한 초과 → failed 로 기록).
    조용히 이상한 값을 넣는 것보다 "못 구했다"가 낫다.
  - 결과에 `cell_mm` 과 실패 사유를 남겨 신뢰도를 추적한다(boundary_method='floodfill').
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage


# 문 양옆에서 방을 찾을 때 훑는 거리(mm). 가까운 데부터.
# 한 거리만 찍으면 그 점이 벽 두께 안이거나 가구 위일 때 방을 못 읽는다.
_DOOR_PROBE_STEPS = (300, 500, 700, 1000, 1400, 1900, 2500)


@dataclass
class RoomRegion:
    room_no: str
    area_m2: float
    polygon: list[tuple[float, float]]
    mask_id: int = -1


@dataclass
class BoundaryResult:
    rooms: list[RoomRegion] = field(default_factory=list)
    # 벽을 맞댄 방 쌍 (구획, 차압 검사용)
    adjacency: list[tuple[str, str]] = field(default_factory=list)
    # **문으로 이어진** 방 쌍 (동선 검사용 - ADJ-001 이 써야 하는 것).
    #   조문은 "작업원 **동선**", "**연결된** 구역"을 말한다. 벽만 맞대고 문이 없으면
    #   사람이 오갈 수 없으니 동선 위반이 아니다. 문 데이터가 없는 도면에서는 비어 있다.
    door_adjacency: list[tuple[str, str]] = field(default_factory=list)
    # 문 검출률 = 문이 하나라도 닿은 방 / 전체 방.
    #   방에는 대개 문이 하나씩 있다. 이 값이 낮으면 **우리 문 검출이 실패한 것**이다.
    #   낮은데도 문 인접을 쓰면 ADJ-001 이 "문이 없으니 위반 아님"으로
    #   **진짜 위반을 숨긴다.** 불완전한 문 데이터는 없느니만 못하다.
    door_coverage: float = 0.0
    # 문 선분을 방 쌍으로 **못 이은** 사유별 개수. 목표는 전부 0 이다.
    #   숫자 하나(door_coverage)만 보면 왜 빠졌는지 모른 채 임계값만 만지게 된다.
    door_drop: "collections.Counter" = field(default_factory=lambda: __import__("collections").Counter())
    door_seg_count: int = 0
    cell_mm: float = 50.0
    failed: list[str] = field(default_factory=list)
    # 장벽으로 태우지 **못한** 기하 타입과 개수(벽/문 레이어 위에서).
    #   예전엔 이걸 안 세서 **조용히 사라졌다** - 기준 평면도에서 ELLIPSE 32, POLYLINE 22.
    #   벽을 구형 POLYLINE 으로 그리는 사무소가 오면 벽이 통째로 뭉개지는데
    #   로그 한 줄 안 남는다. 이 카운터가 유일한 단서다.
    unsupported_types: dict[str, int] = field(default_factory=dict)

    # 좌표 → 방번호. **경계 안에 들어가는지**로 붙인다.
    #   예전엔 '반경 안의 최근접 방'으로 붙였다. 그러면 72㎡ 충진실의 급기구가
    #   1.5㎡ 전실에 붙는다(실제로 NC 3㎡ 방에 1,697 CMH = 187회/hr 이 붙었다).
    #   방 경계를 이미 갖고 있는데 안 쓰고 있었다.
    _lab: object = None
    _minx: float = 0.0
    _miny: float = 0.0
    _by_lid: dict = field(default_factory=dict)

    def room_at(self, x: float, y: float) -> str | None:
        """이 좌표가 **어느 방 안**인가. 방 밖이면 None."""
        if self._lab is None:
            return None
        import numpy as _np
        lab = self._lab
        px = int((x - self._minx) / self.cell_mm)
        py = int((y - self._miny) / self.cell_mm)
        h, w = lab.shape
        if not (0 <= py < h and 0 <= px < w):
            return None
        return self._by_lid.get(int(lab[py, px]))


# 곡선을 선분으로 풀 때의 현(chord) 오차. 벽 두께(≈100mm)보다 훨씬 작으면 충분하다.
FLATTEN_MM = 20.0

# 우리가 **장벽으로 태울 수 있는** 기하 타입 전부.
_GEOM_TYPES = ("LINE", "LWPOLYLINE", "ARC", "POLYLINE", "CIRCLE", "SPLINE", "ELLIPSE")

# 기본 장벽 타입 - **실측으로 정했다. 짐작이 아니다.**
#
#   기준 평면도(f_1ae3a266, 방 라벨 111개)로 타입을 켜 가며 **방 경계 성공 수를 쟀다**:
#
#       LINE+LWPOLYLINE+ARC (기존)        경계 79/111
#       + POLYLINE                        경계 80/111   ← 한 방 늘었다
#       + POLYLINE+CIRCLE+SPLINE+ELLIPSE  경계 80/111   ← 더 켜도 변화 없다
#
#   → POLYLINE 은 **켠다.** 벽 레이어 위에 실제로 22개가 있었고(그동안 버려졌다),
#     켜니 방이 하나 늘고 아무것도 안 깨졌다. 구형 폴리라인(LWPOLYLINE 이전 표기)이라
#     벽을 이걸로 그리는 사무소가 오면 **벽이 통째로 사라진다.**
#
#   → CIRCLE, SPLINE, ELLIPSE 는 **끈다.** 이 도면에선 켜도 이득이 없다(80 그대로).
#     그리고 `wall_layers: ["*"]`(전 레이어) 프로파일에서 켜면 가구, 기호, 조경이
#     전부 장벽이 되어 **방이 잘게 쪼개진다.** 이득 없는 위험은 지지 않는다.
#
#   [주의]다른 사무소는 다를 수 있다. 프로파일 `boundaries.barrier_types` 로 덮어써라.
#     그리고 **켠 뒤 방 개수로 반드시 확인해라. 짐작으로 정하지 마라.**
#     못 태운 타입은 `BoundaryResult.unsupported_types` 에 세어 둔다 - 그게 유일한 단서다.
BARRIER_TYPES_DEFAULT = ("LINE", "LWPOLYLINE", "ARC", "POLYLINE")


def _seal_perimeter(walls, lab, cell, room_pts, neck_mm):
    """바깥 덩어리의 좁은 목(정문)을 막은 **새 라벨 격자**를 돌려준다.

    walls   : 벽 격자(1=벽). 원본은 안 건드린다.
    lab     : 봉인 전 라벨.
    room_pts: 방 라벨 격자좌표 (py, px) 목록.
    neck_mm : 이보다 좁은 목을 정문으로 보고 끊는다.

    방식: 가장 큰 자유 덩어리(바깥)를 커널 opening 해 좁은 목을 지운다.
    지워진 부분(neck) 중 **방 라벨이 든 목은 막지 않는다** - 그건 방이지 정문이 아니다.
    """
    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, int(lab.max()) + 1)) \
        if lab.max() > 0 else np.array([])
    if not sizes.size:
        return None
    outside = (lab == (int(np.argmax(sizes)) + 1))
    r = max(1, int(round(neck_mm / cell)))
    st = np.ones((2 * r + 1, 2 * r + 1), dtype=bool)
    opened = ndimage.binary_opening(outside, structure=st)
    neck = outside & ~opened
    if not neck.any():
        return None
    necklab, _ = ndimage.label(neck)
    h, w = walls.shape
    has_label = {int(necklab[py, px]) for py, px in room_pts
                 if 0 <= py < h and 0 <= px < w and necklab[py, px] > 0}
    seal = neck & ~np.isin(necklab, list(has_label)) if has_label else neck
    w2 = walls.copy()
    w2[seal] = 1
    lab2, _ = ndimage.label(w2 == 0)
    return lab2


def _iter_wall_segments(doc, layers: list[str], max_depth: int = 5,
                        skip_blocks: list[str] | None = None,
                        barrier_types: tuple[str, ...] = BARRIER_TYPES_DEFAULT,
                        unsupported: dict[str, int] | None = None):
    """벽/문 레이어에서 선분(2점)을 뽑는다. LINE, LWPOLYLINE, ARC(현으로 근사) 지원.

    **블록(INSERT) 안까지 재귀로 들어간다.**

    안 들어갔더니 기준 시설 3층이 37방 중 32방이 **하나의 41,227㎡ 덩어리**로 뭉쳤다.
    벽이 없어서가 아니라 **벽을 못 본 것**이었다 - 벽 선분이 블록 정의 안에 들어 있었다.
    (텍스트 쪽은 이미 재귀로 고쳤는데(dxftext) 벽은 안 고쳐 둔 채였다. 같은 함정을 두 번 밟았다.)

    레이어는 **실효 레이어**로 본다: 블록 안에서 레이어가 '0' 이면 INSERT 의 레이어를 상속한다.
    """
    from ezdxf.math import Matrix44

    want = {l.lower() for l in layers}
    # `wall_layers: ["*"]` = **레이어를 가리지 않고 선/호를 전부 장벽으로 태운다.**
    #
    #   참고도면에서 이게 유일한 방법이었다. 평면도 블록 안 엔티티가 **전부 레이어 '0'** 이라
    #   (블록이 INSERT 의 레이어를 상속) 레이어 이름으로 벽만 골라낼 수가 없다.
    #   레이어를 지정하면 벽 선분이 0개가 되고, 방 51개가 전부 실패한다.
    #
    #   대가: 가구, 치수선까지 장벽이 된다 → 방이 잘게 쪼개질 수 있다.
    #   참고도면에서는 문제되지 않았다(51/51). 안 되는 도면이 나오면 그때 걸러낸다.
    #   **어느 쪽이든 결과를 방 개수로 확인하고 쓴다. 짐작으로 정하지 않는다.**
    all_layers = "*" in want
    # `*하니컴패널` 처럼 **`*` 로 시작하고 뒤가 더 있는 항목은 접미사 매칭**이다. (opt-in)
    #
    #   08_의료기기_C 는 벽이 **층별 XREF** 블록 안에 있어 실효 레이어명이
    #   'A-지상2층 평면도$0$하니컴패널' 처럼 층 접두가 붙는다. 층마다 이름이 달라
    #   벽 하나를 잡으려면 4~6개 변형을 다 나열해야 한다. 새 층 블록이 생기면 또 샌다.
    #   접미사('*하니컴패널') 하나로 층 전체를 잡는다. 07_B 도 같은 XREF 구조다.
    #   기존 프로파일은 `*` 로 시작하는 항목이 (전체를 뜻하는) 단독 `*` 뿐이라 무영향.
    suffixes = tuple(w[1:] for w in want if len(w) > 1 and w.startswith("*"))
    # 단독 `*` 는 위 all_layers 로 이미 처리했으니 접미사 목록에선 뺀다.
    want = {w for w in want if not (w.startswith("*"))}
    # 프로파일 문법 불일치를 흡수한다(정규식, 부분문자열 둘 다 받는다).
    from ..ingest.blockwalk import block_skipper
    skip = block_skipper(skip_blocks)
    barrier_types = tuple(barrier_types)
    if unsupported is None:
        unsupported = {}

    def emit(e, mat, lay):
        if not all_layers:
            ll = lay.lower()
            if ll not in want and not (suffixes and ll.endswith(suffixes)):
                return
        t = e.dxftype()
        if t not in barrier_types:
            # **조용히 버리지 않는다.** 무엇을 못 다뤘는지 세어서 호출자에게 알린다.
            #   이 카운터가 없어서 기준 평면도에서 88,356 개가 사라지는 걸 아무도 몰랐다.
            if t in _GEOM_TYPES:
                unsupported[t] = unsupported.get(t, 0) + 1
            return

        def tp(x, y):
            if mat is None:
                return (x, y)
            p = mat.transform((x, y, 0.0))
            return (p.x, p.y)

        if t == "LINE":
            a = tp(e.dxf.start.x, e.dxf.start.y)
            b = tp(e.dxf.end.x, e.dxf.end.y)
            yield (a[0], a[1], b[0], b[1])
        elif t == "LWPOLYLINE":
            pts = [tp(p[0], p[1]) for p in e.get_points()]
            if e.closed and len(pts) > 2:
                pts.append(pts[0])
            for i in range(len(pts) - 1):
                yield (pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
        elif t == "ARC":
            # 문 스윙 호 등: 현(chord) 여러 개로 근사하면 장벽 역할을 한다
            c, r = e.dxf.center, e.dxf.radius
            a0, a1 = math.radians(e.dxf.start_angle), math.radians(e.dxf.end_angle)
            if a1 < a0:
                a1 += 2 * math.pi
            n = max(2, int((a1 - a0) / 0.35) + 1)
            prev = None
            for i in range(n + 1):
                a = a0 + (a1 - a0) * i / n
                p = tp(c.x + r * math.cos(a), c.y + r * math.sin(a))
                if prev:
                    yield (prev[0], prev[1], p[0], p[1])
                prev = p
        # ── 아래 4종은 **예전에 조용히 버려졌다** ────────────────────
        #
        # 처음엔 "기준 평면도에서 88,356 개가 버려진다"고 썼다. **부풀린 숫자였다.**
        #   그건 문서 **전체**의 개수다(SPLINE 51,883, CIRCLE 27,954 …).
        #   대부분 가구, 조경, 표제란이라 **레이어 필터에서 이미 걸러진다.**
        #
        #   실제로 재 보니 **벽/문 레이어 위**에서 버려지던 건 이만큼이다:
        #       ELLIPSE 32, POLYLINE 22   (기준 평면도, 총 54개)
        #
        #   작지만 **진짜 손실**이다. 그리고 이 도면이 마침 그럴 뿐이다 -
        #   벽을 구형 POLYLINE 으로 그리는 사무소가 오면 **벽이 통째로 사라진다.**
        #   (POLYLINE 은 LWPOLYLINE 이전 표기다. 오래된 CAD 가 만든 블록은 아직도 쓴다)
        #
        # [주의]그렇다고 다 켜면 안 된다. `wall_layers: ["*"]`(참고도면) 이면
        #   **전 레이어가 장벽이 된다** - 원, 스플라인은 벽이 아니라 가구, 기호다.
        #   → `barrier_types` 로 타입별로 켜고 끈다. 기본값은 실측으로 정했다.
        elif t == "POLYLINE":
            try:
                pts = [tp(v.dxf.location.x, v.dxf.location.y) for v in e.vertices]
            except AttributeError:
                return
            if getattr(e, "is_closed", False) and len(pts) > 2:
                pts.append(pts[0])
            for i in range(len(pts) - 1):
                yield (pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
        elif t in ("CIRCLE", "SPLINE", "ELLIPSE"):
            # ezdxf 가 곡선을 선분열로 풀어 준다(현 오차 FLATTEN_MM).
            try:
                pts = [tp(p.x, p.y) for p in e.flattening(FLATTEN_MM)]
            except (AttributeError, ValueError, ZeroDivisionError):
                return                       # 퇴화 도형(반지름 0 등) - 벽이 아니다
            for i in range(len(pts) - 1):
                yield (pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])

    def walk(container, mat: "Matrix44 | None", parent_layer: str | None, depth: int):
        for e in container:
            try:
                lay = e.dxf.layer
            except AttributeError:
                continue
            if lay == "0" and parent_layer:
                lay = parent_layer

            if e.dxftype() == "INSERT":
                if depth >= max_depth:
                    continue
                if skip(e.dxf.name):
                    continue
                blk = doc.blocks.get(e.dxf.name)
                if blk is None:
                    continue
                m = e.matrix44()
                if mat is not None:
                    m = m @ mat
                yield from walk(blk, m, lay, depth + 1)
                continue

            yield from emit(e, mat, lay)

    yield from walk(doc.modelspace(), None, None, 0)


def _draw_line(grid: np.ndarray, x0: int, y0: int, x1: int, y1: int) -> None:
    """Bresenham. 격자에 벽을 1 로 찍는다."""
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    h, w = grid.shape
    while True:
        if 0 <= y0 < h and 0 <= x0 < w:
            grid[y0, x0] = 1
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy


def _contour(mask: np.ndarray, minx: float, miny: float, cell: float,
             max_pts: int = 200) -> list[tuple[float, float]]:
    """영역의 외곽을 성기게 뽑는다(리포트 표시, 눈 검증용).

    정밀 폴리곤이 목표가 아니다 - 규칙이 쓰는 건 **면적과 인접**이다.
    외곽 픽셀을 무게중심 기준 각도순으로 정렬해 단순 다각형을 만든다.
    (오목한 방은 형태가 다소 뭉개진다. 면적은 마스크에서 직접 세므로 영향 없다.)
    """
    edge = mask & ~ndimage.binary_erosion(mask)
    ys, xs = np.nonzero(edge)
    if len(xs) == 0:
        return []
    cx, cy = xs.mean(), ys.mean()
    order = np.argsort(np.arctan2(ys - cy, xs - cx))
    xs, ys = xs[order], ys[order]
    if len(xs) > max_pts:
        idx = np.linspace(0, len(xs) - 1, max_pts).astype(int)
        xs, ys = xs[idx], ys[idx]
    return [(round(minx + float(x) * cell, 1), round(miny + float(y) * cell, 1))
            for x, y in zip(xs, ys)]


def _seed(lab: np.ndarray, cx: int, cy: int, w: int, h: int,
          cell_m2: float, min_area: float, max_area: float, radius: int) -> int:
    """라벨이 가리키는 자유 덩어리의 id 를 찾는다.

    전략(순서가 중요하다)
      1) **라벨 점이 그대로 얹힌 덩어리**가 조건(min~max)을 만족하면 그것이 정답이다.
      2) 아니면(장비선 안에 갇혔거나 벽 위에 얹혔으면) 주변을 훑되
         **가장 가까운** 유효 덩어리를 고른다.

    '가장 큰 덩어리'를 고르게 했더니 **옆방을 훔쳐왔다**(F2I05 가 F2I06 의 면적을 가져감).
      크기가 아니라 **거리**가 기준이어야 한다. 시행착오로 배웠다.
    """
    def valid(lid: int) -> bool:
        if lid == 0:
            return False
        a = float((lab == lid).sum()) * cell_m2
        return min_area <= a <= max_area

    # 1) 라벨 점 그대로
    if 0 <= cy < h and 0 <= cx < w:
        lid0 = int(lab[cy, cx])
        if valid(lid0):
            return lid0

    # 2) 가까운 순으로 확장 탐색
    r = max(1, radius)
    for d in range(1, r + 1):
        cands: list[tuple[float, int]] = []
        for dy in range(-d, d + 1):
            for dx in range(-d, d + 1):
                if max(abs(dy), abs(dx)) != d:       # 링(ring)만 본다
                    continue
                yy, xx = cy + dy, cx + dx
                if not (0 <= yy < h and 0 <= xx < w):
                    continue
                lid = int(lab[yy, xx])
                if valid(lid):
                    cands.append((float(dy * dy + dx * dx), lid))
        if cands:
            cands.sort()
            return cands[0][1]
    return 0


def build(doc, rooms: list[dict], profile: dict) -> BoundaryResult:
    """벽 + 방 라벨 좌표 → 방별 영역, 면적, 인접.

    rooms: [{"room_no": "3117", "plan_x": .., "plan_y": ..}, ...]
    profile["boundaries"]:
        wall_layers   : 벽 레이어 (필수)
        door_layers   : 문 레이어 (선택. 장벽으로 함께 태운다)
        cell_mm       : 격자 한 칸 (기본 50)
        close_gap_mm  : 남은 틈을 메울 폭 (기본 150)
        max_area_m2   : 초과하면 '벽이 안 닫힘'으로 보고 버린다 (기본 2000)
        min_area_m2   : 미만이면 라벨이 벽에 박힌 것 (기본 1)
    """
    cfg = profile.get("boundaries") or {}
    wall_layers = cfg.get("wall_layers")
    if not wall_layers:
        return BoundaryResult(failed=["profile.boundaries.wall_layers 미설정"])

    door_layers = cfg.get("door_layers") or []
    cell = float(cfg.get("cell_mm", 50))
    close_gap = float(cfg.get("close_gap_mm", 150))
    max_area = float(cfg.get("max_area_m2", 2000))
    min_area = float(cfg.get("min_area_m2", 1))

    # 프로파일이 장벽 타입을 덮어쓸 수 있다(사무소마다 벽을 그리는 타입이 다르다).
    bt = tuple(cfg.get("barrier_types") or BARRIER_TYPES_DEFAULT)
    unsupported: dict[str, int] = {}
    segs = list(_iter_wall_segments(doc, list(wall_layers),
                                    skip_blocks=cfg.get("skip_blocks"),
                                    barrier_types=bt, unsupported=unsupported))

    # 문 레이어는 **길이 상한을 걸어서** 태운다 (2026-07-24).
    #
    # 문 레이어에 문만 있는 게 아니다. 주사제 도면의 `CENTER` 는 문 스윙 호를 268개
    # 갖고 있어서 문 레이어에 넣었는데, **중심선도 890개** 들어 있었다.
    # 그 중심선의 길이 중앙값이 **94.5m**, 최대 126m 다.
    #
    # 그걸 장벽으로 태우니 건물이 격자로 썰렸다. 복도가 28㎡ 로 조각나고
    # 거기 붙은 문 27개가 '한쪽이 방이 아님' 으로 버려졌다.
    # 방 개수는 232 -> 256 으로 늘어서 **좋아진 것처럼 보였다.**
    #
    # **문 장벽이 94m 일 수는 없다.** 문은 넓어야 3m 다.
    door_max = float(cfg.get("door_barrier_max_mm", 5000))
    for sg in _iter_wall_segments(doc, list(door_layers),
                                  skip_blocks=cfg.get("skip_blocks"),
                                  barrier_types=bt, unsupported=unsupported):
        if math.hypot(sg[2] - sg[0], sg[3] - sg[1]) <= door_max:
            segs.append(sg)
    pts = [(r["plan_x"], r["plan_y"]) for r in rooms
           if r.get("plan_x") is not None and r.get("plan_y") is not None]

    # ★sheet.bbox 를 여기에도 적용한다 (2026-07-24)
    #
    # 한 파일에 평면도가 여러 벌이면 격자가 도면 전체를 덮는다. 주사제 도면에서
    # 612m x 295m 짜리 격자가 깔렸고 벌 다섯 개의 벽이 한 판에 섞였다.
    # 결과는 **경계 0건**이었다. 방이 하나의 거대 덩어리로 뭉쳐 면적 상한에 걸려
    # 전부 버려진 것이다.
    #
    # 라벨만 걸러선 소용없다. 라벨은 상자 안이어도 **벽은 바깥에서 계속 들어온다.**
    # 추출기마다 따로 거르지 말고 **같은 거르개를 쓰라**는 교훈을 여기서 또 배웠다.
    from ..ingest.sheet_split import in_bbox
    keep = in_bbox(profile)
    if (profile.get("sheet") or {}).get("bbox"):
        # **양 끝이 다 상자 안**인 선분만 남긴다.
        #
        # 처음엔 '한쪽만 걸쳐도 살린다'로 했다. 상자 경계를 걸친 벽을 버리면 구멍이
        # 생길까 봐서였다. 그런데 상자를 건물보다 넉넉히 잡으면 **진짜 벽은 상자를
        # 가로지르지 않는다.** 가로지르는 것은 다른 벌에서 뻗어 온 선, 치수선, 지시선이다.
        #
        # 그걸 살려 뒀더니 남의 선분이 **복도를 가로질러 잘랐다.**
        # 200㎡ 넘는 방(복도) 2개가 0개가 되고, 거기 붙은 문 27개가
        # '한쪽이 방이 아님'으로 버려졌다(탈의실2, 갱의실2, 방풍실2 ...).
        # 방 개수만 보면 232 -> 256 으로 좋아진 것처럼 보였다. **문을 같이 안 봤으면 놓쳤다.**
        segs = [s for s in segs if keep(s[0], s[1]) and keep(s[2], s[3])]
        pts = [p for p in pts if keep(p[0], p[1])]
    if not segs or not pts:
        return BoundaryResult(cell_mm=cell,
                              unsupported_types=unsupported,
                              failed=["벽 선분 없음" if not segs else "방 라벨 좌표 없음"])

    box = (profile.get("sheet") or {}).get("bbox")
    if box:
        # ★상자를 정했으면 **격자도 상자에 맞춘다** (2026-07-24)
        #
        # 상자에 한쪽 끝만 걸친 벽 선분을 살려 두면 격자가 그만큼 커진다.
        # 주사제 도면에서 상자는 286m x 78m 인데 격자가 **411m x 81m** 로 잡혔다.
        # 늘어난 125m 는 벽이 거의 없는 빈 땅이고, 상자 가장자리에 닿는 방은
        # 전부 그리로 새어 나간다. 실제로 자유공간의 70%(23,324㎡)가 한 덩어리였다.
        #
        # 상자 밖은 **다른 시트 사본**이지 실제 건물 공간이 아니다.
        # 그러니 테두리를 막는 것이 맞다 - 없는 벽을 지어내는 것이 아니라
        # "여기부터는 이 도면이 아니다"를 표시하는 것이다.
        bx0, by0, bx1, by1 = (float(v) for v in box)
        pad = cell * 4
        minx, miny = bx0 - pad, by0 - pad
        w = int((bx1 + pad - minx) / cell) + 1
        h = int((by1 + pad - miny) / cell) + 1
    else:
        xs = [s[0] for s in segs] + [s[2] for s in segs] + [p[0] for p in pts]
        ys = [s[1] for s in segs] + [s[3] for s in segs] + [p[1] for p in pts]
        pad = cell * 4
        minx, miny = min(xs) - pad, min(ys) - pad
        w = int((max(xs) + pad - minx) / cell) + 1
        h = int((max(ys) + pad - miny) / cell) + 1
    if w * h > 80_000_000:           # 안전장치: 격자가 너무 크면 해상도를 낮추라고 알린다
        return BoundaryResult(cell_mm=cell,
                              failed=[f"격자 과대({w}x{h}). cell_mm 을 키우세요"])

    def gx(x: float) -> int: return int((x - minx) / cell)
    def gy(y: float) -> int: return int((y - miny) / cell)

    walls = np.zeros((h, w), dtype=np.uint8)
    if box:
        # 테두리를 벽으로 막는다. 상자 밖으로 새는 길을 끊는다.
        walls[0, :] = 1
        walls[-1, :] = 1
        walls[:, 0] = 1
        walls[:, -1] = 1
    for x0, y0, x1, y1 in segs:
        _draw_line(walls, gx(x0), gy(y0), gx(x1), gy(y1))

    # ── 문 구멍 막기 ────────────────────────────────────────────
    # CAD 평면도는 **문 자리에 벽을 그리지 않는다.** 그대로 두면 fill 이 그 구멍으로
    # 옆방, 복도까지 줄줄 새어나가 여러 방이 하나의 거대한 덩어리가 된다
    # (기준 시설에서 96방 중 45방만 잡혔다. 3F 는 38 중 9).
    #
    # 문 블록의 **호(문이 열리는 궤적)** 에서 경첩과 '닫힌 위치'를 구해 선을 긋는다.
    # 어느 끝이 닫힌 위치인지는 **방금 만든 벽 격자에게 물어본다** - 닫힌 문의 끝은
    # 반대쪽 문설주(벽)에 닿고, 열린 문의 끝은 방 한가운데 떠 있다.
    # 각도로 추측하지 않는다(회전, 거울반사에 또 당한다. 차압 화살표에서 겪었다).
    door_segs: list[tuple[float, float, float, float]] = []
    if door_layers and cfg.get("seal_doors", True):
        from .door_barriers import door_barriers
        _leaf = cfg.get("door_leaf_mm")
        door_segs = door_barriers(doc, list(door_layers), walls, minx, miny, cell,
                                  cfg.get("door_block_regex"),
                                  leaf_mm=tuple(_leaf) if _leaf else None)
        for x0, y0, x1, y1 in door_segs:
            _draw_line(walls, gx(x0), gy(y0), gx(x1), gy(y1))

    # 남은 틈 메우기(문 자리 등). 닫기(closing)=팽창 후 침식 → 얇은 틈만 메운다.
    k = max(1, int(round(close_gap / cell)))
    if k > 1:
        st = np.ones((k, k), dtype=bool)
        walls = ndimage.binary_closing(walls.astype(bool), structure=st).astype(np.uint8)

    lab, _n = ndimage.label(walls == 0)      # 벽으로 나뉜 자유공간 덩어리
    cell_m2 = (cell / 1000.0) ** 2

    # ── 외곽선 봉인 (opt-in: seal_perimeter) ────────────────────────
    # 방풍실(건물 정문 전실)은 설계상 바깥으로 열려 있다. 그래서 로비, 화장실이
    # 정문을 거쳐 바깥과 이어져 하나의 거대 덩어리(26,204㎡)가 되고 전부 실패한다.
    #
    # 바깥 덩어리를 **정문 폭보다 큰 커널로 opening** 해 좁은 정문 목을 끊는다.
    # 그러면 내부 오픈 홀이 바깥과 분리돼 유한 면적이 된다(로비 26,204 -> 81㎡).
    # 없는 벽을 지어내는 게 아니라 '건물 밖으로 나가는 좁은 목'을 막는 것이다.
    #
    # **단조 보장**: 봉인은 방을 추가만 하고 절대 잃지 않는다(아래 판정 루프에서
    # 봉인 전/후 중 유효한 쪽을 쓴다). opening 이 E/V 샤프트 같은 좁은 방을
    # 침식해도, 그 방은 봉인 전 격자에서 살아남으므로 결과가 나빠지지 않는다.
    #
    # **기본은 꺼짐.** 다른 시설, 기준 시설에 영향이 없다. 오픈 홀이 문제인
    # 시설에서만 프로파일에 seal_perimeter: true 로 켠다.
    lab_sealed = None
    if cfg.get("seal_perimeter"):
        room_pts = [(gy(r["plan_y"]), gx(r["plan_x"])) for r in rooms
                    if r.get("plan_x") is not None
                    and 0 <= gx(r["plan_x"]) < w and 0 <= gy(r["plan_y"]) < h]
        lab_sealed = _seal_perimeter(
            walls, lab, cell, room_pts,
            float(cfg.get("seal_neck_mm", 1500)))

    # 버려진 기하 타입을 **성공 경로에도** 실어 보낸다.
    #   처음엔 실패 경로(벽 0개)에만 배선해서, 정상 실행에선 계속 0 으로 보였다 -
    #   벽 레이어 위에 실제로 54개(ELLIPSE 32, POLYLINE 22)가 버려지고 있는데도.
    #   **경고를 만들어 놓고 정작 그 경고가 안 뜨는 경로에 뒀다.** 측정하다 잡았다.
    res = BoundaryResult(cell_mm=cell, unsupported_types=unsupported)
    owner: dict[int, str] = {}

    # 각 자유공간 덩어리에 **방 라벨이 몇 개** 들어 있나 미리 센다.
    #
    #   면적이 max_area 를 넘어도, 라벨이 **하나뿐**이면 그건 벽이 닫힌 **진짜 큰 방**이다
    #   (원자재 보관소 865㎡, 공조실 785㎡, 대표이사실 222평=734㎡ 등 실측 6건).
    #   라벨이 **여럿**이면 여러 방이 뭉친 것(벽이 안 닫힘)이다.
    #
    #   단, **바깥 덩어리**(건물 밖으로 샌 것)는 라벨이 하나만 걸쳐 있어도 누수다.
    #   바깥 덩어리는 늘 압도적으로 크므로(실측 12,464㎡) 그 크기로 가른다.
    lbl_count: dict[int, int] = {}
    for _r in rooms:
        if not _r.get("room_no") or _r.get("plan_x") is None:
            continue
        _cx, _cy = gx(_r["plan_x"]), gy(_r["plan_y"])
        if 0 <= _cx < w and 0 <= _cy < h:
            _lid = int(lab[_cy, _cx])
            if _lid:
                lbl_count[_lid] = lbl_count.get(_lid, 0) + 1
    # 바깥 덩어리 = 자유공간 중 가장 큰 것. 라벨 1개 예외를 여기엔 적용하지 않는다.
    _sizes = ndimage.sum(np.ones_like(lab), lab, range(1, int(lab.max()) + 1)) \
        if lab.max() > 0 else np.array([])
    _outside = (int(np.argmax(_sizes)) + 1) if _sizes.size else -1
    # '진짜 큰 방' 으로 인정할 상한(㎡). 이보다 크면 라벨이 하나여도 누수로 본다.
    big_room_cap = float(cfg.get("big_room_max_m2", 1500))

    for r in rooms:
        no = r.get("room_no")
        if not no or r.get("plan_x") is None:
            continue
        cx, cy = gx(r["plan_x"]), gy(r["plan_y"])
        if not (0 <= cx < w and 0 <= cy < h):
            res.failed.append(f"{no}: 라벨이 도면 밖")
            continue

        # '벽이 안 닫힘'은 **먼저** 진단한다.
        #   _seed 는 범위 밖 덩어리를 걸러내므로, 그냥 맡기면 "못 찾음"으로 뭉개진다.
        #   사유가 정확해야 사람이 도면을 고칠 수 있다(시험이 이 퇴행을 잡았다).
        raw = int(lab[cy, cx])
        if raw and float((lab == raw).sum()) * cell_m2 > max_area:
            a = float((lab == raw).sum()) * cell_m2
            # 라벨이 하나뿐이고, 바깥 덩어리가 아니고, '진짜 큰 방' 상한 안이면
            # **벽이 닫힌 큰 방**으로 인정한다. 여러 방이 뭉친 게 아니다.
            if (lbl_count.get(raw, 0) == 1 and raw != _outside and a <= big_room_cap):
                # 벽이 닫힌 진짜 큰 방. _seed, 아래 max_area 재검사를 건너뛰고 바로 등록한다.
                if raw in owner:
                    res.failed.append(f"{no}: {owner[raw]} 와 같은 공간으로 판정됨")
                    continue
                owner[raw] = no
                res.rooms.append(RoomRegion(
                    room_no=no, area_m2=round(a, 2),
                    polygon=_contour(lab == raw, minx, miny, cell), mask_id=raw))
                continue
            why = ("여러 방이 뭉침" if lbl_count.get(raw, 0) > 1
                   else "건물 바깥과 통함" if raw == _outside
                   else f"단일 방치고 과대(>{big_room_cap:.0f}㎡)")
            res.failed.append(
                f"{no}: 벽이 안 닫힘(면적 {a:.0f}㎡ > {max_area:.0f}, {why})")
            continue

        # 라벨 점이 '갇혀' 있을 수 있다. 실제 도면에서 겪은 두 경우:
        #   ① 라벨이 장비 외곽선(SOB 벤치, 오토클레이브) 안에 찍혀 작은 조각에 갇힘
        #   ② 라벨 점이 벽 픽셀 위에 정확히 얹힘
        # → 라벨 주변을 가까운 순으로 훑어 유효한 자유 덩어리를 찾는다.
        lid = _seed(lab, cx, cy, w, h, cell_m2, min_area, max_area,
                    int(cfg.get("seed_search_mm", 2500) / cell))
        if lid == 0:
            res.failed.append(f"{no}: 자유공간을 못 찾음(라벨이 벽/장비에 갇힘)")
            continue

        mask = lab == lid
        area = float(mask.sum()) * cell_m2
        if area > max_area:
            res.failed.append(f"{no}: 벽이 안 닫힘(면적 {area:.0f}㎡ > {max_area:.0f})")
            continue
        if area < min_area:
            res.failed.append(f"{no}: 면적 과소({area:.2f}㎡)")
            continue

        if lid in owner:
            # 두 방 라벨이 같은 덩어리 = 그 사이에 벽이 없다(또는 라벨 중복). 조용히 넘기지 않는다.
            res.failed.append(f"{no}: {owner[lid]} 와 같은 공간으로 판정됨(벽 누락 의심)")
            continue
        owner[lid] = no

        res.rooms.append(RoomRegion(room_no=no, area_m2=round(area, 2),
                                    polygon=_contour(mask, minx, miny, cell),
                                    mask_id=lid))

    # ── 외곽선 봉인 사후 패스 (단조: 실패한 방만 본다. 통과한 방은 안 건드린다) ──
    #
    # 위 판정은 **봉인 안 한 격자**(lab)로 했다. 통과한 방은 그대로 둔다 - 회귀 0.
    # 실패한 방(로비, 화장실처럼 바깥과 통한 것)만 **봉인 격자**(lab_sealed)로 다시
    # 본다. 봉인 격자에서 닫히면 rooms 로 옮긴다. 봉인이 침식한 E/V 샤프트는 이미
    # 위에서 통과했으므로 여기서 손대지 않는다 -> 방을 잃을 수 없다.
    if lab_sealed is not None and res.failed:
        s_sizes = ndimage.sum(np.ones_like(lab_sealed), lab_sealed,
                              range(1, int(lab_sealed.max()) + 1)) \
            if lab_sealed.max() > 0 else np.array([])
        s_out = (int(np.argmax(s_sizes)) + 1) if s_sizes.size else -1
        s_lblc: dict[int, int] = {}
        for r in rooms:
            if r.get("plan_x") is None:
                continue
            cx, cy = gx(r["plan_x"]), gy(r["plan_y"])
            if 0 <= cx < w and 0 <= cy < h:
                sl = int(lab_sealed[cy, cx])
                if sl:
                    s_lblc[sl] = s_lblc.get(sl, 0) + 1
        # s_owner 는 **봉인격자 sid** 기준으로 새로 센다. 기존 통과 방의 mask_id 는
        # 원본 lab 기준이라 봉인격자 sid 와 섞으면 안 된다(로비를 못 살린 버그였다).
        s_owner: dict[int, str] = {}
        by_no = {r.get("room_no"): r for r in rooms if r.get("room_no")}
        still_failed: list[str] = []
        for f in res.failed:
            no = f.split(":")[0]
            r = by_no.get(no)
            if r is None or r.get("plan_x") is None:
                still_failed.append(f)
                continue
            cx, cy = gx(r["plan_x"]), gy(r["plan_y"])
            sid = int(lab_sealed[cy, cx]) if 0 <= cx < w and 0 <= cy < h else 0
            if not sid or sid == s_out or sid in s_owner:
                still_failed.append(f)
                continue
            a = float((lab_sealed == sid).sum()) * cell_m2
            # 봉인 뒤에도 여러 방이 뭉쳤거나(라벨>1) 과대하면 인정하지 않는다.
            if a < min_area or a > big_room_cap or s_lblc.get(sid, 0) != 1:
                still_failed.append(f)
                continue
            s_owner[sid] = no
            # ★mask_id 를 **음수**로 준다. 인접은 원본 lab(봉인 안 함)으로 계산하므로,
            #   봉인 격자의 sid 를 그대로 두면 원본 lab 의 엉뚱한 덩어리와 겹쳐 인접이
            #   틀어진다. 음수면 `lab == mask_id` 가 늘 비어 인접에서 안전하게 빠진다.
            #   면적, 폴리곤은 정확하다(완결성에 필요한 건 그것). 봉인으로 살린 방은
            #   대부분 비-GMP 후생실이라 인접이 덜 중요하다.
            res.rooms.append(RoomRegion(
                room_no=no, area_m2=round(a, 2),
                polygon=_contour(lab_sealed == sid, minx, miny, cell), mask_id=-sid))
        res.failed = still_failed

    # ── 인접: 각 방 영역을 **벽 두께만큼** 팽창시켜 다른 방과 닿는지 본다 ──
    # `close_gap` 과 **분리된 파라미터**여야 한다.
    #   틈 메우기(close_gap)는 작아야 좋다 - 크면 **작은 방(전실 2~4㎡)을 통째로 삼킨다**
    #   (900mm 로 뒀더니 무균 전실, 갱의실 6개가 벽에 먹혀 사라졌다).
    #   반면 인접 판정은 **벽 두께를 건너뛸 만큼** 커야 한다. 두 요구가 정반대다.
    #   같은 값에 묶어 뒀더니 close_gap=200 에서 방 51개를 다 찾고도 인접이 9쌍뿐이었다.
    # `adj_gap_mm` = **건너뛸 벽 두께(반경)**. 구조요소 크기가 아니다.
    #   (처음엔 크기로 썼다가 실제 반경이 절반이라 헷갈렸다 - 시험이 잡았다.)
    adj_gap = float(cfg.get("adj_gap_mm", max(close_gap, 300.0)))
    r = max(1, int(round(adj_gap / cell)))
    st = np.ones((2 * r + 1, 2 * r + 1), dtype=bool)

    # ★인접 계산은 **각 방의 바운딩박스 안에서만** 한다 (2026-07-25 성능 수정).
    #
    # 예전엔 방마다 전체 격자 크기의 불린 배열(own)을 만들고, 방쌍 234²=27,378 개마다
    # 전체 격자 AND 연산을 했다. 상자를 20m 넓히니 격자가 1,070만 칸이 되어
    # **build 하나가 3분+** 걸렸다. 실무에서 시설 하나 적재에 10분이면 못 쓴다.
    #
    # 방은 격자의 일부만 차지한다. 각 방의 바운딩박스(+팽창 반경)만 잘라서 계산하면
    # 결과는 똑같고 수십 배 빠르다. 두 방의 박스가 안 겹치면 인접일 수 없으니 건너뛴다.
    # 방마다 (오프셋, 팽창 마스크, 원본 마스크) 를 바운딩박스 크기로만 잘라 둔다.
    slices: dict = {}
    for rr in res.rooms:
        ys, xs = np.where(lab == rr.mask_id)
        if len(ys) == 0:
            continue
        yy0, yy1 = max(0, ys.min() - r), min(lab.shape[0], ys.max() + 1 + r)
        xx0, xx1 = max(0, xs.min() - r), min(lab.shape[1], xs.max() + 1 + r)
        sub = (lab[yy0:yy1, xx0:xx1] == rr.mask_id)
        slices[rr.room_no] = (yy0, xx0, yy1, xx1,
                              ndimage.binary_dilation(sub, structure=st), sub)

    def _overlap_and(A, B):
        """두 방의 (팽창 A) 와 (원본 B) 가 겹영역에서 닿는가."""
        ay0, ax0, ay1, ax1, adil, _asub = A
        by0, bx0, by1, bx1, _bdil, bsub = B
        oy0, ox0, oy1, ox1 = max(ay0, by0), max(ax0, bx0), min(ay1, by1), min(ax1, bx1)
        if oy0 >= oy1 or ox0 >= ox1:
            return False
        a_d = adil[oy0 - ay0:oy1 - ay0, ox0 - ax0:ox1 - ax0]
        b_s = bsub[oy0 - by0:oy1 - by0, ox0 - bx0:ox1 - bx0]
        return bool((a_d & b_s).any())

    names = list(slices)
    for i in range(len(names)):
        A = slices[names[i]]
        for j in range(i + 1, len(names)):
            B = slices[names[j]]
            # 박스가 안 겹치면 인접일 수 없다. 싸게 먼저 거른다.
            if A[2] <= B[0] or B[2] <= A[0] or A[3] <= B[1] or B[3] <= A[1]:
                continue
            if _overlap_and(A, B) or _overlap_and(B, A):
                res.adjacency.append((names[i], names[j]))

    # ── 문으로 이어진 인접 (동선) ───────────────────────────────
    # 위의 `adjacency` 는 **벽을 맞댄** 방이다. 그런데 조문이 말하는 건 그게 아니다.
    #
    #   고시 별표1 제4호 타목: "작업원 **동선**은 D→C→B 로 점진적"
    #   고시 별표17 제3.3호 라목: "청정도에 따른 타당한 순서로 **연결된** 구역에 배치"
    #
    #   둘 다 **사람, 물건이 오가는 길**을 말한다. 벽만 맞대고 문이 없으면 오갈 수 없다.
    #   벽 맞댐으로 ADJ-001 을 판정하면 **지나갈 수도 없는 두 방**을 '등급 급변'이라 우긴다.
    #
    #   → 문 장벽의 **양옆**을 찍어 두 방을 읽는다. 그것이 동선 인접이다.
    #   문 데이터가 없는 도면(참고도면)에서는 비어 있다 → 규칙이 벽 인접으로 폴백한다.
    if door_segs:
        seen_d: set[tuple[str, str]] = set()
        by_lid = {rr.mask_id: rr.room_no for rr in res.rooms}
        for x0, y0, x1, y1 in door_segs:
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy)
            if L < 1:
                continue
            nx, ny = -dy / L, dx / L                 # 문틀에 **수직**인 방향
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2    # 문 한가운데
            # 한 점만 찍으면 안 된다 - 그 점이 벽 두께 안이거나 가구 위면 방을 못 읽는다.
            #   실제로 참고도면에서 호 85개 중 **4쌍**만 건졌다(검출률 14%).
            #   → 수직 방향으로 **여러 거리를 훑어** 처음 만나는 방을 쓴다.
            side: list[str] = []
            for s in (+1, -1):
                for step in _DOOR_PROBE_STEPS:
                    r_ = max(1, int(round(step / cell)))
                    px = gx(mx) + int(round(nx * r_ * s))
                    py = gy(my) + int(round(ny * r_ * s))
                    if not (0 <= py < h and 0 <= px < w):
                        continue
                    no = by_lid.get(int(lab[py, px]))
                    if no:
                        side.append(no)
                        break
            if len(side) == 2 and side[0] != side[1]:
                key = tuple(sorted(side))
                if key not in seen_d:
                    seen_d.add(key)
                    res.door_adjacency.append(key)   # type: ignore[arg-type]
            else:
                # **왜 못 이었는지 세어 둔다.** 안 세면 "문 검출률 86%" 라는 숫자만
                # 남고 나머지 14% 가 왜 빠졌는지 영영 모른다. 목표는 100% 다.
                #   0쪽   양옆 모두 방이 아니다(도면 바깥, 또는 경계 실패 덩어리)
                #   1쪽   한쪽만 방이다. **경계를 못 구한 방에 붙은 문이 여기 걸린다**
                #   같은방 양옆이 같은 방으로 읽혔다(문이 방 안에 있거나 탐침이 벽을 넘었다)
                res.door_drop[("0쪽" if not side else
                               "1쪽" if len(side) == 1 else "같은방")] += 1

        touched = {x for pr in res.door_adjacency for x in pr}
        res.door_coverage = len(touched) / len(res.rooms) if res.rooms else 0.0
        res.door_seg_count = len(door_segs)

    # 좌표 → 방 조회에 쓸 것들을 남긴다 (급기, 리턴, 장비 귀속에 쓴다)
    res._lab = lab
    res._minx, res._miny = minx, miny
    res._by_lid = {rr.mask_id: rr.room_no for rr in res.rooms}
    return res
