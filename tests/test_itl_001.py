"""ITL-001 시험 - 인터락 비상 해제 장치.

근거 다섯 장: 1089 A17 / 1068 A17 / 864 / 920 / 화장품 M02(BAK).
핵심 설계 판단: **정전 해제와 소방 연동 해제는 서로를 대신하지 못한다.**
"""
from __future__ import annotations

from gxpai.compliance.checks import itl_001

CFG: dict = {}


def test_인터락이_없으면_대상이_아니다():
    assert itl_001.evaluate(CFG, 0, {}) == []


def test_인터락_자료가_없으면_판정하지_않는다():
    assert itl_001.evaluate(CFG, None, {}) == []


def test_해제_표기_자료가_없으면_판정불가를_알린다():
    """None 은 '찾아본 적 없다', {} 는 '찾았는데 없다'. 섞으면 안 된다."""
    out = itl_001.evaluate(CFG, 24, None)
    assert len(out) == 1
    assert out[0]["severity"] == "minor"
    assert "판정 불가" in out[0]["message"]


def test_해제_표기가_하나도_없으면_위반():
    out = itl_001.evaluate(CFG, 24, {})
    assert len(out) == 1
    assert out[0]["severity"] == "major"      # 사람이 갇히는 문제다
    assert out[0]["evidence"]["interlock_count"] == 24
    assert "수동 해지 장치" in out[0]["evidence"]["없는_것"]
    assert "소방신호 연동 해제" in out[0]["evidence"]["없는_것"]


def test_둘_다_있으면_통과():
    assert itl_001.evaluate(CFG, 24, {"manual": 3, "fire": 1}) == []


def test_정전_해제만_있으면_통과가_아니다():
    """화장품 도면은 `Power Out - Door Unlock` 만 적는다.

    정전이 아닌 화재도 있고 신호가 죽는 경우도 있다. 서로를 대신하지 못한다.
    """
    out = itl_001.evaluate(CFG, 24, {"power": 5})
    assert len(out) == 1
    assert set(out[0]["evidence"]["없는_것"]) == {"수동 해지 장치",
                                              "소방신호 연동 해제"}


def test_소방만_있으면_수동이_없다고_알린다():
    out = itl_001.evaluate(CFG, 24, {"fire": 2})
    assert out[0]["evidence"]["없는_것"] == ["수동 해지 장치"]


def test_요구_종류를_설정으로_바꿀_수_있다():
    """발주처가 정전 해제까지 요구하면 넣는다."""
    cfg = {"required_kinds": ["manual", "fire", "power"]}
    out = itl_001.evaluate(cfg, 24, {"manual": 1, "fire": 1})
    assert out[0]["evidence"]["없는_것"] == ["정전 시 해제"]
    assert itl_001.evaluate(cfg, 24,
                            {"manual": 1, "fire": 1, "power": 1}) == []


def test_severity_를_낮출_수_있다():
    out = itl_001.evaluate({"severity": "minor"}, 24, {})
    assert out[0]["severity"] == "minor"


def test_보류를_근거에_남긴다():
    out = itl_001.evaluate(CFG, 24, {})
    assert "보류" in out[0]["evidence"]["판단"]
    assert "대신하지 못한다" in out[0]["evidence"]["판단"]
