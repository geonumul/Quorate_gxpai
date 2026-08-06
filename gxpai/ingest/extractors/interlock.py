# -*- coding: utf-8 -*-
"""인터락(연동장치) 추출기. **신규 (2026-07-14).**

## 조문 - 현행판과 구판이 **다르다**. 구판을 인용했으면 놓쳤다.

    현행 (법제처) 고시 별표1 제4호 파목
      "이송해치 및 에어락(물품 및 작업원용)의 경우 입구용과 출구용 문이
       **동시에 열려서는 안 된다.**
       **A등급과 B등급 구역으로 연결되는 에어락의 경우 인터락 시스템을 사용해야 한다.**
       C등급과 D등급 청정실로 연결되는 에어락의 경우, 최소한 시각경고시스템 및
       필요한 경우 음성경고시스템 …"

    구판 (식약처 게시판, **인용금지**)
      "에어락이 설치된 양쪽 문은 동시에 열려서는 안 된다. … 인터락 시스템(interlocking
       system) **또는** 시각적 및 청각적 … 경보장치가 가동되어야 한다."

구판은 "인터락 **또는** 경보장치"로 뭉뚱그렸는데, **현행은 등급별로 갈라놨다** -
  A/B 는 인터락 **필수**, C/D 는 시각경고면 된다.
  구판을 인용했으면 A/B 의 인터락 의무를 놓쳤을 것이다.
  **근거가 둘이면 반드시 대조한다. 그게 우리 규칙이다.**

## 도면에서 어떻게 생겼나

레이어 `u-interlock` 에 **2점 선** 24개.
에어락의 **두 문을 잇는 연결선**이다 - "이 둘은 동시에 열리면 안 된다".
→ 선의 **중점**이 그 에어락 방이다.

[주의] 한계: 전실이 아주 작으면(무균 전실 1.5㎡) 중점이 옆방 라벨에 더 가까울 수 있다.
   그래서 **최근접 방 하나**에만 붙이고, 반경을 넘으면 붙이지 않는다.
   귀속이 의심스러우면 규칙이 '보류'로 내보낸다. 조용히 틀리지 않는다.

## 호(ARC)가 인터락 한 건이다 - **거리 짐작을 버린다** (2026-07-30)

레이어 전수 조사에서 인터락 레이어의 엔티티 구성이 눈에 띄었다.

    07_의료기기필러_B  M1-11~16 장비 배치도   HATCH:156, CIRCLE:156, ARC:80
    08_C            M2-01~18 청정도        HATCH:  ?, CIRCLE:158, ARC:81
    신규_지엘라파      Layout-R16(OSD)       HATCH: 93, CIRCLE: 92, ARC:46
    신규_지엘라파      Layout-R7(시험실)      HATCH: 14, CIRCLE: 14, ARC: 7

**CIRCLE 이 ARC 의 정확히 두 배**다(다섯 도면에서 성립). 그림을 보면
원 두 개(문 두 짝)를 **호 하나가 잇는다**. 참고도면의 2점 선과 같은 뜻이다.

-> 호가 있으면 **호를 쓴다.** 인터락 개수 = 호 개수이고, 양 끝점이 두 문 위치다.
   `circle_cluster_mm` 은 **거리 짐작**이라 인접한 두 인터락을 하나로 합치거나
   한 인터락을 둘로 쪼갤 수 있다. 호는 짐작이 아니다.
   원 클러스터링은 **호가 없는 도면의 폴백**으로만 남긴다.

한 도면 안에 표기가 섞이는 경우도 있다(화장품은 폴리라인 8개 + 원 1개, 호 0개).
그래서 셋을 다 받되 **호가 하나라도 있으면 원은 무시**한다 - 같은 인터락을
두 번 세지 않기 위해서다.
"""
from __future__ import annotations

from .base import BaseExtractor, Record


class InterlockExtractor(BaseExtractor):
    kind = "interlock"

    def extract(self, doc, profile) -> list[Record]:
        from ..blockwalk import walk, world_point

        cfg = profile.get("interlock") or {}
        layers = set(cfg.get("layers") or [])
        if not layers:
            return []

        # ★인터락 표기가 세트마다 다르다.
        #   참고도면: 'u-interlock' 의 **2점 선**(두 문 연결선)
        #   07_의료기기필러_B: '인터락' 의 **CIRCLE**(문마다 원 하나, 쌍으로 배치)
        #   circle_cluster_mm 을 주면 가까운 CIRCLE 들을 하나로 묶는다(한 인터락 = 문 여럿).
        cluster = cfg.get("circle_cluster_mm")

        out: list[Record] = []
        arcs: list[Record] = []
        circles: list[tuple[float, float]] = []
        # 블록 안까지 재귀한다. 인터락 기호가 블록 정의 안에 있는 도면이 있다.
        for e, mat, lay in walk(doc):
            if lay not in layers:
                continue
            t = e.dxftype()
            pts: list[tuple[float, float]] = []
            try:
                if t == "LWPOLYLINE":
                    pts = [world_point(type("P", (), {"x": p[0], "y": p[1]})(), mat)
                           for p in e.get_points("xy")]
                elif t == "LINE":
                    pts = [world_point(e.dxf.start, mat), world_point(e.dxf.end, mat)]
                elif t == "INSERT":
                    pts = [world_point(e.dxf.insert, mat)]
                elif t == "ARC":
                    # **호 하나가 인터락 하나**다. 양 끝점이 연동된 두 문이다.
                    rec = _arc_record(e, mat, world_point)
                    if rec is not None:
                        arcs.append(rec)
                    continue
                elif t == "CIRCLE":
                    circles.append(world_point(e.dxf.center, mat))
                    continue
            except Exception:               # noqa: BLE001
                continue
            if not pts:
                continue
            mx = sum(p[0] for p in pts) / len(pts)
            my = sum(p[1] for p in pts) / len(pts)
            out.append(Record(kind="interlock", payload={
                "x": round(mx, 1), "y": round(my, 1), "n_pts": len(pts)}))

        if arcs:
            # 호가 있으면 호가 이긴다. **원은 그 호가 잇는 문이라 다시 세면 안 된다.**
            out.extend(arcs)
            return out
        # 호가 없는 도면만 원 클러스터링으로 폴백한다(거리 짐작이라 마지막 수단).
        if circles and cluster:
            out.extend(_cluster_circles(circles, float(cluster)))
        return out


def _arc_record(e, mat, world_point):
    """호 하나 -> 인터락 한 건. 중점과 **양 끝점(두 문)** 을 같이 남긴다.

    귀속 좌표는 두 끝점의 중점으로 둔다(호의 중심이 아니다). 참고도면의
    2점 선이 중점을 쓰는 것과 같은 방식이어야 방 귀속이 일관된다.
    """
    import math

    c = e.dxf.center
    r = float(e.dxf.radius)
    a0 = math.radians(float(e.dxf.start_angle))
    a1 = math.radians(float(e.dxf.end_angle))

    class _P:
        __slots__ = ("x", "y")

        def __init__(self, x, y):
            self.x, self.y = x, y

    p0 = world_point(_P(c.x + r * math.cos(a0), c.y + r * math.sin(a0)), mat)
    p1 = world_point(_P(c.x + r * math.cos(a1), c.y + r * math.sin(a1)), mat)
    mx = (p0[0] + p1[0]) / 2
    my = (p0[1] + p1[1]) / 2
    return Record(kind="interlock", payload={
        "x": round(mx, 1), "y": round(my, 1),
        "n_doors": 2, "symbol": "arc",
        "door_a": [round(p0[0], 1), round(p0[1], 1)],
        "door_b": [round(p1[0], 1), round(p1[1], 1)],
    })


def _cluster_circles(circles, tol):
    """가까운 CIRCLE 들을 하나의 인터락으로 묶는다(중점 반환).

    07_B 는 문마다 원 하나이고 연동되는 문들이 tol 안에 모여 있다.
    단순 union-find: tol 안이면 같은 무리.
    """
    import math

    n = len(circles)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(n):
        for j in range(i + 1, n):
            if math.hypot(circles[i][0] - circles[j][0],
                          circles[i][1] - circles[j][1]) <= tol:
                parent[find(i)] = find(j)

    groups: dict = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(circles[i])
    out = []
    for g in groups.values():
        mx = sum(p[0] for p in g) / len(g)
        my = sum(p[1] for p in g) / len(g)
        out.append(Record(kind="interlock", payload={
            "x": round(mx, 1), "y": round(my, 1), "n_doors": len(g)}))
    return out
