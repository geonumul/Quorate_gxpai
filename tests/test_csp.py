"""복도를 뼈대로 한 CSP 배치 시험 (모듈 ②).

**배치가 규칙을 만족하는지를 규칙으로 확인한다.** 배치기가 스스로 "됐다"고
말하는 것은 증거가 아니다. 검사 엔진의 같은 `evaluate()` 를 돌려서 본다.
"""
from __future__ import annotations

from gxpai.generate.assign import assign
from gxpai.generate.csp import PROCESS_FLOW, RANK, place
from gxpai.generate.layout_grid import layout
from gxpai.generate.pipeline import DEFAULT_RULE_CFG, default_rules
from gxpai.generate.selfcheck import adjacency_from_polygons
from gxpai.generate.selfcheck import run as sc_run
from gxpai.ingest.questionnaire import parse_text
from gxpai.scenario.cases import ALL

OSD_Q = """제조공정별 Room List (정제공정)
[표 2]
No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고
 | 탈의 | 칭량탈의실 | ● | ● | CNC | 인원수:8명
 | 칭량 | 칭량실 | ● | ● | D | 칭량부스 장비수량:1EA
 | 혼합 | 혼합실 | ● | ● | D | 혼합기 장비수량:2EA
 | 타정 | 타정실 | ● | ● | D | 타정기 장비수량:2EA
 | 포장 | PTP포장실 | ● | ● | CNC | 장비수량:2EA
 | 사무 | 제조사무실 | ● | ● | NC | 인원수:4명
"""


def _kinds(res, kind):
    return [r for r in res.rooms if getattr(r, "kind", "") == kind]


def _selfcheck(shapes):
    return sc_run(shapes, default_rules(), DEFAULT_RULE_CFG,
                  assigns=assign(shapes))


# ───────────────────────────── 뼈대
def test_구역마다_복도가_하나씩_생긴다():
    """**복도가 뼈대다.** 격자 배치에는 없었다."""
    res = place(parse_text(OSD_Q))
    grades = {r.grade for r in _kinds(res, "corridor")}
    assert grades == {"NC", "CNC", "D"}
    assert len(_kinds(res, "corridor")) == 3


def test_구역_사이마다_경계_사슬이_들어간다():
    """등급 구역 n 개면 경계는 n-1 곳이다.

    한 경계에 **두 갈래**가 난다 - 인원 갈래(갱의실 + 전실)와 자재 갈래.
    사람과 물건이 같은 문으로 들어가면 안 되기 때문이다.
    """
    res = place(parse_text(OSD_Q))
    mats = [r for r in res.rooms if "자재전실" in r.name]
    assert len(mats) == 2                      # 경계 2곳 = NC-CNC, CNC-D
    # 인원 갈래에는 구역마다 전실이 하나씩, 거기에 갱의실이 끼어든다
    ants = [r for r in res.rooms if r.name.endswith("전실")
            and "자재" not in r.name]
    assert len(ants) == 2
    assert len(_kinds(res, "gowning")) >= 1     # 탈의실이 경계로 옮겨졌다


def test_사람_갈래와_자재_갈래가_따로_난다():
    """**물건이 갱의실을 지나면 교차오염이다.** 동선도를 그려 보고 알았다."""
    res = place(parse_text(OSD_Q))
    lanes = {getattr(r, "lane", None) for r in res.rooms}
    assert {"person", "material"} <= lanes


def test_등급_구역이_서열_순으로_이어진다():
    """**왼쪽에서 오른쪽으로 깨끗해진다.** 그래야 한 칸 차이끼리만 닿는다."""
    res = place(parse_text(OSD_Q))
    seq = [z["grade"] for z in res.zones]
    assert seq == sorted(seq, key=lambda g: RANK[g])
    xs = [z["x0"] for z in res.zones]
    assert xs == sorted(xs)


# ───────────────────────────── 규칙으로 확인한다
def test_모든_시나리오에서_인접_규칙_위반이_없다():
    """배치기 말이 아니라 **검사 엔진의 판정**으로 본다."""
    for c in ALL:
        res = place(parse_text(c.questionnaire))
        got = _selfcheck(res.rooms)
        ids = {v["rule_id"] for v in got.violations}
        assert not (ids & {"ADJ-001", "ADJ-007"}), (c.key, got.violations)


def test_격자보다_위반이_적다():
    """CSP 가 격자보다 낫다는 것을 **수로** 고정한다."""
    for c in ALL:
        rooms = parse_text(c.questionnaire)
        grid_v = len(_selfcheck(layout(rooms)).violations)
        csp_v = len(_selfcheck(place(rooms).rooms).violations)
        assert csp_v <= grid_v, (c.key, grid_v, csp_v)


def test_인접쌍이_실제로_만들어진다():
    """위반 0건이 **인접이 하나도 없어서**면 아무것도 증명하지 않는다.

    오늘 이 함정을 세 번 밟았다. 규칙이 볼 것이 없어도 0건이 나온다.
    """
    res = place(parse_text(OSD_Q))
    assert len(adjacency_from_polygons(res.rooms)) >= len(res.rooms) // 2


# ───────────────────────────── 모르는 것을 지어내지 않는다
def test_등급을_모르는_방은_배치에서_뺀다():
    """아무 구역에 넣으면 **그 구역 등급을 그 방에 씌우는 것**이 된다."""
    q = OSD_Q + " | 기타 | 미정실 | ● | ● |  |\n"
    res = place(parse_text(q))
    assert "미정실" not in {r.name for r in res.rooms}
    assert any("등급을 모르는 방" in w for w in res.warnings)


def test_등급이_두_칸_벌어지면_경고한다():
    """에어락 하나로 못 잇는다. **배치로 숨기지 않는다.**"""
    q = """제조공정별 Room List
[표 2]
No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고
 | 사무 | 사무실 | ● | ● | NC |
 | 충전 | 무균충전실 | ● | ● | B |
"""
    res = place(parse_text(q))
    assert any("에어락 하나로 이을 수 없다" in w for w in res.warnings)


def test_필요없는_방은_그리지_않는다():
    q = OSD_Q.replace(" | 사무 | 제조사무실 | ● | ● | NC | 인원수:4명",
                      " | 사무 | 제조사무실 |  |  | NC | 인원수:4명")
    res = place(parse_text(q))
    assert "제조사무실" not in {r.name for r in res.rooms}


# ───────────────────────────── CP-SAT 가 실제로 무엇을 하나
def test_공정_흐름이_이어지는_방끼리_가깝다():
    """실제 도면은 공정 순서대로 늘어놓는다. 그것이 목적함수다."""
    res = place(parse_text(OSD_Q))
    d = {r.name: r for r in res.rooms if getattr(r, "kind", "") == "room"}
    x = {n: min(p[0] for p in r.polygon) for n, r in d.items()}
    # 칭량 -> 혼합 -> 타정 순서로 x 가 커져야 한다(같은 D 구역 안)
    assert x["칭량실"] <= x["혼합실"] <= x["타정실"]


def test_공정_흐름표에_중복이_없다():
    assert len(PROCESS_FLOW) == len(set(PROCESS_FLOW))


def test_풀린_방식을_밝힌다():
    """`fallback` 으로 나온 배치를 최적해인 척하지 않는다."""
    res = place(parse_text(OSD_Q))
    assert res.solver in ("cp-sat", "cp-sat(시간초과)", "fallback")


def test_한_구역만_물러나도_전체를_fallback_으로_보고한다(monkeypatch):
    """**가장 나쁜 것을 보고한다.**

    처음엔 '방이 하나뿐인 구역'도 `cp-sat` 이라고 답하게 짜 놨다. 그러면
    한 방짜리 구역 둘이 진짜로 물러난 구역 하나를 가려서 `cp-sat` 으로 보고된다.
    좋은 쪽을 보고하면 검수자가 "풀어서 나온 배치"로 읽는데 사실이 아니다.
    """
    import sys

    monkeypatch.setitem(sys.modules, "ortools.sat.python", None)
    res = place(parse_text(OSD_Q))
    assert res.solver == "fallback"
    # 한 방짜리 구역(NC 사무실)은 애초에 풀 것이 없었다 - 그 구역은 빈 값이다
    assert any(z["solver"] == "" for z in res.zones)
    assert any(z["solver"] == "fallback" for z in res.zones)


def test_OR_Tools_가_없어도_터지지_않는다(monkeypatch):
    """없으면 공정 순서 정렬로 물러난다. **그리고 물러났다고 적는다.**

    `sys.modules` 에 None 을 꽂으면 import 가 ImportError 로 죽는다.
    `builtins.__import__` 를 가로채는 방법은 이미 적재된 모듈을 못 막는다
    (처음에 그렇게 썼다가 시험이 통과해 버려서 알았다).
    """
    import sys

    monkeypatch.setitem(sys.modules, "ortools.sat.python", None)
    res = place(parse_text(OSD_Q))
    assert res.solver == "fallback"
    assert any("물러났다" in w for w in res.warnings)
    assert len(_kinds(res, "corridor")) == 3     # 뼈대는 그대로 나온다


def test_방이_없어도_터지지_않는다():
    res = place([])
    assert res.rooms == []
    assert res.zones == []


# ───────────────────────────── 기하가 성립하나
def test_방이_서로_겹치지_않는다():
    """겹친 도면은 도면이 아니다."""
    res = place(parse_text(OSD_Q))
    boxes = [(min(p[0] for p in r.polygon), min(p[1] for p in r.polygon),
              max(p[0] for p in r.polygon), max(p[1] for p in r.polygon))
             for r in res.rooms]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            ax0, ay0, ax1, ay1 = boxes[i]
            bx0, by0, bx1, by1 = boxes[j]
            ov_x = min(ax1, bx1) - max(ax0, bx0)
            ov_y = min(ay1, by1) - max(ay0, by0)
            assert ov_x <= 1.0 or ov_y <= 1.0, (i, j)


def test_방마다_면적_근거가_붙는다():
    """면적은 추정이다. **무엇으로 냈는지 없으면 확정으로 읽힌다.**"""
    res = place(parse_text(OSD_Q))
    for r in res.rooms:
        assert getattr(r, "area_source", ""), r.name


def test_충전실은_갱의_사슬이_아니다():
    """**`충전실` 은 `전실` 을 품는다.**

    그냥 `in` 으로 보면 `무균충전실` 이 갱의 사슬로 들어가 **구역 경계
    에어락에 놓인다** - 무균 시설에서 가장 중요한 방이 통로가 되는 것이다.
    높이표시도에 충전실 천장고가 안 나와서 발견했다.
    """
    from gxpai.generate.csp import _gown_index
    from gxpai.ingest.questionnaire import SpecRoom
    from gxpai.scenario.cases import STERILE

    def mk(name):
        return SpecRoom(name=name)

    assert _gown_index(mk("무균충전실")) is None
    assert _gown_index(mk("캡슐충전실")) is None
    assert _gown_index(mk("변전실")) is None
    # 진짜 갱의 사슬은 여전히 알아본다
    assert _gown_index(mk("무균탈의실")) == 0
    assert _gown_index(mk("무균갱의실")) == 2
    assert _gown_index(mk("무균전실")) == 3

    res = place(parse_text(STERILE.questionnaire))
    kind = {s.name: getattr(s, "kind", "") for s in res.rooms}
    assert kind["무균충전실"] == "room"
    assert kind["무균갱의실"] == "gowning"


def test_경계에_놓인_갱의실도_천장고를_나른다():
    """경계에 놨다는 이유로 정보가 사라지면 안 된다."""
    from gxpai.scenario.cases import STERILE

    res = place(parse_text(STERILE.questionnaire))
    h = {s.name: getattr(s, "ceiling_h_m", None) for s in res.rooms}
    assert h["무균갱의실"] == 2.4        # 경계 사슬에 놓였지만 값이 산다
    assert h["무균충전실"] == 3.0


# ───────────────────────────── 접히는 케이스
#   방을 많이 넣어 **접히게** 만든다. `OSD_Q` 는 접히지 않아 이 길을 안 밟는다
BIG_D_Q = """제조공정별 Room List
[표 2]
No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고
 | 탈의 | 탈의실 | ● | ● | CNC | 인원수:10명
 | 갱의 | 갱의실 | ● | ● | D | 인원수:10명
 | 사무 | 제조사무실 | ● | ● | NC | 인원수:4명
""" + "".join(
    f" | 칭량 | 칭량실{i} | ● | ● | D | 장비수량:2EA\n" for i in range(1, 17)
) + "".join(
    f" | 포장 | 포장실{i} | ● | ● | CNC | 장비수량:2EA\n" for i in range(1, 15)
)


def _bbox(res):
    xs = [p[0] for r in res.rooms for p in r.polygon]
    ys = [p[1] for r in res.rooms for p in r.polygon]
    return max(xs) - min(xs), max(ys) - min(ys)


# ───────────────────────────── 실측값을 받는 길 (2026-08-01)
#
#   배치기가 면적을 인원수·장비수량으로 추정하는데, 발주처 자료에 잰 값이 있었다.
#   **섞이면 나중에 못 가린다** - 그래서 어느 쪽인지 늘 적는지를 시험한다.
MET = {"혼합실": {"면적_m2": 11.7, "천장고_m": 3.5,
                 "출처": "IOQ.csv 방P116 (**다른 시설 값이다** - K사)"}}


def test_잰_면적을_주면_그것을_쓴다():
    est = {r.name: r.area_m2_est for r in place(parse_text(OSD_Q)).rooms}
    res = place(parse_text(OSD_Q), metrics=MET)
    got = {r.name: r for r in res.rooms}
    assert got["혼합실"].area_m2_est == 11.7
    assert est["혼합실"] != 11.7            # 추정값과 정말 다르다
    # **안 준 방은 그대로 추정한다.** 하나 준다고 나머지가 흔들리면 안 된다
    assert got["칭량실"].area_m2_est == est["칭량실"]


def test_실측과_추정을_반드시_가려_적는다():
    """**둘이 섞이면 나중에 못 가린다.** 도면 근거가 거짓이 된다."""
    res = place(parse_text(OSD_Q), metrics=MET)
    got = {r.name: r for r in res.rooms}
    assert got["혼합실"].area_basis == "실측"
    assert got["칭량실"].area_basis == "추정"
    # 출처에 **시설**이 실려야 한다. 그래야 다른 시설 값인 줄 안다
    assert "K사" in got["혼합실"].area_source
    assert "다른 시설" in got["혼합실"].area_source
    # 추정치도 지우지 않는다 - `doors.py:236` 이 `장비수량` 을 보고 문 폭을
    #   정한다. 지우면 장비 반입문이 조용히 일반문으로 바뀐다
    assert "장비수량" in got["혼합실"].area_source
    assert any("잰 면적을 방 1개" in w for w in res.warnings)


def test_못_붙인_방은_이유를_적는다():
    """0건과 '볼 것이 없었다'를 가르는 것과 같은 이야기다."""
    res = place(parse_text(OSD_Q), metrics=MET)
    assert any("못 붙인 방" in w and "못 붙인 이유" in w for w in res.warnings)


def test_잰_천장고는_질의서가_없을_때만_쓴다():
    """질의서가 준 값이 먼저다. **발주처가 직접 말한 것이 더 세다.**"""
    res = place(parse_text(OSD_Q), metrics=MET)
    got = {r.name: r for r in res.rooms}
    assert got["혼합실"].ceiling_h_m == 3.5           # 질의서에 없어서 잰 값
    assert "실측" in got["혼합실"].ceiling_source


# ───────────────────────────── 건물 외곽
def test_대지를_안_주면_평면_크기와_채움률을_알린다():
    """**전에는 아무도 안 알렸다.** 채움률 33% 짜리 평면이 조용히 나갔다."""
    res = place(parse_text(OSD_Q))
    w = [n for n in res.warnings if "채움률" in n]
    assert w and "대지를 못 받아" in w[0] and "평면" in w[0]


def test_대지_안에_들면_들었다고_적는다():
    res = place(parse_text(OSD_Q), site=(200_000.0, 200_000.0))
    assert any("대지" in n and "들어갔다" in n for n in res.warnings)
    assert not any("넘었다" in n for n in res.warnings)


def test_대지를_넘으면_경고하고_그대로_낸다():
    """**억지로 우겨 넣어 방을 겹치게 하지 않는다.** 겹친 도면은 도면이 아니다."""
    res = place(parse_text(OSD_Q), site=(12_000.0, 12_000.0))
    bw, bd = _bbox(res)
    assert bw > 12_000.0 or bd > 12_000.0
    assert any("넘었다" in n for n in res.warnings)
    # 방이 사라지지도, 겹치지도 않았다
    assert res.missing == []
    boxes = [(min(p[0] for p in r.polygon), min(p[1] for p in r.polygon),
              max(p[0] for p in r.polygon), max(p[1] for p in r.polygon))
             for r in res.rooms]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            assert (min(a[2], b[2]) - max(a[0], b[0]) <= 1.0
                    or min(a[3], b[3]) - max(a[1], b[1]) <= 1.0)


def test_대지가_좁으면_더_잘게_접는다():
    """넓은 대지와 좁은 대지를 주면 평면 폭이 달라져야 한다."""
    wide = place(parse_text(BIG_D_Q), site=(400_000.0, 400_000.0))
    tight = place(parse_text(BIG_D_Q), site=(60_000.0, 400_000.0))
    assert _bbox(tight)[0] < _bbox(wide)[0]


# ───────────────────────────── 계단식 확산
def test_접혀도_구역이_왼쪽으로_가지_않는다():
    """**뱀 모양을 버렸다.**

    전에는 줄을 접을 때마다 방향이 뒤집혀서, 접기가 짝수 번이면 다음 구역이
    **왼쪽으로** 깔렸다. 지엘라파 질의서에서 D 구역 x0 이 CNC 보다 26m
    왼쪽이었다. `OSD_Q` 는 접히지 않아 기존 시험이 이 길을 못 밟았다.
    """
    res = place(parse_text(BIG_D_Q))
    assert any(z["rows"] > 1 for z in res.zones), "접히는 케이스가 아니다"
    xs = [z["x0"] for z in res.zones]
    assert xs == sorted(xs), xs
    assert all(x >= 0 for x in xs), xs


def test_모든_줄의_좌변이_구역_좌변에_맞는다():
    """줄 길이가 다른데 뱀 모양으로 접으니 좌변이 22m 들쭉날쭉했다.

    그것이 **오른쪽 아래로 흘러내리는 계단**의 정체였다.
    """
    res = place(parse_text(BIG_D_Q))
    by_zone: dict[str, list[float]] = {}
    for r in res.rooms:
        if getattr(r, "kind", "") == "corridor" and "연결" not in r.name:
            by_zone.setdefault(r.grade, []).append(min(p[0] for p in r.polygon))
    for g, xs in by_zone.items():
        assert max(xs) - min(xs) <= 1.0, (g, xs)


def test_줄_간격이_구역_안에서_일정하다():
    """피치가 14,952 / 16,281 / 12,524 로 제각각이었다. 고정 기준이 없었다."""
    res = place(parse_text(BIG_D_Q))
    for g in {z["grade"] for z in res.zones}:
        ys = sorted({round(min(p[1] for p in r.polygon), 3)
                     for r in res.rooms
                     if getattr(r, "kind", "") == "corridor" and r.grade == g
                     and "연결" not in r.name})
        gaps = [b - a for a, b in zip(ys, ys[1:], strict=False)]
        if len(gaps) > 1:
            assert max(gaps) - min(gaps) <= 1.0, (g, gaps)


def test_접으면_줄이_상한_안에_든다():
    """평균 칸폭으로 자르면 어떤 줄은 상한을 넘고 어떤 줄은 반도 안 찬다."""
    limit = 20_000.0
    res = place(parse_text(BIG_D_Q), max_row_mm=limit)
    for r in res.rooms:
        if getattr(r, "kind", "") == "corridor" and "연결" not in r.name:
            w = max(p[0] for p in r.polygon) - min(p[0] for p in r.polygon)
            assert w <= limit + 1.0, (r.name, w)


def test_접기가_가장_긴_변을_줄인다():
    """**수로 고정한다.** 안 그러면 다음에 또 퍼진다.

    넓이로 재면 안 된다 - 안 접은 평면은 152m x 17m 짜리 띠라 넓이가 오히려
    작다. 문제는 넓이가 아니라 **한쪽으로 길어지는 것**이다(보행거리).
    """
    flat = place(parse_text(BIG_D_Q), max_row_mm=0.0)
    fold = place(parse_text(BIG_D_Q))
    assert max(_bbox(fold)) < max(_bbox(flat)) * 0.75


# ───────────────────────────── 자재 갈래
def test_물류전실은_사람_갱의_사슬이_아니다():
    """**물건이 갱의실을 지나면 교차오염이다.**

    `GOWN_FLOW` 에 `전실` 이 있어 `물류전실` 이 사람 사슬에 들어갔다.
    지엘라파에서 경계 사슬 41,873mm 중 22,031mm(53%)가 자재용 방이었다.
    """
    from gxpai.generate.csp import _gown_index
    from gxpai.ingest.questionnaire import SpecRoom

    def mk(name):
        return SpecRoom(name=name)

    assert _gown_index(mk("물류전실")) is None
    assert _gown_index(mk("물류전실, 인전실 통합")) is None
    assert _gown_index(mk("자재전실")) is None
    assert _gown_index(mk("패스박스")) is None
    # **`전실` 자체를 빼면 안 된다.** 진짜 갱의 사슬은 그대로 알아본다
    assert _gown_index(mk("무균전실")) == 3
    assert _gown_index(mk("갱의실(남)")) == 2


def test_자재전실이_경계_사슬에서_빠진다():
    q = OSD_Q + " | 자재 | 물류전실 | ● | ● | D |\n"
    res = place(parse_text(q))
    mul = [r for r in res.rooms if r.name == "물류전실"]
    assert len(mul) == 1
    assert getattr(mul[0], "kind", "") == "room"      # 경계가 아니라 구역 안이다
    assert getattr(mul[0], "lane", None) is None


def test_규칙과_어긋나는_것을_숨기지_않는다():
    """`adj_002.is_gowning()` 은 아직 물류전실을 관문으로 센다.

    그 파일은 이번에 못 고쳤다. **어긋난 채로 두되 세어서 알린다** -
    규칙이 관문으로 치면 ADJ-002 가 거짓 통과한다.
    """
    q = OSD_Q + " | 자재 | 물류전실 | ● | ● | D |\n"
    res = place(parse_text(q))
    assert any("adj_002" in w and "거짓 통과" in w for w in res.warnings)


# ───────────────────────────── 경계 사슬 면적
def test_경계_갱의실_면적이_그린_것과_같다():
    """**적는 면적과 그리는 면적이 달랐다.**

    깊이를 복도 반쪽(1,200)에 못 박아 26㎡ 로 계산한 갱의실이
    `6,033 x 1,200 = 7.2㎡` 로 그려지고 그 7.2 가 산출물에 나갔다.
    """
    res = place(parse_text(BIG_D_Q))
    got = [r for r in res.rooms if getattr(r, "kind", "") == "gowning"]
    assert got
    for r in got:
        w = max(p[0] for p in r.polygon) - min(p[0] for p in r.polygon)
        h = max(p[1] for p in r.polygon) - min(p[1] for p in r.polygon)
        assert abs(w * h / 1e6 - r.area_m2_est) <= 0.15, (r.name, w, h)


def test_경계_사슬이_x_를_덜_먹는다():
    """41,873mm 짜리 사슬이 CNC 와 D 를 갈라놓았다."""
    res = place(parse_text(BIG_D_Q))
    # 자재 갈래는 사슬 전체 폭으로 그려진다. 그 폭이 곧 사슬이 먹는 x 다
    mats = [r for r in res.rooms if getattr(r, "lane", None) == "material"]
    assert mats
    for m in mats:
        w = max(p[0] for p in m.polygon) - min(p[0] for p in m.polygon)
        assert w <= 20_000.0, (m.name, w)
