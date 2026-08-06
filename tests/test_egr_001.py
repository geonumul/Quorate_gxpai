"""EGR-001 시험 - 피난 보행거리.

근거: 796 주사제 B동 / 921 합성의약 `비상탈출동선` 주기가 인용한 조문
    건축법시행령 제34조 1항 - 계단까지 보행거리 30m 이하(내화 50m 이하)
    건축물의 피난·방화구조 등의 기준에 관한 규칙 제11조 1항
"""
from __future__ import annotations

from gxpai.compliance.checks import egr_001
from gxpai.compliance.checks._model import AdjPair, RoomView

CFG = {"max_walk_m": 30, "max_walk_m_fireproof": 50}


def R(no, name, x, y):
    return RoomView(room_no=no, name=name, plan_x=x, plan_y=y)


def test_계단이_가까우면_아무_말도_하지_않는다():
    rooms = [R("101", "계단실1", 0, 0), R("102", "(N)타정1실", 10_000, 0)]
    assert egr_001.evaluate([AdjPair(a="101", b="102")], rooms, CFG) == []


def test_하한이_기준을_넘으면_위반():
    # 계단(0,0) - 복도(0, 20000) - 작업실(0, 45000). 하한 45m > 30m
    rooms = [R("101", "계단실1", 0, 0), R("102", "일반복도", 0, 20_000),
             R("103", "(N)타정1실", 0, 45_000)]
    adj = [AdjPair(a="101", b="102"), AdjPair(a="102", b="103")]
    out = egr_001.evaluate(adj, rooms, CFG)
    assert len(out) == 1
    assert out[0]["rooms"] == ["103"]
    assert out[0]["severity"] == "major"
    assert out[0]["evidence"]["lower_bound_m"] == 45.0


def test_내화구조면_기준이_50m_로_바뀐다():
    rooms = [R("101", "계단실1", 0, 0), R("102", "일반복도", 0, 20_000),
             R("103", "(N)타정1실", 0, 45_000)]
    adj = [AdjPair(a="101", b="102"), AdjPair(a="102", b="103")]
    cfg = {**CFG, "fireproof_structure": True}
    assert egr_001.evaluate(adj, rooms, cfg) == []


def test_하한이라서_거짓_위반을_만들지_않는다():
    """직선 거리가 기준 안이면 실제로는 넘을 수 있다. 그래도 말하지 않는다.

    놓치는 쪽을 택한 설계다. 통로 기하가 들어오면 실제 경로로 바꾼다.
    """
    rooms = [R("101", "계단실1", 0, 0), R("102", "(N)타정1실", 29_000, 0)]
    assert egr_001.evaluate([AdjPair(a="101", b="102")], rooms, CFG) == []


def test_거실이_아닌_방은_보지_않는다():
    """건축법의 거실이 아니다. 계단실, 샤프트, 화장실, 기계실, 복도."""
    rooms = [R("101", "계단실1", 0, 0),
             R("102", "일반복도", 0, 20_000),
             R("103", "기계1실", 0, 45_000),
             R("104", "화장실(남)", 0, 46_000),
             R("105", "EPS", 0, 47_000)]
    adj = [AdjPair(a="101", b="102"), AdjPair(a="102", b="103"),
           AdjPair(a="103", b="104"), AdjPair(a="104", b="105")]
    assert egr_001.evaluate(adj, rooms, CFG) == []


def test_계단을_못_찾으면_판정_불가를_알린다():
    """0건으로 조용히 넘어가면 '안전하다'로 읽힌다. 그러면 안 된다."""
    rooms = [R("101", "(N)타정1실", 0, 0), R("102", "일반복도", 0, 20_000)]
    out = egr_001.evaluate([AdjPair(a="101", b="102")], rooms, CFG)
    assert len(out) == 1
    assert out[0]["severity"] == "minor"
    assert "판정 불가" in out[0]["message"]


def test_계단에_닿지_않는_방은_확인요청():
    rooms = [R("101", "계단실1", 0, 0), R("102", "(N)타정1실", 5_000, 0),
             R("103", "(N)코팅1실", 90_000, 0)]     # 인접이 끊겨 있다
    out = egr_001.evaluate([AdjPair(a="101", b="102")], rooms, CFG)
    assert len(out) == 1
    assert out[0]["rooms"] == ["103"]
    assert out[0]["severity"] == "minor"        # 위반으로 단정하지 않는다


def test_기준을_안_주면_판정하지_않는다():
    rooms = [R("101", "계단실1", 0, 0), R("102", "(N)타정1실", 90_000, 0)]
    assert egr_001.evaluate([AdjPair(a="101", b="102")], rooms, {}) == []


def test_좌표가_없으면_판정하지_않는다():
    rooms = [RoomView(room_no="101", name="계단실1"),
             RoomView(room_no="102", name="(N)타정1실")]
    assert egr_001.evaluate([AdjPair(a="101", b="102")], rooms, CFG) == []


def test_가장_가까운_계단을_고른다():
    """계단이 둘이면 가까운 쪽으로 잰다. 다중 출발 다익스트라."""
    rooms = [R("101", "계단실1", 0, 0), R("102", "계단실2", 0, 50_000),
             R("103", "(N)타정1실", 0, 25_000)]
    adj = [AdjPair(a="101", b="103"), AdjPair(a="102", b="103")]
    assert egr_001.evaluate(adj, rooms, CFG) == []      # 25m <= 30m
