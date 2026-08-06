"""PRES-007 차압계 규격. **있나(PRES-005)가 아니라 맞는 것인가를 본다.**"""
from __future__ import annotations

from dataclasses import dataclass

from gxpai.compliance.checks.pres_007 import _kind, evaluate


@dataclass
class R:
    room_high_no: str = "A"
    room_low_no: str = "B"
    setpoint_pa: float | None = 15.0
    has_gauge: bool | None = True
    gauge_kind: str | None = "아날로그"


@dataclass
class V:
    room_no: str
    name: str = ""


ROOMS = [V("A", "칭량실"), V("B", "복도")]


def test_범위를_넘으면_잡는다():
    """설치했는데 범위가 안 맞으면 재도 못 읽는다 - 있으나 마나다."""
    v = evaluate([R(setpoint_pa=60.0)], ROOMS, {})
    assert v[0]["severity"] == "major"
    assert "측정범위를 넘는다" in v[0]["message"]
    assert "URS" in v[0]["clause"]


def test_범위_안이면_통과():
    assert evaluate([R(setpoint_pa=15.0)], ROOMS, {}) == []
    assert evaluate([R(setpoint_pa=50.0)], ROOMS, {}) == []


def test_디지털은_안_본다():
    """**URS 는 아날로그에만 범위를 걸었다.** 묶으면 거짓 위반이 난다."""
    assert evaluate([R(setpoint_pa=90.0, gauge_kind="디지털")], ROOMS, {}) == []


def test_종류를_모르면_판정_안_한다():
    """잣대를 못 고른다. **통과가 아니다.**"""
    v = evaluate([R(setpoint_pa=90.0, gauge_kind=None)], ROOMS, {})
    assert v[0]["판정"] == "못 함"
    assert "통과한 것이 아니다" in v[0]["이유"]


def test_차압계_정보가_없는_도면은_판정_안_한다():
    """`has_gauge` 가 전부 NULL 은 '정보가 없다'이지 '없다'가 아니다."""
    v = evaluate([R(has_gauge=None)], ROOMS, {})
    assert v[0]["판정"] == "못 함"


def test_차압계가_없는_구간은_안_본다():
    """없는 것은 PRES-005 가 본다. 여기서 또 세면 두 번 센다."""
    assert evaluate([R(has_gauge=False), R(has_gauge=True)], ROOMS, {}) == []


def test_설정_차압이_없으면_안_본다():
    """잴 대상이 없다."""
    assert evaluate([R(setpoint_pa=None)], ROOMS, {}) == []


def test_음압도_절댓값으로_본다():
    """`-60Pa` 도 눈금 밖이다. 부호는 방향이지 크기가 아니다."""
    assert evaluate([R(setpoint_pa=-60.0)], ROOMS, {})


def test_같은_구간을_두_번_안_센다():
    assert len(evaluate([R(setpoint_pa=60.0), R(setpoint_pa=60.0)], ROOMS, {})) == 1


def test_범위를_프로파일이_바꾼다():
    """발주처 URS 가 다르면 값이 다르다."""
    assert evaluate([R(setpoint_pa=60.0)], ROOMS, {"analog_max_pa": 100}) == []


def test_종류_표기를_여러_가지로_읽는다():
    for s in ("아날로그", "ANALOG", "Magnehelic", "마그네헬릭"):
        assert _kind(s) == "analog", s
    for s in ("디지털", "DIGITAL", "DP-100"):
        assert _kind(s) == "digital", s
    assert _kind(None) == "" and _kind("") == ""
