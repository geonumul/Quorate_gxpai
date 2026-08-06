"""관찰설비. **도면이 스스로 '기본설계에서 결정한다'고 적어 놓았다.**"""
from __future__ import annotations

import pytest

from gxpai.generate.observation import build, to_table


class _S:
    def __init__(self, no, name, grade, kind="room"):
        self.room_no, self.name, self.grade, self.kind = no, name, grade, kind


def _one(name, grade):
    r = build([_S("1", name, grade)])
    return r.items[0] if r.items else None


@pytest.mark.parametrize("n", ["무균충전실", "무균조제실", "멸균실", "여과실"])
def test_무균_공정은_GMP_요구로_잡는다(n):
    """`무균 조작을 밖에서 볼 수 있어야 한다` - 1089 A01 주기 GMP요구사항"""
    assert _one(n, "B").reason == "gmp"


@pytest.mark.parametrize("n", ["LN2 보관실", "액화질소실", "용제보관실", "훈증실"])
def test_위험_취급은_작업자_안전으로_잡는다(n):
    """1089 주기 원문 - `작업자 안전측면(특히, LN2 취급 장소 등)`"""
    assert _one(n, "CNC").reason == "safety"


def test_두_축을_섞지_않는다():
    """대상 방이 다르다. 한 목록으로 뭉치면 왜 필요한지가 사라진다."""
    got = build([_S("1", "무균충전실", "B"), _S("2", "LN2 보관실", "CNC")])
    assert {o.reason for o in got.items} == {"gmp", "safety"}


def test_둘_다면_둘_다라고_적는다():
    assert _one("무균 용제 조제실", "B").reason == "both"


def test_CCTV_자리를_정하지_않는다():
    """**도면이 나중에 정한다고 적었다.** 앞질러 지어내지 않는다."""
    r = build([_S("1", "무균충전실", "B")])
    assert to_table(r)[0]["설치 위치"] is None
    assert any("기본설계에서 결정한다" in n for n in r.notes)


def test_견시창은_청정도_경계가_있어야_뜻이_있다():
    """벽에 뚫는 개구부라 등급이 낮으면 굳이 안 낸다."""
    assert "견시창" in _one("무균충전실", "B").devices
    assert "견시창" not in _one("용제보관실", "CNC").devices


def test_견시창_크기를_정하지_않는다():
    r = build([_S("1", "무균충전실", "B")])
    assert any("벽체 사양이 정한다" in n for n in r.notes)


@pytest.mark.parametrize("n", ["사무실", "복도", "계단실", "휴게실", "기계실"])
def test_볼_것이_없는_방은_안_잡는다(n):
    assert _one(n, "NC") is None


def test_없다고_말하지_않는다():
    """**우리가 자리를 못 정한 것이지 설비가 없는 것이 아니다.**"""
    r = build([_S("1", "사무실", "NC")])
    assert r.items == []
    assert any("뜻이 아니다" in n for n in r.notes)


def test_못_찾으면_낱말표를_의심하라고_적는다():
    """0건이 '이 시설엔 필요 없다'로 읽히면 안 된다."""
    r = build([_S("1", "사무실", "NC")])
    assert any("못 알아본 것" in n for n in r.notes)


def test_근거에_도면_출처가_있다():
    assert "1089" in _one("무균충전실", "B").basis
