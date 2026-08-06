"""EGR-001 - **피난 보행거리 초과** (major). 신규 (2026-07-30).

## 근거는 GMP 가 아니라 건축법이다

`796 주사제 B동 비상탈출동선` / `921 합성의약 비상탈출동선` 주기가 조문을 직접 인용한다.

    2. 피난거리 기준
    - **건축법시행령 제34조 1항**
      거실의 각 부분으로 부터 계단에 이르는 보행거리 : **30m 이하**
      (내화구조 또는 불연재료된 건축물 **50m 이하**)
    - **건축물의 피난·방화구조 등의 기준에 관한 규칙 제11조 1항**
      계단에서 바깥쪽으로의 출입구에 이르는 보행거리는 영 제34조 1항 규정 거리 이하
      거실의 각 부분으로 부터 바깥쪽으로의 출입구에 이르는 보행거리는
      영 제34조 1항 규정 거리의 **2배 이하**

우리 규칙은 지금까지 전부 GMP 고시·총리령이었다. **건축법 축이 새로 생겼다.**
설계사가 도면에 조문을 적어 뒀으므로 발주처도 이 기준으로 본다.

## 어떻게 재나 - **하한(lower bound)만 쓴다**

우리에게는 통로 폴리곤이나 보행 경로가 없다. 방 인접 그래프와 방 중심점만 있다.
그래서 **중심점을 이은 최단 경로 길이**를 잰다. 이 값은 실제 보행거리보다
**항상 짧거나 같다**(직선이 우회로보다 짧다).

    하한 > 기준  ->  **확실한 위반** (실제는 더 길 수밖에 없다)
    하한 <= 기준 ->  **판정 불가** (실제로는 넘을 수 있다). 아무 말도 하지 않는다

거짓 위반을 만들지 않는 대신 놓치는 쪽을 택했다. 통로 기하가 들어오면 그때
실제 경로로 바꾼다. 그 전까지 이 규칙이 0건을 내는 것은 **"안전하다"가 아니라
"이 방법으로는 못 잡았다"** 는 뜻이다.

## 무엇을 거실로 보나

건축법의 `거실`은 "거주·집무·작업·집회·오락 등의 목적으로 사용되는 방"이다.
계단실, 샤프트, 화장실, 기계실은 거실이 아니다. `_regime.NEUTRAL_WORDS` 가
이미 그 목록을 갖고 있으나 **용도가 다르다** - 거기서는 압력 관리 대상 여부다.
여기서는 `exclude_words` 를 따로 받는다. 겹치지만 같은 것이 아니다.
"""
from __future__ import annotations

import heapq
import math

from ._model import AdjPair, RoomView, load_adjacency, load_rooms

# 피난 계단·출구로 볼 방 이름
STAIR_WORDS = ("계단", "STAIR", "피난", "비상탈출", "EXIT", "EMERGENCY")
# 거실이 아닌 방(건축법상). 압력 규칙의 NEUTRAL 과 겹치지만 같은 목록이 아니다.
NOT_HABITABLE = ("계단", "샤프트", "SHAFT", "P.S", "PS", "EPS", "덕트", "DUCT",
                 "화장실", "TOILET", "기계", "전기", "공조", "펌프", "보일러",
                 "승강기", "엘리베이터", "E/V", "ELEV", "P/S", "PIT", "복도",
                 "통로", "CORRIDOR", "방풍")


def _has(name: str | None, words) -> bool:
    if not name:
        return False
    n = name.replace(" ", "").upper()
    return any(w.replace(" ", "").upper() in n for w in words)


def evaluate(adj: list[AdjPair], rooms: list[RoomView], cfg: dict) -> list[dict]:
    """중심점 그래프 최단거리가 기준을 넘는 거실을 반환. **하한만 본다.**"""
    limit_m = cfg.get("max_walk_m")
    if not limit_m:
        return []                       # 기준을 안 주면 판정하지 않는다
    fireproof = bool(cfg.get("fireproof_structure"))
    if fireproof and cfg.get("max_walk_m_fireproof"):
        limit_m = cfg["max_walk_m_fireproof"]
    stair_words = tuple(cfg.get("stair_words") or STAIR_WORDS)
    excl = tuple(cfg.get("exclude_words") or NOT_HABITABLE)
    # 도면 단위. 우리 좌표는 mm 다.
    unit_mm = float(cfg.get("unit_mm", 1.0))

    view = {r.room_no: r for r in rooms
            if r.room_no and r.plan_x is not None and r.plan_y is not None}
    if not view:
        return []                       # 좌표가 없다 -> 판정 불가

    graph: dict[str, list[tuple[str, float]]] = {}
    for p in adj:
        a, b = p.a, p.b
        if a not in view or b not in view:
            continue
        ra, rb = view[a], view[b]
        d = math.dist((ra.plan_x, ra.plan_y), (rb.plan_x, rb.plan_y))
        graph.setdefault(a, []).append((b, d))
        graph.setdefault(b, []).append((a, d))

    stairs = [no for no, r in view.items() if _has(r.name, stair_words)]
    if not stairs:
        return [{
            "severity": "minor",
            "rooms": [],
            "message": ("피난 보행거리 판정 불가: 계단실·비상출구로 볼 방을 "
                        "찾지 못했다"),
            "evidence": {
                "찾는_낱말": list(stair_words),
                "근거": "건축법시행령 제34조 1항",
                "판단": "보류. 계단실 이름 표기를 확인하거나 stair_words 를 프로파일로 줄 것",
            },
        }]

    # 계단들을 동시에 출발점으로 두는 다중 출발 다익스트라
    dist: dict[str, float] = {s: 0.0 for s in stairs}
    pq: list[tuple[float, str]] = [(0.0, s) for s in stairs]
    heapq.heapify(pq)
    while pq:
        d, cur = heapq.heappop(pq)
        if d > dist.get(cur, math.inf):
            continue
        for nxt, w in graph.get(cur, ()):
            nd = d + w
            if nd < dist.get(nxt, math.inf):
                dist[nxt] = nd
                heapq.heappush(pq, (nd, nxt))

    limit_mm = float(limit_m) * 1000.0 / unit_mm
    out: list[dict] = []
    for no, r in sorted(view.items()):
        if _has(r.name, excl) or _has(r.name, stair_words):
            continue                    # 거실이 아니다
        d = dist.get(no)
        if d is None:
            # 그래프에서 계단에 닿지 않는다. **거리를 모르는 것과 다르다** -
            #   인접 정보가 끊긴 것일 수도 있어 위반으로 단정하지 않는다.
            out.append({
                "severity": "minor",
                "rooms": [no],
                "message": (f"피난 경로 없음(확인 필요): {no}({r.name or ''}) 에서 "
                            f"계단실로 이어지는 인접 경로를 찾지 못했다"),
                "evidence": {
                    "room": no, "name": r.name,
                    "근거": "건축법시행령 제34조 1항",
                    "판단": ("보류. 인접 추출이 끊겼을 수 있다. "
                           "도면에서 실제 통로를 확인해야 한다"),
                },
            })
            continue
        if d <= limit_mm:
            continue                    # 하한이 기준 안 -> 판정하지 않는다
        out.append({
            "severity": "major",
            "rooms": [no],
            "message": (f"피난 보행거리 초과: {no}({r.name or ''}) 에서 계단까지 "
                        f"최소 {d / 1000:.1f}m 인데 기준은 {limit_m}m 이하다"),
            "evidence": {
                "room": no, "name": r.name,
                "lower_bound_m": round(d / 1000, 1), "limit_m": limit_m,
                "내화구조_적용": fireproof,
                "근거": ("건축법시행령 제34조 1항 - 거실의 각 부분으로부터 계단에 "
                       "이르는 보행거리 30m 이하(내화구조 또는 불연재료 50m 이하). "
                       "도면 인용: 796 주사제 B동 / 921 합성의약 비상탈출동선 주기"),
                "재는_방법": ("방 중심점을 이은 최단 경로 길이. **실제 보행거리의 하한**이다"
                          "(직선이 우회로보다 짧다). 하한이 기준을 넘었으므로 "
                          "실제로도 넘는다"),
            },
        })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    return evaluate(load_adjacency(cur, run_id), load_rooms(cur, run_id), cfg)
