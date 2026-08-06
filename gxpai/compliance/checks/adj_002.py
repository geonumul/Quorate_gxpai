# -*- coding: utf-8 -*-
"""ADJ-002 - **갱의실을 우회해 청정실로 들어갈 수 있다** (critical). 구현 (2026-07-14).

## 조문 (예전엔 "검수대기"로 비워 뒀다. 찾았다.)

    고시 별표1 제4호 가목 (무균의약품 제조)
      "무균의약품 제조는 적절한 청정실에서 수행되어야 하며, 이 청정실은
       **작업원의 경우 에어락 역할을 하는 갱의실을 통해 이동해야 하며**
       장비와 원자재는 에어락을 통해 이동해야 한다."

    → 법제처 HWP, 고시 XML 대조 확인.

예전 규칙 파일에는 clause 가 `"별표17 / PIC-S Annex 1 - 검수대기"` 라고만 적혀 있었다.
**조문 번호도 원문도 없이 규칙을 만들어 두었던 것이다.** 근거를 찾아 채웠다.

## 어떻게 판정하나 - 그래프에서 갱의실을 **빼 본다**

조문이 요구하는 것: *비청정 구역에서 청정실로 가려면 **반드시** 갱의실(에어락)을 지나야 한다.*

    → 동선 그래프(문으로 이어진 방)에서 **갱의실, 에어락, 전실 노드를 전부 제거**한다.
      그래도 청정실이 비청정 구역과 이어져 있으면, **갱의실을 우회하는 길이 있다.**

이 방법이 좋은 이유: "갱의실이 있느냐"가 아니라 **"우회로가 없느냐"** 를 본다.
갱의실을 아무리 잘 갖춰 놔도 옆에 뒷문이 하나 있으면 소용이 없다. 그 뒷문을 찾는다.

## 전제 (없으면 판정하지 않는다)

  ① **문 인접(동선)** - 벽 맞댐으로 하면 안 된다. 벽은 지나갈 수 없다.
  ② **청정등급** - 어디가 청정실이고 어디가 비청정인지 알아야 한다.

기준 시설(내용고형제) 도면에는 **등급 표기가 0건**이라 지금은 판정 불가다.
참고도면(무균)에는 등급이 49개 있어 실제로 돌아간다.
"""
from __future__ import annotations

from collections import deque

from ._grades import grade_ranks, missing_ranks
from ._model import AdjPair, RoomView, load_adjacency, load_rooms

# 갱의실, 에어락 - 조문이 말하는 '통과해야 하는 관문'
# 패스박스, 이송해치가 빠져 있었다. 조문 자체가 "장비와 원자재는 **에어락**을 통해 이동"
#   이라고 그것을 요구하는데, 관문으로 안 세면 **거짓 위반**(갱의실 우회)이 난다.
# `퇴실` 이 빠져 있었다 (2026-07-30 추가).
#   도면은 **입실 체인과 퇴실 체인을 따로 그린다.**
#     1073 병원 연구동  : 무균갱의실 -> 무균전실 -> 무균공정실 -> **무균퇴실**
#     1068 장비배치평면도: `Airlock in (Grade B)` / `Airlock out (Grade B/C)`
#     979 세포치료제    : 퇴실전실 / 퇴실탈의실 / 퇴실복도
#   `퇴실전실` `퇴실탈의실` 은 전실·탈의로 이미 걸렸지만 **`무균퇴실` 은 안 걸렸다.**
#   그러면 그 방이 일반 방으로 남아 `무균공정실 -> 무균퇴실 -> 청정복도` 경로가
#   **갱의실 우회로로 오인된다**(거짓 위반).
GOWN_WORDS = ("갱의", "탈의", "퇴실", "에어락", "에어록", "air lock", "airlock",
              "AIRLOCK", "전실",
              "샤워", "손세정", "손씻", "세면", "에어샤워", "ANTEROOM",
              "패스박스", "pass box", "PASSBOX", "PASS-BOX", "해치", "hatch")
# 청정등급 순위는 **프로파일이 준다**(`_grades`). 코드가 갖지 않는다

def is_gowning(name: str | None, words=GOWN_WORDS) -> bool:
    """관문(갱의실, 에어락, 전실, 패스박스)인가.

    `무균 **충전실**` 은 '전실'을 품고 있지만 관문이 아니다 →
      관문으로 오인하면 그래프에서 노드를 끊어 **진짜 위반을 숨긴다.**
    그런데 `캡슐충전실 **전실**` 은 **진짜 관문**이다 →
      부정을 **머리말로만** 해야 한다. 무차별 부분문자열로 걸렀다가 이걸 부정했다.

    `퇴실복도` `청정복도` 처럼 **복도는 어떤 낱말이 들어 있어도 관문이 아니다.**
      `퇴실` 을 관문 낱말에 넣으면서 `퇴실복도` 가 같이 걸렸다. 복도를 관문으로 보고
      그래프에서 빼면 **진짜 우회로를 숨긴다** - 거짓 위반보다 나쁘다.
    """
    from ._regime import NOT_AIRLOCK, head_form, is_corridor

    h = head_form(name)
    if not h:
        return False
    if is_corridor(name):
        return False                    # 복도는 관문이 아니다
    if any(h.endswith(w.upper()) for w in NOT_AIRLOCK):
        return False
    return any(w.replace(" ", "").upper() in h for w in words)


def evaluate(adj: list[AdjPair], rooms: list[RoomView], cfg: dict) -> list[dict]:
    # **등급표가 없으면 GMP 표로 되돌아가지 않는다.** 반도체는 ISO 1~9 라
    #   여기서 GMP 표를 씌우면 모든 방이 순위를 못 얻어 조용히 0건이 된다.
    #   0건은 산출물에서 '다 통과'처럼 보인다 - 그래서 사유를 낸다
    blocked = missing_ranks(cfg, "ADJ-002", "청정실 앞 갱의실 검사")
    if blocked:
        return blocked
    rank = grade_ranks(cfg)
    # 이 등급 이상이면 '청정실'로 본다 (기본 D - 청정등급이 부여된 작업실)
    clean_min = int(cfg.get("clean_min_rank", rank.get("D", 2)))
    words = cfg.get("gowning_words") or GOWN_WORDS

    view = {r.room_no: r for r in rooms if r.room_no}

    # 전제 ①: 문 인접(동선)이 있어야 한다. 벽은 지나갈 수 없다.
    doors = [p for p in adj if p.via_door]
    if not doors:
        return []
    # 전제 ②: 등급이 있어야 어디가 청정실인지 안다.
    if not any(r.grade for r in rooms):
        return []

    def rk(r: RoomView) -> int | None:
        return rank.get(r.grade) if r.grade else None

    # `dirty` 가 **영구히 비어 있었다.**
    #
    #   `dirty` 를 "등급이 있고 등급이 낮은 방"으로만 정의했다. 그런데 등급을 채우는
    #   `grade_zones.apply_grade_zones()` 는 **복도, 기계실, 보관소에 등급을 주지 않는다**
    #   (대표님: "일반 사무 공간, 거기는 차압 관리 안 해요").
    #   → 일반복도, 기계실이 `dirty` 에서 빠져 **비청정 구역이 0개** → `return []`.
    #     **갱의실 우회 검사가 영구히 0건**이고 리포트엔 "위반 없음"으로 찍혔다.
    #     (기준 시설에서 실제로 청정실 86, 비청정실 **0** 이었다)
    #
    #   등급이 없는 방은 두 종류다:
    #     - **관리 대상이 아닌 구역**(복도, 기계실, 보관소) → **비청정**이다. 여기서 들어온다
    #     - 이름을 못 읽어 모르는 방                    → **모른다.** 판정에서 뺀다
    from ._regime import NEUTRAL, is_corridor, resolve_regime

    clean, dirty = set(), set()
    for no, r in view.items():
        if is_gowning(r.name, words):
            continue                      # 갱의실은 관문이지 목적지도 출발지도 아니다
        k = rk(r)
        # ★제형 기본값 등급으로 **청정실 판정하지 않는다** (2026-07-25, ADJ-001 과 같은 게이트).
        #
        #   주사제 시설에서 이 규칙이 38건을 잡았는데 전부 거짓이었다.
        #   회의실, 엘리베이터가 '등급 B'로 clean 에 들어갔다. 그 B 는 도면이 아니라
        #   우리가 제형에서 유추한 기본값이다(272방 중 160개). 우리 가정을 근거로
        #   "여긴 청정실인데 갱의실 없이 복도와 이어졌다"고 우기는 셈이다.
        #   근거 없는 관행을 법인 것처럼 판정하지 않는다는 철칙에 어긋난다.
        if k is not None and r.grade_source == "product_default":
            k = None                      # 기본값 등급은 청정 판정에 못 쓴다
        if k is not None:
            (clean if k >= clean_min else dirty).add(no)
            continue
        # 등급이 없다 → 관리 대상이 아닌 구역이면 **비청정**이다
        reg = r.regime or resolve_regime(r.name, None, None, no)[0]
        if reg == NEUTRAL or is_corridor(r.name):
            dirty.add(no)
        # 그 외(이름을 못 읽었거나 등급 미상인 공정실)는 판정에서 뺀다

    if not clean or not dirty:
        return []

    # 갱의실, 에어락을 **그래프에서 빼고** 이웃 관계를 만든다.
    #   그래도 청정실 ↔ 비청정 구역이 이어지면 = 갱의실을 우회하는 길이 있다.
    nbr: dict[str, set[str]] = {}
    for p in doors:
        a, b = p.a, p.b
        if a not in view or b not in view:
            continue
        if is_gowning(view[a].name, words) or is_gowning(view[b].name, words):
            continue                      # 관문을 지나는 간선은 끊는다
        nbr.setdefault(a, set()).add(b)
        nbr.setdefault(b, set()).add(a)

    # **뚫린 문**을 보고한다. (청정실, 비청정실) 쌍을 전부 보고하면 안 된다.
    #
    #   참고도면에서 처음엔 10건이 나왔다. 그런데 파 보니 실제 원인은 **문 2개**뿐이었다:
    #       F2I06(바이알 세척 및 멸균실, D) ↔ F2G01(일반복도, NC)
    #       F2I12(세척및무균준비실, D)      ↔ F2I13(Auto clave 기계실, NC)
    #   나머지 8건은 그 두 문을 통해 갈 수 있는 방들을 **중복해서 센 것**이었다.
    #
    #   설계자가 고쳐야 하는 것은 **그 문**이다. 문 하나를 막으면 여러 건이 한꺼번에 사라진다.
    #   그러니 문(뚫린 간선)을 단위로 보고하고, 그 문 때문에 노출되는 청정실을 함께 적는다.
    breach: dict[tuple[str, str], dict] = {}
    for start in sorted(clean):
        seen = {start}
        q = deque([(start, [start])])
        while q:
            cur, path = q.popleft()
            for nx in sorted(nbr.get(cur, ())):
                if nx in seen:
                    continue
                seen.add(nx)
                p2 = path + [nx]
                if nx in dirty:
                    edge = (cur, nx)                # 비청정으로 넘어가는 **그 문**
                    b = breach.setdefault(edge, {"exposed": set(), "route": p2})
                    b["exposed"].add(start)
                    if len(p2) < len(b["route"]):   # 가장 짧은 경로를 보여준다
                        b["route"] = p2
                    continue                        # 더 깊이 안 간다
                q.append((nx, p2))

    out: list[dict] = []
    for (inner, outer), b in sorted(breach.items()):
        ri, ro = view[inner], view[outer]
        exposed = sorted(b["exposed"])
        route = " → ".join(f"{n}({view[n].name})" for n in b["route"])
        others = [e for e in exposed if e != inner]
        also = (f" 이 문 하나 때문에 {len(others)}개 청정실이 더 노출된다: "
                f"{', '.join(f'{e}({view[e].name})' for e in others[:4])}"
                f"{' 외' if len(others) > 4 else ''}") if others else ""
        out.append({
            "severity": "critical",
            "rooms": [inner, outer],
            "message": (
                f"갱의실 우회 문: {ri.room_no}({ri.name}, 등급 {ri.grade}) ↔ "
                f"{ro.room_no}({ro.name}, 등급 {ro.grade}) 가 **갱의실, 에어락 없이 문으로 직접** "
                f"이어져 있음.{also}"),
            "evidence": {
                "breach_door": [inner, outer],
                "inner_grade": ri.grade, "outer_grade": ro.grade,
                "노출된_청정실": exposed,
                "경로_예": route,
                "clause": "식약처고시 별표1 제4호 가목",
                "원문": ("이 청정실은 작업원의 경우 에어락 역할을 하는 갱의실을 통해 "
                       "이동해야 하며 장비와 원자재는 에어락을 통해 이동해야 한다"),
                "판정방법": ("동선 그래프에서 갱의실, 에어락 노드를 **제거**해도 청정실이 "
                         "비청정 구역과 이어지면 = 우회로가 있다. "
                         "'갱의실이 있느냐'가 아니라 **'우회로가 없느냐'** 를 본다"),
                "판단": ("보류. 발주처 확인 필요 - 물자 전용 문, 패스박스, 비상구는 "
                       "**작업원 동선이 아닐 수 있다**"),
            },
        })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    return evaluate(load_adjacency(cur, run_id), load_rooms(cur, run_id), cfg)
