"""OPN-003 시험 - 마우스홀 차압.

요구 차압이 **프로젝트마다 다르다**는 것이 이 규칙의 핵심이다.
    1077 의료기기      ΔP 10~15 Pa
    994 내용고형제·주사제  0Pa (동압)
    879 내용액제동      9~21 Pa
그래서 기본값을 두지 않는다. 우리가 10~15 를 박으면 994 시설 전체가 거짓 위반이 된다.
"""
from __future__ import annotations

from gxpai.compliance.checks import opn_003
from gxpai.compliance.checks._model import OpeningView


def MH(delta=None, **kw):
    kw.setdefault("kind", "mouse_hole")
    return OpeningView(delta_pa=delta, **kw)


def test_기준을_안_주면_판정하지_않는다():
    """0건은 '위반 없음'이 아니라 '기준을 못 받았다'다."""
    assert opn_003.evaluate([MH(delta=99.0)], {}) == []
    assert opn_003.evaluate([MH(delta=99.0)], {"delta_pa": [10]}) == []


def test_범위_안이면_통과():
    cfg = {"delta_pa": [10, 15]}
    assert opn_003.evaluate([MH(delta=12.5)], cfg) == []
    assert opn_003.evaluate([MH(delta=10.0)], cfg) == []
    assert opn_003.evaluate([MH(delta=15.0)], cfg) == []


def test_범위_밖이면_확인요청():
    cfg = {"delta_pa": [10, 15]}
    out = opn_003.evaluate([MH(delta=25.0, room_a_no="101",
                               room_b_no="102")], cfg)
    assert len(out) == 1
    assert out[0]["severity"] == "minor"
    assert out[0]["rooms"] == ["101", "102"]
    assert "보류" in out[0]["evidence"]["판단"]


def test_994_처럼_동압이_정답인_프로젝트도_있다():
    """우리가 10~15 를 박으면 이 시설 전체가 거짓 위반이 된다."""
    cfg = {"delta_pa": [10, 15], "allow_equal_pressure": True}
    assert opn_003.evaluate([MH(delta=0.0)], cfg) == []
    # 동압 허용을 안 켜면 잡힌다
    assert len(opn_003.evaluate([MH(delta=0.0)], {"delta_pa": [10, 15]})) == 1


def test_차압을_모르면_판정하지_않는다():
    cfg = {"delta_pa": [10, 15]}
    assert opn_003.evaluate([MH(delta=None)], cfg) == []


def test_마우스홀만_본다():
    cfg = {"delta_pa": [10, 15]}
    others = [OpeningView(kind="pass_box", delta_pa=99.0),
              OpeningView(kind="door", delta_pa=99.0),
              OpeningView(kind="air_curtain", delta_pa=99.0)]
    assert opn_003.evaluate(others, cfg) == []


def test_음수_차압도_크기로_본다():
    """방향은 PRES 규칙이 본다. 여기는 크기만 본다."""
    cfg = {"delta_pa": [10, 15]}
    assert opn_003.evaluate([MH(delta=-12.5)], cfg) == []
    assert len(opn_003.evaluate([MH(delta=-25.0)], cfg)) == 1


def test_severity_를_올릴_수_있다():
    cfg = {"delta_pa": [10, 15], "severity": "major"}
    out = opn_003.evaluate([MH(delta=30.0)], cfg)
    assert out[0]["severity"] == "major"
