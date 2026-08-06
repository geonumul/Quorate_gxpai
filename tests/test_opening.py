"""OPN-001 / OPN-002 시험 - 개구부(패스박스, 패스스루) 규칙.

시험값은 도면 범례에서 온 것이다.
    1116 CD-C6-1F-009 / 1010 3F-009  "Interlock device should be necessarily
                                      installed in pass box."
    1068 A02  "Pass Box(P/B)의 설계는 인접한 청정실의 높은 청정도 등급을 따른다"
              "청정구역(Grade B, C & D)에 설치되는 Pass Box에는 HEPA Filter 설치"
"""
from __future__ import annotations

from gxpai.compliance.checks import opn_001, opn_002
from gxpai.compliance.checks._model import OpeningView, RoomView

RANK = {"A": 5, "B": 4, "C": 3, "D": 2, "CNC": 1, "NC": 0}
CFG2 = {"grade_rank": RANK, "hepa_required_grades": ["B", "C", "D"]}


def PB(**kw):
    kw.setdefault("kind", "pass_box")
    return OpeningView(**kw)


def R(no, grade):
    return RoomView(room_no=no, name=no, grade=grade)


# ────────────────────────────────────────────── OPN-001 인터락
def test_패스박스에_인터락이_없으면_위반():
    out = opn_001.evaluate([PB(room_a_no="101", room_b_no="102",
                               has_interlock=False)], {})
    assert len(out) == 1
    assert out[0]["severity"] == "major"
    assert "인터락" in out[0]["message"]


def test_인터락이_있으면_통과():
    assert opn_001.evaluate([PB(room_a_no="101", has_interlock=True)], {}) == []


def test_인터락_도면이_없으면_판정하지_않는다():
    """None 은 '없다'가 아니라 '인터락 도면 자체가 없다'다.

    이 둘을 섞으면 인터락 도면을 안 받은 시설에서 패스박스 개수만큼
    거짓 위반이 쏟아진다.
    """
    assert opn_001.evaluate([PB(room_a_no="101", has_interlock=None)], {}) == []


def test_패스스루도_대상이다():
    out = opn_001.evaluate([OpeningView(kind="pass_through", room_a_no="101",
                                        has_interlock=False)], {})
    assert len(out) == 1


def test_마우스홀과_장비반입판넬은_대상이_아니다():
    """컨베이어 구멍과 벽 판넬에는 문이 둘 있지 않다."""
    ops = [OpeningView(kind="mouse_hole", room_a_no="101", has_interlock=False),
           OpeningView(kind="equipment_panel", room_a_no="101",
                       has_interlock=False),
           OpeningView(kind="door", room_a_no="101", has_interlock=False)]
    assert opn_001.evaluate(ops, {}) == []


def test_경보가_없다고_적히면_확인요청():
    out = opn_001.evaluate([PB(room_a_no="101", has_interlock=True,
                               alarm_kind="none")], {})
    assert len(out) == 1
    assert out[0]["severity"] == "minor"


def test_경보를_모르면_아무_말도_하지_않는다():
    out = opn_001.evaluate([PB(room_a_no="101", has_interlock=True,
                               alarm_kind=None)], {})
    assert out == []


def test_개구부가_하나도_없으면_0건():
    """추출기가 아직 없다. 빈 목록은 '위반 없음'이 아니라 '판정 불가'다.

    규칙은 조용히 0건을 낸다. 그 해석은 보고서 쪽 몫이다.
    """
    assert opn_001.evaluate([], {}) == []


# ────────────────────────────────────────────── OPN-002 등급 상속
ROOMS = [R("101", "B"), R("102", "C"), R("103", "CNC")]


def test_패스박스는_인접_상위_등급을_따른다():
    # B 와 C 사이 -> B 여야 한다
    ok = opn_002.evaluate([PB(room_a_no="101", room_b_no="102", grade="B")],
                          ROOMS, CFG2)
    assert ok == []
    bad = opn_002.evaluate([PB(room_a_no="101", room_b_no="102", grade="C")],
                           ROOMS, CFG2)
    assert len(bad) == 1
    assert bad[0]["evidence"]["required_grade"] == "B"


def test_등급이_안_적힌_패스박스는_판정하지_않는다():
    """인접 상위로 채워 넣으면 **항상 통과**가 된다. 그러면 규칙이 없는 것과 같다."""
    assert opn_002.evaluate([PB(room_a_no="101", room_b_no="102", grade=None)],
                            ROOMS, CFG2) == []


def test_이웃_등급을_모르면_판정하지_않는다():
    rooms = [R("101", None), R("102", None)]
    assert opn_002.evaluate([PB(room_a_no="101", room_b_no="102", grade="C")],
                            rooms, CFG2) == []


def test_서열을_모르면_판정하지_않는다():
    assert opn_002.evaluate([PB(room_a_no="101", room_b_no="102", grade="C")],
                            ROOMS, {}) == []


def test_전실_규칙과_같은_함수를_쓴다():
    """규칙이 둘로 갈라져 서로 다른 방향으로 흐르면 안 된다.

    `_airlock.grade_of_anteroom` 은 rank 가 **클수록 상위**다.
    여기서 반대로 계산하면 CNC 를 요구하게 된다.
    """
    out = opn_002.evaluate([PB(room_a_no="102", room_b_no="103", grade="CNC")],
                           ROOMS, CFG2)
    assert len(out) == 1
    assert out[0]["evidence"]["required_grade"] == "C"      # CNC 가 아니다


def test_청정구역_패스박스에_HEPA_가_없으면_위반():
    out = opn_002.evaluate([PB(room_a_no="101", room_b_no="102",
                               grade="B", has_hepa=False)], ROOMS, CFG2)
    assert len(out) == 1
    assert "HEPA" in out[0]["message"]


def test_HEPA_를_모르면_말하지_않는다():
    out = opn_002.evaluate([PB(room_a_no="101", room_b_no="102",
                               grade="B", has_hepa=None)], ROOMS, CFG2)
    assert out == []


def test_비청정구역_패스박스는_HEPA_를_요구하지_않는다():
    """1068 은 'Grade B, C & D 에 설치되는 Pass Box' 라고 범위를 적는다."""
    rooms = [R("103", "CNC"), R("104", "NC")]
    out = opn_002.evaluate([PB(room_a_no="103", room_b_no="104",
                               grade="CNC", has_hepa=False)], rooms, CFG2)
    assert out == []
