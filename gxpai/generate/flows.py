"""**동선 9종.** 문 그래프 위의 최단경로. 신규 (2026-07-31).

## 실제 세트가 동선을 아홉 장 낸다

    -010 인동선      -011 원자재동선   -012 제품동선
    -013 폐기물동선   -014 세척동선     -015 세탁동선
    -016 검체동선     -017 비상탈출동선  -018 장비반입동선

한 장에 다 넣지 않는 이유가 있다. **동선이 서로 교차하면 안 되는 것**을 보려면
따로 그려서 겹쳐 봐야 한다(원자재와 폐기물이 같은 복도를 쓰면 교차오염이다).

## 어떻게 그리나

`doors.py` 가 문을 놓았으니 **방-문-방 그래프**가 있다. 동선은 그 위의 경로다.

    출발점(방 유형)  ->  경유해야 하는 곳  ->  도착점(방 유형)

각 동선마다 출발·도착을 방 이름으로 정한다. 그 사이는 **문으로 이어진 최단경로**다.
복도가 뼈대니 대개 `방 -> 복도 -> 전실 -> 복도 -> 방` 이 된다.

## 최단경로가 곧 옳은 동선은 아니다

**이것이 이 모듈의 한계다.** 실제 설계자는 최단이 아니라 **오염 흐름**으로 정한다.
폐기물은 일부러 먼 길로 돌린다. 우리는 그 판단을 못 한다.
그래서 낸 경로에 `basis='최단경로'` 를 적고, 요약에 그 한계를 쓴다.
**최단이라는 이유로 옳다고 말하지 않는다.**

## 하지 않는 것

- 출발·도착 방이 없으면 **그 동선을 그리지 않는다.** 빈 시트를 내면 "동선을 냈다"로
  읽힌다. 못 그린 이유를 적는다.
- 비상탈출동선을 피난 계산으로 검증하지 않는다. 그건 EGR-001 몫이고 계단·출구가
  있어야 한다. 우리는 아직 외부 출구를 안 만든다 - **그래서 이 한 장은 늘 못 낸다.**
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field


# 동선 9종. `from_words` 에서 출발해 `to_words` 로 간다.
#   낱말은 **도면에서 본 방 이름**이다. 시설마다 다르면 프로파일이 넓힌다.
@dataclass(frozen=True)
class FlowKind:
    key: str
    title: str
    layer: str
    from_words: tuple[str, ...]
    to_words: tuple[str, ...]
    why: str                      # 왜 이 동선을 보나
    forbid_words: tuple[str, ...] = ()   # 지나면 안 되는 곳
    # 구역 경계에서 어느 갈래를 쓰나. **사람과 물건은 따로 들어간다.**
    #   사람이 자재전실로 들어가면 갱의를 건너뛰고, 물건이 갱의실을 지나면
    #   교차오염이다. 갈래를 안 나누면 최단경로가 늘 엉뚱한 쪽을 고른다.
    lane: str = "person"          # person | material


FLOWS: tuple[FlowKind, ...] = (
    FlowKind("person", "인동선", "동선-인",
             ("탈의", "갱의"), ("타정", "충전", "혼합", "칭량", "배합", "성형"),
             "작업원이 갱의를 거쳐 작업실에 닿는가(별표1 제4호 타목)"),
    FlowKind("material", "원자재동선", "동선-자재",
             ("원료보관", "자재", "원자재", "입고"), ("칭량", "혼합", "배합"),
             "원료가 칭량·혼합까지 어떤 길로 가는가",
             forbid_words=("폐기물", "탈의"), lane="material"),
    FlowKind("product", "제품동선", "동선-제품",
             ("포장",), ("완제품보관", "출고", "제품보관"),
             "완제품이 포장에서 보관까지 가는 길", lane="material"),
    FlowKind("waste", "폐기물동선", "동선-폐기물", ("타정", "코팅", "충전", "선별"),
             ("폐기물", "폐기", "쓰레기"),
             "폐기물이 작업실에서 나가는 길. **원자재와 겹치면 교차오염**",
             forbid_words=("칭량", "원료보관"), lane="material"),
    FlowKind("wash", "세척동선", "동선-세척",
             ("타정", "혼합", "코팅", "충전"), ("세척", "세정"),
             "오염된 기구가 세척실로 가는 길", lane="material"),
    FlowKind("laundry", "세탁동선", "동선-세탁", ("갱의", "탈의"), ("세탁", "린넨"),
             "작업복이 세탁실로 가는 길", lane="material"),
    FlowKind("sample", "검체동선", "동선-검체",
             ("타정", "충전", "혼합"), ("시험", "QC", "품질", "검사"),
             "검체가 시험실로 가는 길", lane="material"),
    FlowKind("escape", "비상탈출동선", "동선-비상", ("타정", "충전", "혼합"),
             ("피난", "옥외", "비상구", "계단"),
             "비상시 나가는 길. **외부 출구를 아직 안 만들어 늘 못 낸다**"),
    FlowKind("equipment", "장비반입동선", "동선-장비",
             ("반입", "하역", "입고", "자재"), ("타정", "충전", "혼합", "코팅"),
             "장비가 들어오는 길. 문 폭이 좁으면 못 들어간다", lane="material"),
)


@dataclass
class Flow:
    """동선 하나. **경로는 방 번호의 나열**이다."""
    key: str
    title: str
    layer: str
    path: list[str] = field(default_factory=list)      # 방 번호
    points: list[tuple[float, float]] = field(default_factory=list)
    basis: str = "최단경로"
    note: str = ""


@dataclass
class FlowResult:
    flows: list[Flow] = field(default_factory=list)
    missing: list[tuple[str, str]] = field(default_factory=list)  # (동선, 이유)


def _graph(doors) -> dict[str, set[str]]:
    g: dict[str, set[str]] = {}
    for d in doors:
        g.setdefault(d.a, set()).add(d.b)
        g.setdefault(d.b, set()).add(d.a)
    return g


def _centre(shape) -> tuple[float, float]:
    xs = [p[0] for p in shape.polygon]
    ys = [p[1] for p in shape.polygon]
    return (sum(xs) / len(xs), sum(ys) / len(ys))


def _match(shapes, words: tuple[str, ...]) -> list[str]:
    """이름에 낱말이 든 방. **복도·전실은 출발·도착이 될 수 없다.**"""
    return [no for no, _ in _match_ranked(shapes, words)]


def _match_ranked(shapes, words: tuple[str, ...]) -> list[tuple[str, int]]:
    """`(방번호, 낱말 순위)`. **낱말 순서가 우선순위다.**

    인동선의 `from_words` 는 `("탈의", "갱의")` 다. 둘 다 있으면 **탈의실에서
    시작해야 한다** - 그것이 바깥이고, 갱의를 거쳐 들어가는 것이 동선이다.
    최단경로만 보면 갱의실에서 출발하는 짧은 길을 골라 **갱의 사슬을 통째로
    건너뛴 그림**이 나온다. 그러면 동선도가 규정 준수를 보여 주지 못한다.
    """
    out: list[tuple[str, int]] = []
    for s in shapes:
        # 복도와 우리가 만든 전실은 출발·도착이 될 수 없다. 그런데 **갱의실은
        #   구역 경계에 놓여도 진짜 방**이다(`kind='gowning'`). 그것까지 걸러 내면
        #   인동선이 통째로 사라지고 '갱의 우회 없음'이라는 거짓 통과가 난다.
        # 계단도 진짜 목적지다 - **비상탈출동선의 도착지**다. 빼면 그 한 장이
        #   영원히 안 나오고 '못 낸다'로만 보고된다
        if getattr(s, "kind", "room") not in ("room", "gowning", "stair"):
            continue
        nm = s.name or ""
        for i, w in enumerate(words):
            if w in nm:
                out.append((s.room_no, i))
                break
    return out


def _bfs(g: dict[str, set[str]], start: str, goals: set[str],
         forbid: set[str]) -> list[str]:
    """문으로 이어진 최단경로. 없으면 빈 목록."""
    if start in goals:
        return [start]
    seen = {start}
    q = deque([[start]])
    while q:
        path = q.popleft()
        for nxt in sorted(g.get(path[-1], ())):
            if nxt in seen or nxt in forbid:
                continue
            seen.add(nxt)
            p2 = [*path, nxt]
            if nxt in goals:
                return p2
            q.append(p2)
    return []


def build_flows(shapes, doors, kinds=FLOWS) -> FlowResult:
    """문 그래프 위에서 동선 9종을 낸다.

    **출발·도착이 없으면 그 동선을 그리지 않는다.** 빈 시트를 내면
    "동선을 냈다"로 읽힌다.
    """
    g = _graph(doors)
    pos = {s.room_no: _centre(s) for s in shapes}
    res = FlowResult()

    for k in kinds:
        ranked = _match_ranked(shapes, k.from_words)
        # **출발점이 도착점이 되면 안 된다.** `칭량갱의실` 은 '칭량'을 품고 있어
        #   인동선의 도착지(작업실)로 잡혔다 - 갱의실에 도착하는 인동선이 나왔다.
        #   낱말이 겹치면 출발 쪽이 이긴다.
        starts_all = {no for no, _ in ranked}
        goals = [n for n in _match(shapes, k.to_words) if n not in starts_all]
        if not ranked:
            res.missing.append((k.title, f"출발할 방이 없다({', '.join(k.from_words)})"))
            continue
        if not goals:
            res.missing.append((k.title, f"도착할 방이 없다({', '.join(k.to_words)})"))
            continue
        forbid = set(_match(shapes, k.forbid_words)) if k.forbid_words else set()
        # **다른 갈래의 경계 방은 지나지 않는다.** 사람이 자재전실로 들어가면
        #   갱의를 건너뛰고, 물건이 갱의실을 지나면 교차오염이다
        forbid |= {s.room_no for s in shapes
                   if getattr(s, "lane", None)
                   and s.lane != k.lane}

        # **낱말 순위가 높은 출발점부터 본다.** 거기서 길이 나면 그것을 쓴다 -
        #   더 짧은 길이 있어도 바깥에서 시작하는 것이 동선이다
        best: list[str] = []
        for rank in sorted({r for _, r in ranked}):
            cands = [no for no, r in ranked if r == rank]
            for s in cands:
                p = _bfs(g, s, set(goals) - {s}, forbid - {s})
                if p and (not best or len(p) < len(best)):
                    best = p
            if best:
                break
        if not best:
            res.missing.append(
                (k.title, "문으로 이어진 길이 없다. 배치나 문을 고쳐야 한다"))
            continue
        res.flows.append(Flow(
            key=k.key, title=k.title, layer=k.layer, path=best,
            points=[pos[n] for n in best if n in pos],
            note=k.why))
    return res


def build_sheet(shapes, flows: list[Flow], title: str, spec=None,
                doors=None):
    """동선 한 장. 평면 위에 경로를 선으로 얹는다."""
    import ezdxf

    from .sheets import build_sheet as base_sheet

    doc = base_sheet(shapes, [], "cleanliness",
                     spec or _plain_spec(title), doors=doors)
    msp = doc.modelspace()
    for f in flows:
        if f.layer not in doc.layers:
            doc.layers.add(f.layer)
        if len(f.points) >= 2:
            msp.add_lwpolyline(f.points, dxfattribs={"layer": f.layer})
        for i, (x, y) in enumerate(f.points):
            msp.add_circle((x, y), radius=250.0, dxfattribs={"layer": f.layer})
            if i == 0:
                msp.add_text("시작", height=250.0,
                             dxfattribs={"layer": f.layer}).set_placement(
                    (x, y + 400), align=ezdxf.enums.TextEntityAlignment.CENTER)
            elif i == len(f.points) - 1:
                msp.add_text("끝", height=250.0,
                             dxfattribs={"layer": f.layer}).set_placement(
                    (x, y + 400), align=ezdxf.enums.TextEntityAlignment.CENTER)
    return doc


def _plain_spec(title: str):
    """동선 시트는 등급으로 칠하지 않는다. **경로가 안 보인다.**"""
    from .dxf_writer import SheetSpec

    sp = SheetSpec(title=title)
    sp.palette = {}
    return sp


def gowning_bypass(flows: list[Flow], shapes) -> list[dict]:
    """**인동선이 갱의실을 지나는가.**

    ADJ-002 는 '관문 없이 뚫렸나'를 본다. 전실도 관문이라 통과한다.
    그런데 동선을 그려 보니 사람이 **갱의실을 아예 안 지나고** 전실만 거쳐
    무균실에 닿았다. 규칙은 안 울지만 실제 설계는 그렇게 하지 않는다 -
    갱의실은 구역 경계 위에 있어야지 복도 옆에 붙어 있으면 안 된다.

    **우리 CSP 의 한계다.** 갱의실을 일반 작업실처럼 복도 옆에 놓기 때문이다.
    지금은 그 사실을 찾아 보고만 한다. 배치를 고치는 것은 다음 일이다.
    """
    name = {s.room_no: (s.name or "") for s in shapes}
    out = []
    person = [f for f in flows if f.key == "person"]
    if not person:
        # **인동선이 아예 없으면 '우회 없음'이 아니다.** 검사할 것이 없는 것이다.
        #   갱의실을 경계로 옮겼을 때 동선 생성기가 그 방을 못 찾아 인동선이
        #   통째로 사라졌는데, 이 함수가 빈 목록을 돌려줘 통과처럼 보였다.
        return [{
            "동선": "인동선",
            "경로": [],
            "무엇이": "**인동선이 아예 없다** - 우회 여부를 판정할 수 없다",
            "왜 문제인가": "출발(탈의·갱의)이나 도착(작업실)을 못 찾았다",
            "판단": "**0건을 '우회 없음'으로 읽으면 안 된다.** 검사 자체가 안 됐다",
        }]
    for f in person:
        if not any("갱의" in name.get(n, "") for n in f.path):
            out.append({
                "동선": f.title,
                "경로": [name.get(n, n) for n in f.path],
                "무엇이": "인동선이 **갱의실을 지나지 않는다**",
                "왜 문제인가": ("별표1 제4호 타목 - 작업원 동선은 D->C->B 로 "
                            "점진적이어야 하고, 그 사이에 갱의가 있다. "
                            "전실만 거쳐 들어가면 갱의 단계가 빠진다"),
                "판단": ("**우리 배치의 한계다.** CSP 가 갱의실을 복도 옆 일반실로 "
                       "놓는다. 구역 경계 위에 놓아야 한다 - 보류, 배치 개선 필요"),
            })
    return out


def crossings(flows: list[Flow]) -> list[dict]:
    """**서로 겹치면 안 되는 동선이 같은 방을 지나는가.**

    원자재와 폐기물이 같은 복도를 쓰면 교차오염이다. 도면을 아홉 장으로
    나눠 그리는 이유가 이것이다 - 겹쳐 봐야 보인다.

    **겹친다고 곧 위반은 아니다.** 시간분리(다른 시각에 운반)로 푸는 설계가 있다.
    그래서 '확인 대상'으로 올린다.
    """
    watch = (("material", "waste"), ("product", "waste"), ("person", "waste"))
    by = {f.key: f for f in flows}
    out = []
    for a, b in watch:
        fa, fb = by.get(a), by.get(b)
        if not fa or not fb:
            continue
        shared = [n for n in fa.path if n in set(fb.path)]
        if shared:
            out.append({
                "동선": [fa.title, fb.title],
                "겹친 방": shared,
                "판단": ("**겹친다고 곧 위반은 아니다.** 시간분리로 푸는 설계가 있다. "
                       "확인 대상으로 올린다 - 발주처 확인 필요"),
            })
    return out
