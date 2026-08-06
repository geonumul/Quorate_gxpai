# -*- coding: utf-8 -*-
"""**위반 0건이 "볼 것이 없었다" 인지 "봤는데 통과" 인지 가른다.**

실제 발주처 질의서로 돌렸을 때 위반 0건이 나왔는데 뜯어 보니
켠 규칙 4개 중 둘은 **볼 것이 아예 없었다.**

    ADJ-007  이 배치에 NC 방이 0개다. 검사 대상이 없다
    ADJ-001  등급이 D(rank2)와 CNC(rank1) 둘뿐이라 점프가 최대 1.
             `max_jump=1` 이니 **구조적으로 위반이 나올 수 없다**

그런데 산출물은 "판정한 규칙 전부 통과" 라고 적었다.
**0건은 "규칙 4개를 통과했다"가 아니라 "규칙 1개가 봤다"에 가까웠다.**
"""
from __future__ import annotations

from gxpai.generate.selfcheck import SelfCheckResult, _scope_of
from gxpai.compliance.checks._model import AdjPair, RoomView

RANK = {"A": 5, "B": 4, "C": 3, "D": 2, "CNC": 1, "NC": 0}


def _v(no, grade, pa=None):
    return RoomView(room_no=no, name=f"{no}실", grade=grade, pressure_pa=pa)


def test_등급_폭이_좁으면_ADJ001은_볼_것이_없다():
    """D 와 CNC 둘뿐이면 점프가 최대 1. `max_jump=1` 이라 위반이 안 난다."""
    views = [_v("1", "D"), _v("2", "CNC"), _v("3", "D")]
    pairs = [AdjPair(a="1", b="2"), AdjPair(a="2", b="3")]
    assert _scope_of("ADJ-001", pairs, views,
                     {"grade_rank": RANK, "max_jump": 1}) == 0
    # A 가 끼면 폭이 벌어져 볼 것이 생긴다
    views2 = [*views, _v("4", "A")]
    pairs2 = [*pairs, AdjPair(a="3", b="4")]
    assert _scope_of("ADJ-001", pairs2, views2,
                     {"grade_rank": RANK, "max_jump": 1}) > 0


def test_NC방이_없으면_ADJ007은_볼_것이_없다():
    views = [_v("1", "D"), _v("2", "CNC")]
    pairs = [AdjPair(a="1", b="2")]
    cfg = {"clean_grades": ["D"], "outside_grades": ["NC"]}
    assert _scope_of("ADJ-007", pairs, views, cfg) == 0
    # NC 를 붙이면 볼 것이 생긴다
    assert _scope_of("ADJ-007", [*pairs, AdjPair(a="1", b="3")],
                     [*views, _v("3", "NC")], cfg) == 1


def test_문이_없으면_ADJ002는_볼_것이_없다():
    views = [_v("1", "D"), _v("2", "D")]
    assert _scope_of("ADJ-002", [AdjPair(a="1", b="2")], views, {}) == 0
    assert _scope_of("ADJ-002", [AdjPair(a="1", b="2", via_door=True)],
                     views, {}) == 1


def test_압력이_없으면_PRES002는_볼_것이_없다():
    assert _scope_of("PRES-002", [AdjPair(a="1", b="2")],
                     [_v("1", "D"), _v("2", "D")], {}) == 0
    assert _scope_of("PRES-002", [AdjPair(a="1", b="2")],
                     [_v("1", "D", 10.0), _v("2", "D", 0.0)], {}) == 1


def test_모르는_규칙은_0이_아니라_None():
    """**0 은 '볼 것이 없었다' 는 강한 말이다.** 셈하는 법을 모르면 `None` 이다."""
    assert _scope_of("EGR-001", [], [], {}) is None
    assert _scope_of("무슨규칙", [], [], {}) is None


def test_볼_것이_없었던_규칙을_통과라고_말하지_않는다():
    r = SelfCheckResult(rooms=10, pairs=9, violations=[], blocked=[],
                        scope={"ADJ-001": 0, "ADJ-007": 0,
                               "ADJ-002": 12, "PRES-002": 30})
    assert r.blind() == ["ADJ-001", "ADJ-007"]
    v = r.verdict()
    assert "볼 것이 없었다" in v
    assert "실제로 판정한 규칙은 2개" in v
    assert v != "판정한 규칙 전부 통과"


def test_다_봤으면_전부_통과라고_말한다():
    r = SelfCheckResult(rooms=10, pairs=9, violations=[], blocked=[],
                        scope={"ADJ-002": 12, "PRES-002": 30})
    assert r.blind() == []
    assert r.verdict() == "판정한 규칙 전부 통과"


def test_모르는_것은_볼_것이_없었다로_세지_않는다():
    r = SelfCheckResult(rooms=1, pairs=0, violations=[], blocked=[],
                        scope={"EGR-001": None, "ADJ-002": 3})
    assert r.blind() == []          # None 은 0 이 아니다
    assert r.verdict() == "판정한 규칙 전부 통과"
