# -*- coding: utf-8 -*-
"""ADJ-006 - 작업소를 통로로 쓰고 있다 (major). 신규 (2026-07-14).

## 조문 (완제의약품이다. 우리 기준 시설에 실제로 적용된다)

    고시 별표17 제3.2.1호 마목
      "허가되지 않은 사람의 출입을 방지하기 위한 조치를 취하여야 한다.
       **작업소, 보관소 및 품질관리구역은 해당 장소에서 작업을 하지 않는 작업원의
       통로로 사용되지 아니하여야 한다.**"

'가급적'이 아니라 단정형이다. 지켜야 하는 의무다.

## 왜 이 규칙을 만들었나

우리가 만든 규칙 14종을 기준 시설(내용고형제 = 완제)에 돌리면 실제로 잡는 게
PRES-003 하나뿐이었다. 나머지는 무균(별표1) 조문이라 적용 대상이 아니거나,
데이터가 없어 판정 불가였다.

별표17을 다시 전수로 읽고 도면으로 판정 가능한 조문을 캤다. 이게 그중 하나다.

## 어떻게 판정하나

문으로 이어진 방 그래프에서 **단절점(articulation point)** 을 찾는다.
어떤 방을 그래프에서 빼냈을 때 그래프가 쪼개지면, 그 방을 **지나가야만** 갈 수 있는
곳이 있다는 뜻이다. 즉 그 방은 통로 노릇을 하고 있다.

    복도, 전실, 에어락, 갱의실, 탈의실이 단절점인 것은 **정상**이다.
    그게 그것들의 존재 이유다. 통로로 쓰라고 만든 공간이다.

    그런데 **작업소, 보관소, 품질관리구역**이 단절점이면 조문 위반이다.
    거기서 일하지 않는 사람이 그 방을 가로질러 다녀야 하기 때문이다.

기준 시설에서 실제로 이런 방이 나왔다. (N)코팅1실, (N)코팅2실, (N)과립1실,
(N)과립2실, (N)PTP 1실, (N)제함실. 전부 작업소다.

## 이 규칙은 문 그래프의 완전성에 전적으로 의존한다

우리가 문 하나를 놓치면 멀쩡한 방이 단절점으로 보인다(거짓 위반).
반대로 문 그래프에 아예 없는 방은 검사조차 안 된다(놓침).

    - 문 데이터가 없는 도면(via_door 가 전부 None)이면 판정하지 않는다.
    - 문 그래프에 없는 방은 판정 대상에서 뺀다. 그 수를 evidence 에 적는다.
      '검사했는데 깨끗하다'와 '검사를 못 했다'를 구분해야 한다.

## 문 그래프가 좋아질수록 거짓 위반이 줄어든다 (실측 기록)

이 규칙은 문 그래프의 완전성에 전적으로 의존한다. 실제로 그게 그대로 드러났다.

    처음 (임시 레이어를 읽던 때, 경계 80/111)      6건
      -> 같은 공정 단위 부속실을 걸러냄              2건
    방 라벨 레이어를 바로잡은 뒤 (경계 89/113)      1건

    사라진 것: 3507 (N)제함실 -> 3506 (N)물류전실A

    물류전실은 **에어락**이다. 정의상 두 구역을 잇는데, 우리 데이터에서 3506 의 인접이
    **1개뿐**이었다. 반대쪽 이웃이 경계를 못 구해 보이지 않았던 것이다.
    그래서 물류전실이 막다른 곳처럼 보이고 제함실이 통로로 오인됐다.
    **우리 경계 실패가 만든 거짓 위반이었다. 도면 잘못이 아니었다.**

    경계를 고치니 그대로 사라졌다.

## 아직 게이트를 열지 않는다

문 검출 실태를 재 봤다.

    문 스윙 호        775
      -> 닫힌위치 선분 287   (488개는 양끝이 벽에서 떨어져 있어 버렸다)
      -> 문 인접      81쌍   (206개는 짝을 못 만들었다)

    문 검출률 **87%**   <- 경계를 구한 89방 기준. 문턱(80%)은 통과한다.

(처음엔 "64%"라고 적었다. 그건 **경계도 없는 방까지 분모에 넣은 값**이었다.
 경계가 없으면 문을 붙일 수가 없으니 애초에 판정 대상이 아니다.)

그래도 게이트는 잠근다. 이유는 검출률이 아니라 **검사 범위**다.

    방 113개 중 경계를 구한 것이 89개다. 나머지 24개는 **문 그래프에 아예 없다.**
    그 방들에 진짜 통과동선이 있어도 우리는 모른다.
    '위반 없음'이 아니라 '검사 못 함'이다. evidence 에 그렇게 적는다.

-> 경계 실패 24방(계단실, 기계실, 사무실)은 **도면에 벽이 없어서** 못 구했다.
   발주처 확인 사항이다(docs/20_발주처_확인요청서.md F절).
   그 전에는 `preview_rules.py` 로 무엇이 잡히는지만 본다.
"""
from __future__ import annotations

from ._model import AdjPair, RoomView
from ._regime import is_airlock, is_corridor

# 통로 노릇을 해도 되는 공간. 그게 이것들의 존재 이유다.
PASSAGE_WORDS = (
    "복도", "통로", "홀", "로비", "계단", "엘리베이터", "승강기", "E/V", "EV",
    "전실", "에어락", "에어록", "airlock", "air lock",
    "갱의", "탈의", "샤워", "손세척", "세면",
    "출입", "현관", "방풍",
)

# 조문이 지목한 세 구역. 여기가 통로가 되면 안 된다.
WORKROOM_HINTS = (
    "실", "룸", "room", "구역", "장",          # 넓게 잡고 아래 제외 목록으로 거른다
)

# 설비 유지관리 구역. 여기로 가려고 작업소를 가로지르면 조문이 하나 더 걸린다.
#
#   별표17 제3.3호 사목
#     "배관, 조명부품, 환기구 및 기타 부대시설은 청소하기 어려운 후미진 곳이 생기지
#      않도록 설계하고 배치하여야 한다. 또한, **가급적 유지관리를 위해 작업구역 밖에서
#      접근할 수 있어야 한다.**"
#
# '가급적'이라 단정형은 아니다. 그래도 짚어 준다. 유지관리 인원이 작업소를 가로지르면
# 그게 바로 이 조문이 피하려는 상황이다.
# 참고도면의 F2I13(Auto clave 기계실)이 그렇다. 세척및무균준비실을 지나야만 간다.
MAINTENANCE_WORDS = (
    "기계실", "전기실", "공조실", "외조기", "집진기", "발전실", "변전실",
    "수전실", "배전실", "펌프실", "보일러", "설비실", "MACHINE", "AHU",
)

# 작업소, 보관소, 품질관리구역이 **아닌** 것. 통로가 돼도 조문 대상이 아니다.
NOT_TARGET = (
    "기계실", "전기실", "공조실", "외조기실", "집진기실", "발전실", "변전실",
    "수전실", "배전실", "EPS", "PS", "TPS", "샤프트", "덕트",
    "화장실", "휴게실", "식당", "사무실", "office", "회의실", "탈의",
    "다용도실", "청소", "폐기물", "세탁",
)


def is_passage(name: str | None) -> bool:
    """통로로 써도 되는 공간인가. 복도, 전실, 갱의실 등."""
    if not name:
        return False
    n = name.replace(" ", "").upper()
    if is_corridor(name) or is_airlock(name):
        return True
    return any(w.replace(" ", "").upper() in n for w in PASSAGE_WORDS)


def is_maintenance(name: str | None) -> bool:
    """설비 유지관리 구역인가. 기계실, 공조실 등."""
    if not name:
        return False
    n = name.replace(" ", "").upper()
    return any(w.replace(" ", "").upper() in n for w in MAINTENANCE_WORDS)


def is_target(name: str | None) -> bool:
    """조문이 지목한 구역인가. 작업소, 보관소, 품질관리구역."""
    if not name:
        return False                        # 이름을 모르면 판정하지 않는다
    n = name.replace(" ", "").upper()
    if any(w.replace(" ", "").upper() in n for w in NOT_TARGET):
        return False
    if is_passage(name):
        return False
    return True


# 이름에서 공정 줄기를 뽑는다. '(N)과립액 조제1실' -> '과립'
_STEM_STRIP = ("(N)", "（N）", "(n)", "실", "룸", "액", "조제", "1", "2", "3", "4", "5",
               "A", "B", "C", " ")


def work_unit(name: str | None) -> str:
    """같은 공정 단위인지 보려고 이름의 줄기만 남긴다."""
    if not name:
        return ""
    s = name
    for w in _STEM_STRIP:
        s = s.replace(w, "")
    return s.strip().upper()


def same_work_unit(a: str | None, b: str | None) -> bool:
    """두 방이 같은 공정 단위인가.

    이게 핵심 판단이다. 조문은 "해당 장소에서 **작업을 하지 않는** 작업원의 통로"를
    금지한다. 그 구역에서 일하는 사람이 지나가는 것은 금지 대상이 아니다.

    처음 규칙을 돌렸더니 기준 시설에서 6건이 나왔는데, 그중 4건이 이것이었다:

        과립1실 -> 과립액 조제1실
        과립2실 -> 과립액 조제2실
        코팅1실 -> 코팅액 조제1실
        코팅2실 -> 코팅액 조제2실

    조제실은 그 공정에 딸린 **부속실**이다. 거기 들어가는 사람은 그 구역 작업자다.
    설계가 맞는 것이고, 위반이 아니다. 걸러내지 않으면 **거짓 위반 4건**이 된다.
    """
    ua, ub = work_unit(a), work_unit(b)
    if not ua or not ub:
        return False
    return ua == ub or ua in ub or ub in ua


def _articulation_points(graph: dict[str, set[str]]) -> set[str]:
    """빼내면 그래프가 쪼개지는 노드. 재귀 없이 반복문으로 (깊은 그래프에서도 안전)."""
    ap: set[str] = set()
    disc: dict[str, int] = {}
    low: dict[str, int] = {}
    parent: dict[str, str | None] = {}
    timer = 0

    for root in graph:
        if root in disc:
            continue
        parent[root] = None
        stack = [(root, iter(sorted(graph[root])))]
        disc[root] = low[root] = timer
        timer += 1
        root_children = 0

        while stack:
            node, it = stack[-1]
            advanced = False
            for nb in it:
                if nb not in disc:
                    parent[nb] = node
                    disc[nb] = low[nb] = timer
                    timer += 1
                    if node == root:
                        root_children += 1
                    stack.append((nb, iter(sorted(graph[nb]))))
                    advanced = True
                    break
                if nb != parent.get(node):
                    low[node] = min(low[node], disc[nb])
            if not advanced:
                stack.pop()
                if stack:
                    p = stack[-1][0]
                    low[p] = min(low[p], low[node])
                    # 뿌리가 아닌 노드: 자식의 low 가 자기 disc 이상이면 단절점
                    if p != root and low[node] >= disc[p]:
                        ap.add(p)
        if root_children > 1:
            ap.add(root)
    return ap


def _component(graph: dict[str, set[str]], start: str) -> set[str]:
    """start 가 속한 연결 덩어리."""
    seen, stack = set(), [start]
    while stack:
        x = stack.pop()
        if x in seen:
            continue
        seen.add(x)
        stack.extend(y for y in graph.get(x, ()) if y not in seen)
    return seen


def evaluate(adj: list[AdjPair], rooms: list[RoomView], cfg: dict) -> list[dict]:
    view = {r.room_no: r for r in rooms if r.room_no}

    # 문 데이터가 없는 도면이면 판정하지 않는다.
    # via_door 가 전부 None = '문 정보가 없다'이지 '문이 없다'가 아니다.
    doors = [p for p in adj if p.via_door]
    if not doors:
        return []

    graph: dict[str, set[str]] = {}
    for p in doors:
        graph.setdefault(p.a, set()).add(p.b)
        graph.setdefault(p.b, set()).add(p.a)

    ap = _articulation_points(graph)

    # 검사 범위를 정직하게 밝힌다. 문 그래프에 없는 방은 검사조차 못 했다.
    judged = len(graph)
    total = len([r for r in rooms if r.room_no])
    unseen = total - judged

    out: list[dict] = []
    for no in sorted(ap):
        r = view.get(no)
        if r is None or not is_target(r.name):
            continue                        # 복도, 전실, 기계실 등은 통로가 돼도 된다

        # 이 방을 빼면 어느 방들이 끊기는가. 사람이 보고 판단할 근거다.
        #
        # 반드시 **이 방이 속한 덩어리 안에서만** 따져야 한다.
        # 문 그래프는 원래부터 여러 덩어리로 쪼개져 있다(기준 시설은 7덩어리).
        # 전체 그래프에서 세면, 원래부터 떨어져 있던 다른 덩어리까지
        # "이 방을 지나야 갈 수 있는 곳"으로 세어 버린다. 실제로 30개가 나왔다.
        mine = _component(graph, no) - {no}
        seen: set[str] = set()
        groups: list[list[str]] = []
        for s in sorted(mine):
            if s in seen:
                continue
            comp, stack = [], [s]
            while stack:
                x = stack.pop()
                if x in seen:
                    continue
                seen.add(x)
                comp.append(x)
                stack.extend(y for y in graph[x] if y in mine and y not in seen)
            groups.append(sorted(comp))
        if len(groups) < 2:
            continue

        # 어느 쪽이 '사람이 오는 쪽'이고 어느 쪽이 '지나가서 도달하는 쪽'인가.
        #
        # 처음엔 그냥 **가장 작은 덩어리**를 '도달하는 쪽'으로 봤다. 시험이 이걸 잡았다.
        # 크기가 같으면(복도 1개 vs 조제실 1개) 복도 쪽을 고를 수 있고, 그러면
        # "과립1실을 지나야 복도에 간다"는 엉뚱한 판정이 된다.
        #
        # 사람은 **복도, 전실 쪽에서** 온다. 그쪽이 본진이다.
        # 통로가 되는 공간을 가장 많이 품은 덩어리를 본진으로 본다.
        def passages(comp):
            return sum(1 for x in comp
                       if x in view and is_passage(view[x].name))

        groups.sort(key=lambda c: (passages(c), len(c)), reverse=True)
        beyond = [x for c in groups[1:] for x in c]     # 본진을 뺀 나머지 = 도달하는 쪽
        if not beyond:
            continue

        # 도달하는 쪽이 전부 **같은 공정 단위**면 위반이 아니다.
        # 그 구역에서 일하는 사람이 지나가는 것은 조문이 금지하는 바가 아니다.
        others = [x for x in beyond
                  if not same_work_unit(r.name, view[x].name if x in view else None)]
        if not others:
            continue
        cut_off = beyond

        out.append({
            "severity": "major",
            "rooms": [no],
            "message": (
                f"작업소를 통로로 쓴다: {no}({r.name}) 를 **지나가야만** "
                f"갈 수 있는 방이 {len(cut_off)}개 있다 "
                f"({', '.join(f'{x}({view[x].name})' if x in view else x for x in cut_off[:4])}"
                f"{' 외' if len(cut_off) > 4 else ''}). "
                f"거기서 일하지 않는 사람이 이 방을 가로질러 다녀야 한다"),
            "evidence": {
                "room": no,
                "name": r.name,
                "이_방을_지나야_닿는_방": cut_off,
                "문으로_이어진_방": sorted(graph[no]),
                "clause": "식약처고시 별표17 제3.2.1호 마목",
                "원문": ("작업소, 보관소 및 품질관리구역은 해당 장소에서 작업을 하지 않는 "
                       "작업원의 통로로 사용되지 아니하여야 한다"),
                # 지나가서 닿는 곳이 기계실이면 조문이 하나 더 걸린다.
                # 별도 규칙을 만들지 않는다. 같은 문을 두 번 보고하게 된다.
                "함께_걸리는_조문": (
                    {"clause": "식약처고시 별표17 제3.3호 사목",
                     "원문": ("가급적 유지관리를 위해 작업구역 밖에서 접근할 수 있어야 한다"),
                     "왜": ("지나가서 닿는 곳이 설비 유지관리 구역이다. "
                          "유지관리 인원이 작업소를 가로질러야 한다. "
                          "'가급적'이라 단정형은 아니다"),
                     "해당_방": [x for x in cut_off
                               if x in view and is_maintenance(view[x].name)]}
                    if any(x in view and is_maintenance(view[x].name) for x in cut_off)
                    else None),
                "판정방법": ("문으로 이어진 방 그래프에서 이 방을 빼면 그래프가 쪼개진다"
                         "(단절점). 즉 이 방을 지나야만 갈 수 있는 곳이 있다"),
                "검사_범위": (f"문 그래프에 든 방 {judged}개만 검사했다. "
                          f"나머지 {unseen}개는 문 데이터가 없어 **검사하지 못했다** "
                          f"(경계를 못 구한 방은 문을 붙일 수 없다). "
                          f"'위반 없음'이 아니라 '검사 못 함'이다"),
                "판단": ("보류. 발주처 확인 필요. 세 가지 경우엔 위반이 아니다: "
                       "①물자 전용 문이거나 점검구다(작업원 동선이 아니다) "
                       "②지나야 닿는 방이 이 방의 **부속실**이다 - 예를 들어 이화학시험실에 "
                       "딸린 칭량실, 세척실. 거기 들어가는 사람은 그 구역 작업자다. "
                       "우리는 이름 줄기로만 같은 공정 단위를 짐작하므로 '이화학'과 '칭량'을 "
                       "다른 공정으로 봤을 수 있다 "
                       "③QC 실험실군처럼 애초에 한 실험실이 부속실을 거느리는 정상 배치다. "
                       "이 셋 중 어느 것도 아닐 때만 진짜 통과동선 위반이다"),
            },
        })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    from ._model import load_adjacency, load_rooms
    return evaluate(load_adjacency(cur, run_id), load_rooms(cur, run_id), cfg)
