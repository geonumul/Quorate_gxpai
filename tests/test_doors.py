"""문 배치 시험.

문 하나가 **CD 점검표 열 칸 이상**을 잠그고 있었다. ADJ-002·FD-001 은
`via_door=True` 인 쌍만 보고, 동선 9종은 문이 없으면 경로가 없다.
"""
from __future__ import annotations

from gxpai.generate.csp import place
from gxpai.generate.doors import (
    SWING_ESCAPE,
    SWING_PRESSURE,
    SWING_UNKNOWN,
    WIDTH_AIRLOCK_MM,
    WIDTH_EQUIPMENT_MM,
    WIDTH_NORMAL_MM,
    place_doors,
    to_adjacency,
    to_schedule,
)
from gxpai.generate.layout_grid import layout
from gxpai.ingest.questionnaire import parse_text
from gxpai.scenario.cases import ALL

Q = """제조공정별 Room List (정제공정)
[표 2]
No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고
 | 탈의 | 칭량탈의실 | ● | ● | CNC | 인원수:8명
 | 칭량 | 칭량실 | ● | ● | D | 칭량부스 장비수량:1EA
 | 혼합 | 혼합실 | ● | ● | D | 혼합기 장비수량:2EA
 | 타정 | 타정실 | ● | ● | D | 타정기 장비수량:2EA
 | 포장 | PTP포장실 | ● | ● | CNC | 장비수량:2EA
 | 사무 | 제조사무실 | ● | ● | NC | 인원수:4명
"""


def _placed():
    res = place(parse_text(Q))
    return res, place_doors(res.rooms)


def test_모든_방에_문이_난다():
    """**문이 없는 방은 들어갈 수 없다.** 도면이 아니다."""
    for c in ALL:
        res = place(parse_text(c.questionnaire))
        dr = place_doors(res.rooms)
        assert not dr.unreachable, (c.key, dr.unreachable)


def test_작업실끼리는_문으로_안_잇는다():
    """실제 도면이 그렇다 - 칭량실에서 혼합실로 바로 가는 문은 없다.

    **그것이 오염 통제의 방식**이다. 작업실은 복도로만 드나든다.
    경계 사슬(전실-갱의실-전실)끼리는 이어야 한다 - 그건 통로니까.
    """
    res, dr = _placed()
    kind = {s.room_no: getattr(s, "kind", "room") for s in res.rooms}
    for d in dr.doors:
        ks = [kind[d.a], kind[d.b]]
        if "corridor" in ks:
            continue
        # 복도가 없는 문은 **경계 사슬 안쪽**이라야 한다
        assert set(ks) <= {"airlock", "gowning"}, (d.door_no, ks)
    # 작업실 둘을 직접 잇는 문은 하나도 없다
    assert not [d for d in dr.doors
                if kind[d.a] == "room" and kind[d.b] == "room"]


def test_경계_방은_문이_둘_이상이다():
    """**문이 하나면 들어가서 못 나온다.**

    경계 사슬(전실·갱의실)은 앞뒤가 다 뚫려야 통로 노릇을 한다.
    """
    res, dr = _placed()
    chain = [s.room_no for s in res.rooms
             if getattr(s, "kind", "") in ("airlock", "gowning")]
    assert chain
    for no in chain:
        n = sum(1 for d in dr.doors if no in (d.a, d.b))
        assert n >= 2, (no, n)


def test_복도가_한_줄로_이어진다():
    """**회귀 시험.** 구역마다 복도 y 를 따로 잡았더니 높이가 어긋났다.

    그러면 전실이 한쪽 복도에만 닿아서 문이 하나만 난다. 문 배치기가
    그 사실을 경고로 잡아 줘서 알았다 - **복도는 하나의 직선**이어야 한다.
    """
    res, dr = _placed()
    ys = {round(min(p[1] for p in s.polygon), 3)
          for s in res.rooms if getattr(s, "kind", "") == "corridor"}
    assert len(ys) == 1, ys
    assert not dr.warnings, dr.warnings


def test_장비가_들어가는_방은_문이_넓다():
    """900 문으로는 타정기가 안 들어간다."""
    res, dr = _placed()
    name = {s.room_no: s.name for s in res.rooms}
    w = {}
    for d in dr.doors:
        for no in (d.a, d.b):
            if name[no] in ("타정실", "혼합실", "칭량탈의실", "제조사무실"):
                w[name[no]] = d.width_mm
    assert w["타정실"] == WIDTH_EQUIPMENT_MM
    assert w["혼합실"] == WIDTH_EQUIPMENT_MM
    # 장비가 없는 방은 사람 문 폭이다. **다 넓히면 구분이 없어진다**
    assert w["제조사무실"] == WIDTH_NORMAL_MM
    # 경계에 놓인 탈의실은 에어락 폭을 쓴다(사람이 줄지어 지난다)
    assert w["칭량탈의실"] == WIDTH_AIRLOCK_MM


def test_문이_벽보다_넓어지지_않는다():
    """벽 길이를 넘는 문은 그릴 수 없다."""
    res, dr = _placed()
    poly = {s.room_no: s.polygon for s in res.rooms}
    for d in dr.doors:
        for no in (d.a, d.b):
            xs = [p[0] for p in poly[no]]
            ys = [p[1] for p in poly[no]]
            span = (max(xs) - min(xs)) if d.horizontal else (max(ys) - min(ys))
            assert d.width_mm <= span + 1.0, (d.door_no, no)


# ───────────────────────────── via_door 를 이제 안다
def test_인접쌍에_via_door_가_채워진다():
    """이것이 잠겨 있던 것이다. 예전엔 전부 None 이라 문 규칙이 판정을 못 했다."""
    res, dr = _placed()
    adj = to_adjacency(dr.doors, res.rooms)
    assert adj
    assert all(p.via_door is not None for p in adj)
    assert any(p.via_door for p in adj)


def test_벽만_맞댄_쌍도_남긴다():
    """빼 버리면 ADJ-001 이 '문 데이터가 없는 도면'으로 오해한다.

    같은 줄에 나란히 놓인 방들이 그렇다(칭량실 - 혼합실). 벽은 맞대지만
    문은 없다 - **오갈 수 없으니 동선 위반이 아니다.** 그 구분을 하려면
    쌍이 목록에 남아 있어야 한다.
    """
    seen_wall_only = False
    for c in ALL:
        res = place(parse_text(c.questionnaire))
        dr = place_doors(res.rooms)
        adj = to_adjacency(dr.doors, res.rooms)
        assert all(p.via_door is not None for p in adj), c.key
        seen_wall_only |= any(p.via_door is False for p in adj)
    # 시설에 따라 벽만 맞댄 쌍이 없을 수도 있다. **하나라도 있으면 남는지**를 본다
    assert seen_wall_only


def test_복도가_없으면_문을_지어내지_않는다():
    """격자 배치에는 복도가 없다.

    거기서 방끼리 아무 데나 문을 내면 **없는 동선을 지어내는 것**이 된다.
    """
    dr = place_doors(layout(parse_text(Q)))
    assert dr.doors == []
    assert any("복도가 없어" in w for w in dr.warnings)


# ───────────────────────────── 일람표
def test_문_일람표가_모르는_것을_빈칸으로_둔다():
    """**빈칸이 거짓말보다 낫다.** 종류를 지어내면 그대로 시공한다."""
    res, dr = _placed()
    rows = to_schedule(dr.doors, res.rooms)
    assert len(rows) == len(dr.doors)
    for r in rows:
        assert r["폭(mm)"] > 0
        assert r["종류"] is None
        assert r["재질"] is None
        assert r["인터락"] is None


def test_일람표에_방_이름이_들어간다():
    res, dr = _placed()
    rows = to_schedule(dr.doors, res.rooms)
    assert any("타정실" in r["위치"] for r in rows)
    assert all("↔" in r["위치"] for r in rows)


def test_문_번호가_겹치지_않는다():
    res, dr = _placed()
    nos = [d.door_no for d in dr.doors]
    assert len(nos) == len(set(nos))


def test_방이_없어도_터지지_않는다():
    dr = place_doors([])
    assert dr.doors == []


# ───────────────────────────── 열림 방향
#
# 근거가 둘이다. 1순위 피난(법규), 2순위 차압(발주처 지시).
# **부딪히면 피난이 이기고, 몇 개를 뒤집었는지 말해야 한다.**
def _with_stairs(q: str = Q):
    """계단까지 붙인 배치. **피난 문은 계단이 있어야 생긴다.**

    `pipeline.py` 가 하는 순서 그대로다 - 문을 놓고, 계단을 놓고, 다시 문.
    """
    from gxpai.generate.egress import place_stairs, to_shapes

    res = place(parse_text(q))
    shapes = list(res.rooms)
    eg = place_stairs(shapes, place_doors(shapes).doors)
    shapes = [*shapes, *to_shapes(eg)]
    return shapes


def test_조문_인용이_원문_그대로다():
    """**인용문을 지어내면 안 된다.**

    법제처 XML(`법령_산업안전보건기준에관한규칙.xml`,
    `법령_건축물의피난방화구조등의기준에관한규칙.xml`)에서 확인한 원문이다.
    누가 '읽기 좋게' 고치면 여기서 걸린다.
    """
    from gxpai.generate.doors import LAW_ESCAPE

    assert "비상구의 문은 피난 방향으로 열리도록 하고" in LAW_ESCAPE
    assert "실내에서 항상 열 수 있는 구조로 할 것" in LAW_ESCAPE
    assert "제17조제1항제4호" in LAW_ESCAPE
    assert "계단실로 통하는 출입구의 유효너비는 0.9미터 이상" in LAW_ESCAPE
    assert "피난의 방향으로 열 수 있는 것" in LAW_ESCAPE


def test_차압이_없으면_방향을_안_정한다():
    """**짐작으로 그리면 시공사가 그대로 단다.**

    지금 차압은 등급만 보고 배정한다. 그래서 등급이 같은 방-복도 문은
    차압이 0 이고 **방향을 정할 근거가 없다.** 0 을 '차이가 없으니 아무 쪽'
    으로 읽으면 안 된다 - 실제로는 실간차압이 있고 우리가 모를 뿐이다.
    """
    res, dr = _placed()
    grade = {s.room_no: s.grade for s in res.rooms}
    same = [d for d in dr.doors
            if d.leaf and grade[d.a] == grade[d.b]]
    assert same, "등급이 같은 문이 하나는 있어야 시험이 성립한다"
    for d in same:
        assert d.swing_toward is None, (d.door_no, d.swing_note)
        assert d.swing_basis == SWING_UNKNOWN
        assert "정하지 않았다" in d.swing_note


def test_차압이_있으면_고압에서_저압_쪽으로_연다():
    """발주처 지시다 - '바람은 높은 데서 낮은 데로 갈 거잖아요'.

    복도가 고압이면 문이 **방 안쪽으로** 열린다.
    """
    from gxpai.generate.assign import assign

    res, dr = _placed()
    pa = {a.room_no: a.pressure_pa for a in assign(res.rooms)}
    byp = [d for d in dr.doors if d.swing_basis == SWING_PRESSURE]
    assert byp, "차압으로 정한 문이 없다 - 시험이 아무것도 안 본다"
    for d in byp:
        other = d.a if d.swing_toward == d.b else d.b
        assert pa[d.swing_toward] < pa[other], (d.door_no, d.swing_note)
        assert "고압에서 저압" in d.swing_note


def test_피난문은_피난_방향으로_열린다():
    """계단으로 나가는 문은 **나가는 쪽**으로 연다. 조문이 그렇게 적혀 있다."""
    shapes = _with_stairs()
    kind = {s.room_no: getattr(s, "kind", "room") for s in shapes}
    dr = place_doors(shapes)
    esc = [d for d in dr.doors if SWING_ESCAPE == d.swing_basis]
    assert esc, "계단 문이 없다 - 계단이 안 놓였거나 문이 안 났다"
    for d in esc:
        assert kind[d.swing_toward] == "stair", (d.door_no, d.swing_toward)
        assert "제17조제1항제4호" in d.swing_note


def test_피난과_차압이_반대면_피난이_이기고_경고가_남는다():
    """**대표님이 '그럼 바꿔야지' 라고 하신 자리다.**

    봉쇄구역처럼 복도가 음압이면 차압은 문을 복도 쪽으로 열라고 한다.
    그런데 그 문이 계단으로 나가는 문이면 피난 방향은 반대다.
    **피난이 이긴다. 그리고 몇 개를 뒤집었는지 말한다** - 조용히 바꾸면
    상세설계자가 차압이 깨진 것을 모른다.
    """
    shapes = _with_stairs()
    kind = {s.room_no: getattr(s, "kind", "room") for s in shapes}
    plain = place_doors(shapes)
    door = next(d for d in plain.doors
                if kind[d.a] == "stair" or kind[d.b] == "stair")
    stair = door.a if kind[door.a] == "stair" else door.b
    other = door.b if stair == door.a else door.a

    # 계단 0Pa, 복도 -30Pa. 차압만 보면 **복도 쪽**으로 열려야 한다
    dr = place_doors(shapes, pressures={stair: 0.0, other: -30.0})
    got = next(x for x in dr.doors if x.door_no == door.door_no)
    assert got.swing_toward == stair          # 피난이 이겼다
    assert got.swing_basis == SWING_ESCAPE
    assert "차압은 반대였다" in got.swing_note
    assert "소방법" in got.swing_note          # 우선순위 근거를 적어 뒀다
    # **경고로 남는다.** 숫자까지 적는다
    hit = [w for w in dr.warnings if "반대인 문" in w]
    assert hit, dr.warnings
    assert "1개" in hit[0]

    # 반대로 계단이 저압이면 차압과 피난이 같은 쪽이라 경고가 없다
    ok = place_doors(shapes, pressures={stair: 0.0, other: 30.0})
    assert not [w for w in ok.warnings if "반대인 문" in w]


def test_문짝이_없으면_방향도_없다():
    """복도가 꺾이는 곳은 **문이 아니다.** 열고 닫을 것이 없다."""
    dr = place_doors(_with_stairs(Q))
    for d in dr.doors:
        if not d.leaf:
            assert d.swing_toward is None
            assert d.swing_basis == SWING_UNKNOWN


def test_발주처가_준_차압이_배정값을_이긴다():
    """대표님 말씀 그대로다 - '이렇게 지정을 해주면 알아서 지가 문을 그려야 돼'.

    배정값은 등급만 보고 만든 **제안**이다. 발주처가 실간차압을 주면
    그것이 이겨야 하고, 출처가 산출물에 남아야 한다.
    """
    res, dr = _placed()
    d = next(x for x in dr.doors if x.leaf and x.swing_basis == SWING_UNKNOWN)
    assert "등급 계단 배정" in " ".join(dr.swing_notes)

    fixed = place_doors(res.rooms, pressures={d.a: 30.0, d.b: 15.0})
    got = next(x for x in fixed.doors if x.door_no == d.door_no)
    assert got.swing_toward == d.b            # 고압 -> 저압
    assert got.swing_basis == SWING_PRESSURE
    assert "발주처 지정" in got.swing_note


def test_방향_집계가_남는다():
    """**몇 개를 못 정했는지 세서 알린다.** 미정을 숨기면 0건이 거짓말이 된다."""
    dr = place_doors(_with_stairs())
    line = dr.swing_notes[0]
    assert "미정" in line
    n = {SWING_ESCAPE: 0, SWING_PRESSURE: 0, SWING_UNKNOWN: 0}
    for d in dr.doors:
        n[d.swing_basis] += 1
    assert sum(n.values()) == len(dr.doors)
    assert f"피난 {n[SWING_ESCAPE]}개" in line
    assert f"차압 {n[SWING_PRESSURE]}개" in line


def test_일람표에_열림방향과_근거가_들어간다():
    """미정은 **빈칸**이다. 대신 왜 미정인지가 적힌다."""
    res, dr = _placed()
    rows = to_schedule(dr.doors, res.rooms)
    by_no = {d.door_no: d for d in dr.doors}
    for r in rows:
        d = by_no[r["번호"]]
        assert r["방향근거"]
        if d.swing_basis == SWING_UNKNOWN:
            assert r["열림방향"] is None
            assert r["방향판단"] == "미정"
        else:
            assert r["열림방향"] and r["열림방향"].endswith("쪽")


def test_모든_시설에서_방향이_근거_없이_채워지지_않는다():
    """**회귀 시험.** 근거와 방향은 한 몸이다.

    `swing_toward` 가 있는데 `swing_basis` 가 `unknown` 이면 그건
    지어낸 방향이다. 반대로 근거가 있는데 방향이 없어도 앞뒤가 안 맞는다.
    """
    for c in ALL:
        dr = place_doors(_with_stairs(c.questionnaire))
        for d in dr.doors:
            assert (d.swing_toward is None) == (d.swing_basis == SWING_UNKNOWN), (
                c.key, d.door_no, d.swing_basis, d.swing_toward)
            if d.swing_toward:
                assert d.swing_toward in (d.a, d.b)
                assert d.swing_note


# ───────────────────────────── 문이 열어 준 규칙
def test_ADJ_002_가_이제_판정한다():
    """**0건이 '규칙이 안 돌았다'인지 확인한다.**

    ADJ-002 는 `via_door=True` 인 쌍만 본다. 문이 없으면 조용히 0건이고,
    그 0건이 '우회로가 없다'로 읽히면 안 된다. 문을 놓았으니 이제 돈다 -
    **전실 이름을 관문이 아닌 것으로 바꾸면 울어야** 한다.
    """
    from gxpai.generate.assign import assign
    from gxpai.generate.pipeline import DEFAULT_RULE_CFG, default_rules
    from gxpai.generate.selfcheck import run as sc_run
    from gxpai.scenario.cases import OSD

    res = place(parse_text(OSD.questionnaire))
    dr = place_doors(res.rooms)
    pairs = to_adjacency(dr.doors, res.rooms)

    ok = sc_run(res.rooms, default_rules(), DEFAULT_RULE_CFG,
                assigns=assign(res.rooms), pairs=pairs)
    assert "ADJ-002" not in {v["rule_id"] for v in ok.violations}

    # 전실을 관문이 아닌 이름으로 바꾼다. 그러면 청정구역이 그냥 뚫린다
    for s in res.rooms:
        if getattr(s, "kind", "") == "airlock":
            s.name = s.name.replace("전실", "통로")
    bad = sc_run(res.rooms, default_rules(), DEFAULT_RULE_CFG,
                 assigns=assign(res.rooms), pairs=pairs)
    assert "ADJ-002" in {v["rule_id"] for v in bad.violations}


def test_FD_001_도_이제_판정한다():
    """식당이 작업실과 문으로 직결되면 울어야 한다.

    예전엔 `via_door` 가 전부 None 이라 규칙이 판정 자체를 못 했다.
    지금 0건인 것은 **CSP 가 식당을 NC 복도에, 작업실을 CNC 복도에 붙이고
    사이에 전실을 넣었기 때문**이다. 규칙이 안 도는 0건과 구분해야 한다.
    """
    from gxpai.compliance.checks import fd_001
    from gxpai.compliance.checks._model import AdjPair
    from gxpai.generate.selfcheck import to_room_views
    from gxpai.scenario.cases import HEALTH_FOOD

    res = place(parse_text(HEALTH_FOOD.questionnaire))
    dr = place_doors(res.rooms)
    pairs = to_adjacency(dr.doors, res.rooms)
    views = to_room_views(res.rooms)
    cfg = HEALTH_FOOD.rule_cfg["FD-001"]

    # 규칙에 들어갈 재료가 실제로 있다. **없으면 0건이 아무 뜻도 없다**
    assert sum(1 for p in pairs if p.via_door) >= 5
    assert not fd_001.evaluate(pairs, views, cfg)

    # 식당과 작업실을 문으로 직결한다 -> 울어야 한다
    no = {s.name: s.room_no for s in res.rooms}
    direct = [*pairs, AdjPair(a=no["식당"], b=no["내포장실"], via_door=True)]
    assert fd_001.evaluate(direct, views, cfg)
