"""ADJ-007 시험 - Grade D 와 NC 사이에 CNC 완충구역이 있어야 한다.

근거: `6. 내용고형제_건축도면.pdf` 청정도 범례
    Grade "E" / Grade "F" 둘 다 "NC구역과 접한 Grade D구역의 **완충구역**"
"""
from __future__ import annotations

from gxpai.compliance.checks import adj_007
from gxpai.compliance.checks._model import AdjPair, RoomView

CFG = {"clean_grades": ["D"], "outside_grades": ["NC"]}


def R(no, name, grade):
    return RoomView(room_no=no, name=name, grade=grade)


def test_D_와_NC_가_직접_맞닿으면_위반():
    rooms = [R("101", "(N)타정1실", "D"), R("102", "일반복도", "NC")]
    out = adj_007.evaluate([AdjPair(a="101", b="102")], rooms, CFG)
    assert len(out) == 1
    assert out[0]["severity"] == "major"
    assert "완충구역" in out[0]["message"]
    assert "보류" in out[0]["evidence"]["판단"]


def test_사이에_CNC_가_있으면_통과():
    """D - CNC - NC 는 완충이 있다. 인접쌍은 (D,CNC) 와 (CNC,NC) 뿐이다."""
    rooms = [R("101", "(N)타정1실", "D"), R("102", "일반복도", "CNC"),
             R("103", "사무실", "NC")]
    adj = [AdjPair(a="101", b="102"), AdjPair(a="102", b="103")]
    assert adj_007.evaluate(adj, rooms, CFG) == []


def test_등급을_모르면_판정하지_않는다():
    """NULL 을 NC 로 보면 등급 미기재 도면 전체가 위반이 된다."""
    rooms = [R("101", "(N)타정1실", "D"), R("102", "일반복도", None)]
    assert adj_007.evaluate([AdjPair(a="101", b="102")], rooms, CFG) == []


def test_설정이_없으면_판정하지_않는다():
    """CNC 문자 대응이 프로젝트마다 달라 코드에 박지 않는다."""
    rooms = [R("101", "(N)타정1실", "D"), R("102", "일반복도", "NC")]
    assert adj_007.evaluate([AdjPair(a="101", b="102")], rooms, {}) == []
    assert adj_007.evaluate([AdjPair(a="101", b="102")], rooms,
                            {"clean_grades": ["D"]}) == []


def test_같은_쌍을_두_번_내지_않는다():
    rooms = [R("101", "(N)타정1실", "D"), R("102", "일반복도", "NC")]
    adj = [AdjPair(a="101", b="102"), AdjPair(a="102", b="101")]
    assert len(adj_007.evaluate(adj, rooms, CFG)) == 1


def test_전실이_끼어_있어도_등급이_NC_면_완충이_아니다():
    """전실이 있다고 통과시키면 안 된다. 완충은 **등급이 부여된 구역**이다.

    에어락 표기는 근거에만 남기고 판정을 바꾸지 않는다.
    """
    rooms = [R("101", "(N)타정1실", "D"), R("102", "타정1실 전실", "NC")]
    out = adj_007.evaluate([AdjPair(a="101", b="102")], rooms, CFG)
    assert len(out) == 1
    assert out[0]["evidence"]["에어락_표기"] == ["102"]


def test_severity_를_설정으로_낮출_수_있다():
    rooms = [R("101", "(N)타정1실", "D"), R("102", "일반복도", "NC")]
    out = adj_007.evaluate([AdjPair(a="101", b="102")],
                           rooms, {**CFG, "severity": "minor"})
    assert out[0]["severity"] == "minor"


def test_여러_청정등급을_받을_수_있다():
    cfg = {"clean_grades": ["B", "C", "D"], "outside_grades": ["NC"]}
    rooms = [R("101", "무균공정실", "B"), R("102", "사무실", "NC")]
    assert len(adj_007.evaluate([AdjPair(a="101", b="102")], rooms, cfg)) == 1
