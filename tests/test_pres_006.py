"""PRES-006 시험 - 방 용도가 요구하는 압력 부호.

시험값은 **979 병원 첨단세포치료제 B1F 실간차압도**와
**1077 의료기기 제조소 실간차압도** 의 주기와 평면에서 가져왔다.
"""
from __future__ import annotations

from gxpai.compliance.checks._model import AdjPair, RoomView
from gxpai.compliance.checks.pres_006 import (
    NEGATIVE,
    NON_NEGATIVE,
    evaluate,
    required_sign,
)

CFG: dict = {}


def R(no, name, pa=None):
    return RoomView(room_no=no, name=name, pressure_pa=pa)


# ---------------------------------------------------------------- 이름 판별
def test_세척실은_음압을_요구한다():
    assert required_sign("종합포장 세척실") == NEGATIVE
    assert required_sign("기구세척실") == NEGATIVE
    assert required_sign("(N)세척실 2") == NEGATIVE      # 숫자, 괄호가 붙어도
    assert required_sign("WASHING ROOM") == NEGATIVE


def test_기구보관실은_음압이면_안_된다():
    assert required_sign("기구보관실") == NON_NEGATIVE
    assert required_sign("청소도구 보관실") == NON_NEGATIVE


def test_수세실_탈의실은_대상이_아니다():
    """손 씻는 방이지 용수를 다량 쓰는 방이 아니다.

    1077 평면의 `수세실(남)/(여)` 은 갱의 체인 안에 있고 음압으로 그려져 있지 않다.
    """
    assert required_sign("수세실(남)") is None
    assert required_sign("탈의실(여)") is None


def test_전실은_이_규칙_대상이_아니다():
    # 에어락 유형은 _airlock 이 따로 본다. 여기서 겹쳐 보면 두 건이 뜬다
    assert required_sign("세척실 전실") is None


def test_모르는_방은_판정하지_않는다():
    assert required_sign("타정1실") is None
    assert required_sign(None) is None


def test_프로파일이_낱말을_넓힌다():
    cfg = {"negative_words": ["습식과립실"], "non_negative_words": ["멸균기구실"]}
    assert required_sign("습식과립실", cfg) == NEGATIVE
    assert required_sign("멸균기구실", cfg) == NON_NEGATIVE


# ---------------------------------------------------------------- 판정
def _rooms_세척실(pa_wash, pa_corr=30.0):
    return [R("101", "종합포장 세척실", pa_wash), R("102", "청정복도", pa_corr)]


ADJ = [AdjPair(a="101", b="102")]


def test_세척실이_복도보다_낮으면_통과():
    assert evaluate(ADJ, _rooms_세척실(20.0, 30.0), CFG) == []


def test_세척실이_복도보다_높으면_확인요청():
    out = evaluate(ADJ, _rooms_세척실(40.0, 30.0), CFG)
    assert len(out) == 1
    assert out[0]["severity"] == "minor"          # 위반이 아니라 확인 요청
    assert "음압이어야 할 방" in out[0]["message"]
    assert "보류" in out[0]["evidence"]["판단"]


def test_세척실이_복도와_같아도_확인요청():
    # 동압이면 오염이 나갈 수 있다. '음압으로 설정' 이라 했으므로 걸린다
    out = evaluate(ADJ, _rooms_세척실(30.0, 30.0), CFG)
    assert len(out) == 1


def test_기구보관실이_이웃보다_낮으면_확인요청():
    rooms = [R("201", "기구보관실", 5.0), R("202", "청정복도", 20.0)]
    out = evaluate([AdjPair(a="201", b="202")], rooms, CFG)
    assert len(out) == 1
    assert "음압이면 안 되는 방" in out[0]["message"]


def test_기구보관실이_동압이면_통과():
    # 1077 주기: "원칙적으로 동압 또는 기구보관실이 양압"
    rooms = [R("201", "기구보관실", 20.0), R("202", "청정복도", 20.0)]
    assert evaluate([AdjPair(a="201", b="202")], rooms, CFG) == []


def test_압력을_모르면_판정하지_않는다():
    rooms = [R("101", "종합포장 세척실", None), R("102", "청정복도", 30.0)]
    assert evaluate(ADJ, rooms, CFG) == []
    rooms = [R("101", "종합포장 세척실", 40.0), R("102", "청정복도", None)]
    assert evaluate(ADJ, rooms, CFG) == []


def test_이웃이_없으면_판정하지_않는다():
    rooms = [R("101", "종합포장 세척실", 40.0)]
    assert evaluate([], rooms, CFG) == []


def test_이웃이_여럿이면_최고_최저로_본다():
    """세척실이 복도(30)와 포장실(15) 사이에 있다.

    포장실보다는 높지만 복도보다는 낮다. **최고와 견준다** - 어느 한 쪽으로도
    오염이 나가면 안 되기 때문이 아니라, 도면이 '작업실을 음압으로' 라고만
    말하기 때문이다. 여기서는 통과다(복도보다 낮으므로).
    """
    rooms = [R("101", "종합포장 세척실", 20.0),
             R("102", "청정복도", 30.0), R("103", "종합포장실", 15.0)]
    adj = [AdjPair(a="101", b="102"), AdjPair(a="101", b="103")]
    assert evaluate(adj, rooms, CFG) == []
