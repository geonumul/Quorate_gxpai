"""OBS-001 시험 - A/B 구역 관찰 설비.

근거: 고시 별표1 제4호 더목 / PIC/S·EU GMP Annex 1 (2022) 4.17
      1089 장비배치평면도(6층·7층) 주기가 이 조문 전문을 인용한다.
"""
from __future__ import annotations

from gxpai.compliance.checks import obs_001
from gxpai.compliance.checks._model import RoomView

CFG: dict = {}


def R(no, grade):
    return RoomView(room_no=no, name=no, grade=grade)


def test_AB_구역이_없으면_대상이_아니다():
    rooms = [R("101", "C"), R("102", "D"), R("103", "CNC")]
    assert obs_001.evaluate(rooms, CFG, 0) == []


def test_AB_가_있는데_관찰설비가_0이면_확인요청():
    rooms = [R("101", "B"), R("102", "A"), R("103", "C")]
    out = obs_001.evaluate(rooms, CFG, 0)
    assert len(out) == 1
    assert out[0]["severity"] == "minor"          # 기본은 확인요청
    assert out[0]["evidence"]["ab_count"] == 2
    assert "보류" in out[0]["evidence"]["판단"]


def test_severity_를_올릴_수_있다():
    rooms = [R("101", "B")]
    out = obs_001.evaluate(rooms, {"severity": "major"}, 0)
    assert out[0]["severity"] == "major"


def test_자료가_없으면_0이_아니라_판정불가():
    """None 은 '찾을 자료가 없다', 0 은 '찾았는데 없다'. 섞으면 안 된다."""
    rooms = [R("101", "B")]
    out = obs_001.evaluate(rooms, CFG, None)
    assert len(out) == 1
    assert "판정 불가" in out[0]["message"]


def test_수량이_부족하면_확인요청이지_위반이_아니다():
    """창문 하나가 여러 방을 볼 수 있다. 조문은 '구역 및 공정의 전체'라 한다."""
    rooms = [R("101", "B"), R("102", "B"), R("103", "A")]
    out = obs_001.evaluate(rooms, CFG, 1)
    assert len(out) == 1
    assert out[0]["severity"] == "minor"
    assert "위반이 아니다" in out[0]["evidence"]["판단"]


def test_설비가_구역_수만큼_있으면_통과():
    rooms = [R("101", "B"), R("102", "A")]
    assert obs_001.evaluate(rooms, CFG, 2) == []
    assert obs_001.evaluate(rooms, CFG, 5) == []


def test_등급을_모르는_방은_세지_않는다():
    rooms = [R("101", None), R("102", "B")]
    out = obs_001.evaluate(rooms, CFG, 0)
    assert out[0]["evidence"]["ab_count"] == 1


def test_감시_등급을_설정으로_바꿀_수_있다():
    """무균이 아닌 시설은 A/B 가 없다. 발주처가 C 까지 요구하면 넣는다."""
    rooms = [R("101", "C")]
    out = obs_001.evaluate(rooms, {"watched_grades": ["B", "C"]}, 0)
    assert len(out) == 1
    assert out[0]["evidence"]["ab_count"] == 1
