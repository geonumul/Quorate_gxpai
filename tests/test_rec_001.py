# -*- coding: utf-8 -*-
"""REC-001 - **회복시간 기준과 환기횟수가 서로를 검산한다.**

발주처 IOQ `청정도 회복 검증` 이 왜 10분·14분을 썼는지 계산해 보니
`ln(100) / 환기횟수` 였다. C 30회 -> 9.21분(올림 10), D 20회 -> 13.82분(올림 14).
**기준값이 요구 환기횟수에서 유도된 값이다.**

그래서 둘을 대 볼 수 있다. 어긋나면 둘 중 하나가 틀렸다.
"""
from __future__ import annotations

import math

import pytest

from gxpai.compliance.checks import rec_001
from gxpai.compliance.checks._model import RoomView

ON = {"enabled": True}


def _r(no, ach, limit, grade="C"):
    return RoomView(room_no=no, name=f"{no}실", grade=grade,
                    required_ach=ach, recovery_limit_min=limit)


def test_실제_K사_값이_맞아떨어진다():
    """**이 시험이 규칙의 근거다.** 값이 바뀌면 잡는다."""
    assert rec_001.recovery_min(30.0) == pytest.approx(9.21, abs=0.01)
    assert rec_001.recovery_min(20.0) == pytest.approx(13.82, abs=0.01)
    # C 30회 -> 10분 기준, D 20회 -> 14분 기준. 둘 다 통과해야 한다
    assert rec_001.evaluate([_r("P114", 30.0, 10.0),
                             _r("P107", 20.0, 14.0, "D")], ON) == []


def test_환기횟수가_모자라면_잡는다():
    # 20회로 10분 기준을 걸면 13.8분이 걸려 못 맞춘다
    v = rec_001.evaluate([_r("R1", 20.0, 10.0)], ON)
    assert len(v) == 1
    e = v[0]["evidence"]
    assert e["계산_분"] == pytest.approx(13.82, abs=0.01)
    assert e["기준_분"] == 10.0


def test_기준이_헐거우면_위반이_아니다():
    """계산값이 기준보다 훨씬 작은 것은 위반이 아니다. 상한을 안 본다."""
    assert rec_001.evaluate([_r("R1", 600.0, 30.0)], ON) == []


def test_둘_중_하나만_있으면_판정하지_않는다():
    """**하나를 다른 하나에서 만들면 반드시 통과한다.** 그런 통과는 무의미하다."""
    assert rec_001.evaluate([_r("R1", 20.0, None)], ON) == []
    assert rec_001.evaluate([_r("R1", None, 10.0)], ON) == []
    assert rec_001.evaluate([_r("R1", 0.0, 10.0)], ON) == []


def test_꺼져_있으면_아무것도_안_한다():
    assert rec_001.evaluate([_r("R1", 20.0, 10.0)], {}) == []


def test_허용오차를_크게_주면_진짜_미달을_놓친다():
    """기본 0.5분. 이 시험은 **여유를 늘리면 어떻게 되는지**를 굳혀 둔다."""
    rooms = [_r("R1", 20.0, 10.0)]                    # 13.82분 대 10분
    assert len(rec_001.evaluate(rooms, ON)) == 1
    assert rec_001.evaluate(rooms, {"enabled": True, "tolerance_min": 4.0}) == []


def test_식이_ISO_회복시험과_같다():
    """100배 오염이 1배로 돌아오는 시각. `C(t)=C0·e^(-N·t)` 에서 `t=ln(100)/N`."""
    for ach in (10.0, 20.0, 30.0, 40.0, 600.0):
        t_hr = rec_001.recovery_min(ach) / 60.0
        assert math.exp(-ach * t_hr) == pytest.approx(0.01, rel=1e-9)


def test_환기횟수가_0이면_예외다():
    """조용히 무한대를 내면 안 된다. 0 회/hr 는 값이 잘못된 것이다."""
    with pytest.raises(ValueError):
        rec_001.recovery_min(0.0)
