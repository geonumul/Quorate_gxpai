"""피난 계단 시험.

계단이 없으면 비상탈출동선도 EGR-001 도 못 돈다. 그 0건은 '안전하다'가
아니라 '못 쟀다'였다.
"""
from __future__ import annotations

from gxpai.generate.csp import place
from gxpai.generate.doors import place_doors
from gxpai.generate.egress import (
    TRAVEL_LIMIT_FIREPROOF_MM,
    TRAVEL_LIMIT_MM,
    place_stairs,
    to_shapes,
)
from gxpai.ingest.questionnaire import parse_text
from gxpai.scenario.cases import ALL, HEALTH_FOOD, OSD


def _run(case=OSD, max_row_mm=None, **kw):
    res = (place(parse_text(case.questionnaire)) if max_row_mm is None
           else place(parse_text(case.questionnaire), max_row_mm=max_row_mm))
    dr = place_doors(res.rooms)
    return res, dr, place_stairs(res.rooms, dr.doors, **kw)


def _bbox(poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def test_줄마다_빈_끝에_계단이_난다():
    """양 끝 둘로는 접힌 배치를 못 감당한다.

    아래 줄에서 끝 계단까지 가려면 꺾어 올라갔다 다시 내려와야 한다.
    그래서 **줄이 늘면 계단도 는다.** 다만 기준을 맞추면 멈춘다.
    """
    for c in ALL:
        _res, _dr, eg = _run(c)
        assert 2 <= len(eg.stairs) <= 6, (c.key, len(eg.stairs))


def test_계단이_방과_겹치지_않는다():
    """**회귀 시험.** 처음엔 '먼 방 근처'에 놨더니 건물 한가운데라 겹쳤다.

    겹친 도면은 도면이 아니다.
    """
    for c in ALL:
        res, _dr, eg = _run(c)
        for st in to_shapes(eg):
            a = _bbox(st.polygon)
            for r in res.rooms:
                b = _bbox(r.polygon)
                ox = min(a[2], b[2]) - max(a[0], b[0])
                oy = min(a[3], b[3]) - max(a[1], b[1])
                assert ox <= 1.0 or oy <= 1.0, (c.key, st.name, r.name)


def test_기본은_30m_엄한_쪽이다():
    """**내화구조인지 모른다.** 모르면 엄한 쪽을 쓴다."""
    _res, _dr, eg = _run()
    assert eg.limit_mm == TRAVEL_LIMIT_MM
    assert any("엄한 쪽" in n for n in eg.notes)


def test_내화구조면_50m_로_완화된다():
    """건축법시행령 제34조 1항 괄호. 발주처가 알려 주면 바뀐다."""
    _res, _dr, eg = _run(fireproof=True)
    assert eg.limit_mm == TRAVEL_LIMIT_FIREPROOF_MM
    _res2, _dr2, strict = _run()
    # 완화하면 기준을 넘는 방이 줄거나 같다
    assert len(eg.far_rooms) <= len(strict.far_rooms)


def test_기준을_넘는_방을_숨기지_않는다():
    """**계단을 더 놓아 가리지 않는다.** 그 수가 곧 '배치가 너무 길다'는 뜻이다."""
    _res, _dr, eg = _run(OSD)
    assert eg.far_rooms
    for f in eg.far_rooms:
        assert f["하한거리(m)"] > f["기준(m)"]
        assert "하한으로도" in f["판단"]
    assert any("배치가 아직 길다" in n for n in eg.notes)


def test_짧은_시설은_기준을_만족한다():
    """무조건 위반을 내는 것이 아니라는 확인. 안 그러면 경고가 무의미해진다."""
    _res, _dr, eg = _run(HEALTH_FOOD)
    assert eg.far_rooms == []


def test_하한임을_밝힌다():
    """실제 보행거리는 이보다 길다. 계단 수는 **최소치**다."""
    _res, _dr, eg = _run()
    assert any("최소치" in n for n in eg.notes)


def test_계단_크기를_정하지_않는다():
    """직통계단인지 특별피난계단인지는 **층수와 용도가 정한다.**"""
    _res, _dr, eg = _run()
    assert any("층수와 용도가 정한다" in n for n in eg.notes)


def test_복도가_없으면_계단을_안_놓는다():
    """격자 배치에는 복도가 없다. 자리를 못 정하면 안 놓는다."""
    from gxpai.generate.layout_grid import layout

    shapes = layout(parse_text(OSD.questionnaire))
    eg = place_stairs(shapes, [])
    assert eg.stairs == []
    assert any("복도가 없어" in n for n in eg.notes)


def test_빈_입력도_터지지_않는다():
    assert place_stairs([], []).stairs == []


# ───────────────────────────── 계단이 열어 준 것
def test_비상탈출동선이_나온다():
    """계단이 도착지다. 없으면 그 한 장이 영원히 '못 냄'이었다."""
    from gxpai.generate.flows import build_flows

    for c in ALL:
        res, dr, eg = _run(c)
        shapes = [*res.rooms, *to_shapes(eg)]
        dr2 = place_doors(shapes)
        fr = build_flows(shapes, dr2.doors)
        assert "escape" in {f.key for f in fr.flows}, c.key


def test_비상문은_들어오는_문이_아니다():
    """**청정복도에서 계단으로 나가는 문**을 보통 문으로 세면

    ADJ-002 가 "갱의 없이 청정구역에 들어갈 수 있다"고 운다. 비상문은
    경보가 달리고 한 방향이라 평상시 출입 동선이 아니다.
    그 가정을 문 일람표에 **요구로 적는다** - 그렇게 시공되지 않으면 깨진다.
    """
    from gxpai.generate.doors import to_adjacency, to_schedule

    res, _dr, eg = _run()
    shapes = [*res.rooms, *to_shapes(eg)]
    dr = place_doors(shapes)
    emer = [d for d in dr.doors if d.emergency]
    assert emer
    for d in emer:
        assert "비상 전용 문이라야 한다" in d.reason

    # 비상문 쌍은 `via_door=True` 로 세지 않는다
    pairs = {frozenset((p.a, p.b)): p.via_door for p in to_adjacency(dr.doors, shapes)}
    for d in emer:
        assert pairs.get(frozenset((d.a, d.b))) is not True

    # 그런데 **일람표에는 남는다.** 숨기면 시공자가 모른다
    rows = to_schedule(dr.doors, shapes)
    assert any(r["비상전용"] for r in rows)


def test_접으면_보행거리가_좋아진다():
    """**접기 전후를 수로 대조한다.**

    내용고형제 D 구역이 13실 = 7칸 = 46m 짜리 일자 복도였다. 복도 끝 계단까지
    45m 라 건축법 30m 를 못 맞췄다. 접어서 29m 두 줄로 나눴다.

    접는 것만으로는 부족했다. 아래 줄이 끝 계단에서 더 멀어져 **한때 더
    나빠졌다**(10 -> 12). 줄마다 계단을 놓고, 복도끼리 이어 주고 나서야 풀렸다.
    """
    _r1, _d1, flat = _run(OSD, max_row_mm=0.0)          # 안 접은 것
    _r2, _d2, folded = _run(OSD)                        # 접은 것
    assert len(folded.far_rooms) < len(flat.far_rooms)
    assert len(folded.far_rooms) == 3


def test_접으면_복도가_짧아진다():
    """길이가 원인이었으니 길이로 확인한다."""
    def longest(mr):
        res = place(parse_text(OSD.questionnaire), max_row_mm=mr)
        return max((max(p[0] for p in s.polygon) - min(p[0] for p in s.polygon)
                    for s in res.rooms if getattr(s, "kind", "") == "corridor"),
                   default=0.0)

    assert longest(36_000.0) < longest(0.0) * 0.75
