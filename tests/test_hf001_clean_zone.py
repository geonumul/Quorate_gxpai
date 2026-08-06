# -*- coding: utf-8 -*-
"""HF-001 - 청정구역과 일반구역 분리 (건강기능식품). 신규 (2026-07-24).

조문: 「건강기능식품에 관한 법률 시행규칙」 별표1 나목 3)
    "청정구역과 일반구역은 벽 등으로 교차오염이 발생하지 않도록 분리되어야 한다.
     다만, 미생물을 이용ㆍ배양 등을 하여 건강기능식품을 제조하는 작업장을 제외한
     다른 작업장은 작업 특성에 따라 구획 또는 구분할 수 있다."

## 이 시험이 지키는 것

1. **법이 정의한 용어를 지킨다.** 분리(벽) / 구획(칸막이) / 구분(선)은 다른 말이다.
   도면에서 확인 가능한 건 '분리'뿐이다.
2. **단서를 놓치지 않는다.** 배양 작업장이 아니면 칸막이로도 되므로 severity 를 낮춘다.
   단서를 무시하면 거짓 위반이 쏟아진다.
3. **의약품 등급 체계를 가져다 쓰지 않는다.** 건기식 법에는 A~D 등급이 없다.
   청정/일반 두 구역뿐이다. 없는 의무를 만들면 안 된다.
"""
from __future__ import annotations

from gxpai.compliance.checks import hf_001
from gxpai.compliance.checks._model import AdjPair, RoomView

CFG = {"enabled": True}


def _rooms(*pairs):
    return [RoomView(room_no=no, name=nm) for no, nm in pairs]


def _doors(*pairs):
    return [AdjPair(a=a, b=b, via_door=True) for a, b in pairs]


# ── 구역 판정 ────────────────────────────────────────────────────
def test_청정구역을_알아본다():
    for nm in ("제조실", "충전실", "청정 복도", "과립실", "타정실", "배양실"):
        assert hf_001.zone_of(nm) == "청정", nm


def test_일반구역을_알아본다():
    for nm in ("일반복도", "하역장", "창고", "기계실", "사무실", "탈의실"):
        assert hf_001.zone_of(nm) == "일반", nm


def test_복도와_전실은_어느_쪽도_아니다():
    """통로는 청정, 일반 어느 쪽으로도 볼 수 없다. 억지로 가르면 거짓 위반이 난다."""
    for nm in ("복도", "전실", "에어락", "계단실", "샤워실"):
        assert hf_001.zone_of(nm) is None, nm


def test_모르는_이름은_판정하지_않는다():
    assert hf_001.zone_of(None) is None
    assert hf_001.zone_of("듣도보도못한방") is None


# ── 규칙 ─────────────────────────────────────────────────────────
def test_청정과_일반이_문으로_이어지면_잡는다():
    v = hf_001.evaluate(
        _doors(("1", "2")),
        _rooms(("1", "제조실"), ("2", "하역장")),
        CFG)
    assert len(v) == 1
    assert set(v[0]["rooms"]) == {"1", "2"}


def test_배양작업장은_분리가_강제라_major다():
    """조문 단서에서 **제외되지 않는** 곳이다. 칸막이로 안 되고 벽이어야 한다."""
    v = hf_001.evaluate(
        _doors(("1", "2")),
        _rooms(("1", "종균 배양실"), ("2", "일반복도")),
        CFG)
    assert len(v) == 1
    assert v[0]["severity"] == "major"
    assert v[0]["evidence"]["미생물_배양_작업장인가"] is True


def test_배양이_아니면_minor로_낮춘다():
    """단서: "다른 작업장은 작업 특성에 따라 구획 또는 구분할 수 있다"

    칸막이(구획)는 도면 벽 레이어에 안 그려질 수 있다. 우리가 확인할 수 없으니
    단정하면 안 된다. 이걸 무시하고 전부 major 로 찍으면 거짓 위반이 쏟아진다.
    """
    v = hf_001.evaluate(
        _doors(("1", "2")),
        _rooms(("1", "타정실"), ("2", "창고")),
        CFG)
    assert len(v) == 1
    assert v[0]["severity"] == "minor"
    assert "칸막이" in v[0]["message"]


def test_같은_구역끼리는_위반이_아니다():
    assert hf_001.evaluate(
        _doors(("1", "2")), _rooms(("1", "제조실"), ("2", "충전실")), CFG) == []
    assert hf_001.evaluate(
        _doors(("1", "2")), _rooms(("1", "창고"), ("2", "기계실")), CFG) == []


def test_복도를_사이에_두면_위반이_아니다():
    """복도는 통로다. 청정, 일반을 잇는 게 본래 역할이다."""
    assert hf_001.evaluate(
        _doors(("1", "2"), ("2", "3")),
        _rooms(("1", "제조실"), ("2", "복도"), ("3", "창고")),
        CFG) == []


def test_문_데이터가_없으면_판정하지_않는다():
    """via_door 가 전부 None = '문 정보가 없다'이지 '문이 없다'가 아니다."""
    adj = [AdjPair(a="1", b="2", via_door=None)]
    assert hf_001.evaluate(adj, _rooms(("1", "제조실"), ("2", "창고")), CFG) == []


def test_벽만_맞댄_것은_위반이_아니다():
    """조문이 요구하는 건 '벽으로 분리'다. 벽만 맞댔으면 이미 분리된 것이다."""
    adj = [AdjPair(a="1", b="2", via_door=False)]
    assert hf_001.evaluate(adj, _rooms(("1", "제조실"), ("2", "창고")), CFG) == []


def test_같은_쌍을_두_번_보고하지_않는다():
    v = hf_001.evaluate(
        _doors(("1", "2"), ("2", "1")),
        _rooms(("1", "제조실"), ("2", "창고")),
        CFG)
    assert len(v) == 1


def test_법이_정의한_용어를_근거에_남긴다():
    """분리/구획/구분은 법에 정의된 다른 말이다. 우리가 지어내면 안 된다."""
    v = hf_001.evaluate(
        _doors(("1", "2")), _rooms(("1", "제조실"), ("2", "창고")), CFG)
    terms = v[0]["evidence"]["법이_정의한_용어"]
    assert "별도의 방" in terms["분리"]
    assert "칸막이" in terms["구획"]
    assert "선" in terms["구분"]


def test_게이트가_꺼져_있으면_돌지_않는다():
    assert hf_001.run(None, "run1", "f1", {"config": {"enabled": False}}) == []
