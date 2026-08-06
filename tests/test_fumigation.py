"""훈증구역. **Grade B 가 대상이고, 훈증은 벽체 사양을 바꾼다.**"""
from __future__ import annotations

import pytest

from gxpai.generate.fumigation import build, to_table


class _S:
    def __init__(self, no, name, grade, kind="room"):
        self.room_no, self.name, self.grade, self.kind = no, name, grade, kind


def _kinds(rooms):
    return {z.room_name: z.kind for z in build(rooms).zones}


def test_GradeB_이상은_필수다():
    """1068 A02 가 등급 정의에 `Grade B(과산화수소 훈증구역)` 이라 붙여 놓았다."""
    got = _kinds([_S("1", "무균충전실", "B"), _S("2", "무균조제실", "A")])
    assert got == {"무균충전실": "vhp", "무균조제실": "vhp"}


def test_그_아래는_대상이_아니다():
    assert _kinds([_S("1", "칭량실", "D"), _S("2", "포장실", "C")]) == {}


def test_생물학적_취급은_선택이다():
    """범례가 **`Option`** 이라고 적었다. 필수로 굳히면 안 된다."""
    got = build([_S("1", "세포배양실", "C")])
    assert got.zones[0].kind == "vhp_option"
    assert "Option" in got.zones[0].basis


def test_필수와_선택을_한_칸에_안_담는다():
    """한 칸에 담으면 '할 수도 있는 것'이 '하는 것'으로 굳는다."""
    r = build([_S("1", "무균충전실", "B"), _S("2", "세포배양실", "C")])
    assert {z.kind for z in r.zones} == {"vhp", "vhp_option"}


def test_선택은_우리가_정한_것이_아니라고_적는다():
    r = build([_S("1", "세포배양실", "C")])
    assert any("우리가 정한 것이 아니다" in n for n in r.notes)


def test_훈증은_벽체_사양을_바꾼다():
    """1068 A09 - 훈증구역의 클린판넬은 훈증에 적합한 규격을 적용하여야 한다."""
    t = to_table(build([_S("1", "무균충전실", "B")]))
    assert t["벽체 사양 영향"]["방"] == ["1"]
    assert "클린판넬" in t["벽체 사양 영향"]["근거"]


def test_그_규격이_무엇인지는_안_정한다():
    """판넬 제조사와 발주처가 정한다."""
    t = to_table(build([_S("1", "무균충전실", "B")]))
    assert t["벽체 사양 영향"]["규격"] is None


def test_선택_대상은_벽체_영향에_안_넣는다():
    """할지 안 할지 모르는데 벽 규격을 바꾸라고 하면 안 된다."""
    r = build([_S("1", "세포배양실", "C")])
    assert r.wall_impact == []


def test_장비_자리를_안_정한다():
    r = build([_S("1", "무균충전실", "B")])
    assert any("VHP Generator" in n and "안 정했다" in n for n in r.notes)


def test_B가_없는_시설은_0건이_정상이다():
    """내용고형제는 보통 그렇다. **그래도 그렇게 적어 준다.**"""
    r = build([_S("1", "칭량실", "D")])
    assert r.zones == []
    assert any("내용고형제는 보통 그렇다" in n for n in r.notes)


def test_등급표에_기준_등급이_없으면_판정_안_한다():
    """**통과가 아니다.** 훈증은 등급으로 정해지는데 그 등급을 모른다."""
    r = build([_S("1", "무균실", "B")], rank={"D": 2})
    assert r.zones == []
    assert any("통과가 아니다" in n for n in r.notes)


@pytest.mark.parametrize("n", ["패스박스", "P/B 600*600", "Pass Through"])
def test_패스박스도_훈증_대상이다(n):
    """범례가 '청정실 **및 Pass Box** 훈증' 이라 적었다."""
    class _O:
        def __init__(self, label):
            self.raw_label, self.kind, self.room_a = label, "", "R1"
    r = build([_S("1", "무균충전실", "B")], openings=[_O(n)])
    assert r.pass_boxes == ["R1"]
