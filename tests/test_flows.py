"""동선 9종 시험.

동선도는 **그려 봐야 보이는 결함**을 드러낸다. 실제로 두 개를 잡았다.
    사람이 갱의실을 안 지나고 무균실에 닿았다 (규칙은 안 울었다)
    물건이 갱의실을 지나갔다 (인원 에어락과 자재 에어락을 안 나눠서)
"""
from __future__ import annotations

from gxpai.generate.csp import place
from gxpai.generate.doors import place_doors
from gxpai.generate.flows import (
    FLOWS,
    build_flows,
    crossings,
    gowning_bypass,
)
from gxpai.ingest.questionnaire import parse_text
from gxpai.scenario.cases import ALL, HEALTH_FOOD, OSD, STERILE


def _run(case):
    res = place(parse_text(case.questionnaire))
    dr = place_doors(res.rooms)
    return res, dr, build_flows(res.rooms, dr.doors)


def _names(shapes, path):
    n = {s.room_no: s.name for s in shapes}
    return [n[x] for x in path]


def test_동선이_아홉_종류_정의돼_있다():
    assert len(FLOWS) == 9
    assert len({f.key for f in FLOWS}) == 9
    assert len({f.layer for f in FLOWS}) == 9


def test_동선마다_왜_보는지_적혀_있다():
    """근거 없는 동선은 우리가 지어낸 것이다."""
    for f in FLOWS:
        assert f.why.strip(), f.key


# ───────────────────────────── 그려 봐야 보이는 것
def test_인동선이_갱의실을_지난다():
    """**이것이 동선도를 그리는 이유다.**

    처음엔 갱의실을 복도 옆 일반실로 놨다. 그랬더니 사람이
    `탈의실 -> 복도 -> 전실 -> 복도 -> 무균실` 로 갱의를 건너뛰었다.
    ADJ-002 는 전실도 관문으로 치니 **울지 않았다** - 규칙은 통과하는데
    도면은 틀린 것이다. 갱의실을 구역 경계로 옮겨 고쳤다.
    """
    for c in ALL:
        res, _dr, fr = _run(c)
        person = [f for f in fr.flows if f.key == "person"]
        assert person, f"{c.key}: 인동선이 아예 없다"
        names = _names(res.rooms, person[0].path)
        assert any("갱의" in n for n in names), (c.key, names)


def test_인동선이_없으면_우회_없음이라_하지_않는다():
    """**0건이 두 가지 뜻을 가지면 안 된다.**

    갱의실을 경계로 옮겼을 때 동선 생성기가 그 방을 못 찾아 인동선이 통째로
    사라졌는데, 우회 검사가 빈 목록을 돌려줘 통과처럼 보였다.
    """
    out = gowning_bypass([], [])
    assert out
    assert "아예 없다" in out[0]["무엇이"]


def test_물건이_갱의실을_지나지_않는다():
    """인원 에어락과 자재 에어락을 안 나누면 원자재가 갱의실을 통과한다."""
    for c in ALL:
        res, _dr, fr = _run(c)
        for f in fr.flows:
            if f.key == "person":
                continue
            names = _names(res.rooms, f.path)
            assert not any("갱의" in n for n in names), (c.key, f.key, names)


def test_사람이_자재전실로_들어가지_않는다():
    """자재 갈래로 들어가면 갱의를 건너뛴다."""
    for c in ALL:
        res, _dr, fr = _run(c)
        person = [f for f in fr.flows if f.key == "person"]
        if not person:
            continue
        names = _names(res.rooms, person[0].path)
        assert not any("자재전실" in n for n in names), (c.key, names)


def test_출발점이_도착점이_되지_않는다():
    """`칭량갱의실` 은 '칭량'을 품고 있어 인동선의 도착지로 잡혔다.

    갱의실에 도착하는 인동선이 나왔다. 낱말이 겹치면 출발 쪽이 이긴다.
    """
    res, _dr, fr = _run(OSD)
    person = next(f for f in fr.flows if f.key == "person")
    end = _names(res.rooms, person.path)[-1]
    assert "갱의" not in end and "탈의" not in end


def test_인동선은_가장_바깥에서_시작한다():
    """탈의실이 있으면 거기서 출발한다. 갱의실에서 시작하면 사슬이 잘린다."""
    res, _dr, fr = _run(STERILE)
    person = next(f for f in fr.flows if f.key == "person")
    assert "탈의" in _names(res.rooms, person.path)[0]


# ───────────────────────────── 없는 것을 냈다고 하지 않는다
def test_못_낸_동선은_이유를_적는다():
    """빈 시트를 내면 '동선을 냈다'로 읽힌다."""
    _res, _dr, fr = _run(OSD)
    assert fr.missing
    for title, why in fr.missing:
        assert title and why.strip()


def test_비상탈출동선은_아직_못_낸다():
    """외부 출구를 안 만든다. **못 내는 것을 냈다고 하지 않는다.**"""
    for c in ALL:
        _res, _dr, fr = _run(c)
        assert "escape" not in {f.key for f in fr.flows}
        assert any("비상탈출" in t for t, _ in fr.missing)


def test_낸_동선과_못_낸_동선을_합치면_아홉이다():
    """한 종류가 두 칸에 들어가거나 빠지면 셈이 안 맞는다."""
    for c in ALL:
        _res, _dr, fr = _run(c)
        assert len(fr.flows) + len(fr.missing) == len(FLOWS), c.key


def test_문이_없으면_동선이_없다():
    """문 그래프 위의 경로다. 문이 없으면 길이 없다."""
    res = place(parse_text(OSD.questionnaire))
    fr = build_flows(res.rooms, [])
    assert not fr.flows
    assert len(fr.missing) == len(FLOWS)


def test_경로가_최단이라는_사실을_적는다():
    """**최단이라는 이유로 옳다고 말하지 않는다.** 폐기물은 일부러 돌린다."""
    _res, _dr, fr = _run(HEALTH_FOOD)
    assert fr.flows
    for f in fr.flows:
        assert f.basis == "최단경로"


# ───────────────────────────── 교차
def test_교차는_위반이_아니라_확인_대상이다():
    """시간분리로 푸는 설계가 있다. 우리가 단정하면 거짓 위반이다."""
    _res, _dr, fr = _run(OSD)
    for x in crossings(fr.flows):
        assert "곧 위반은 아니다" in x["판단"]


# ───────────────────────────── 점검표와 어긋나지 않나
def test_점검표_동선_레이어가_생성기와_맞는다():
    """**한쪽만 고치면 조용히 어긋난다.**

    점검표가 없는 레이어를 찾으면 영원히 '못 냄'이고, 우리는 이미 그리고
    있는데 못 낸다고 보고하게 된다.
    """
    from gxpai.scenario.grade import _FLOW_LAYERS

    assert set(_FLOW_LAYERS.values()) == {f.layer for f in FLOWS}
