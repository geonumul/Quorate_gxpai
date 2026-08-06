# -*- coding: utf-8 -*-
"""CNT-002 직통계단 2개소의 이격거리.

**CNT-001 은 개수만 센다** - 계단 둘을 나란히 붙여 놔도 통과한다.
그것을 막는 조문(피난ㆍ방화규칙 제8조제2항제1호)이 우리 규칙에 인용 0건이었다.

시험의 핵심은 **거짓 위반을 안 만드는지**다. 조문이 재라는 것은 계단 '출입구' 간
거리인데 우리에겐 계단실 중심점뿐이라, 계단실 크기를 더한 **상한**이 문턱에 못 미칠
때만 위반이라고 해야 한다.
"""
from __future__ import annotations

from dataclasses import dataclass

from gxpai.compliance.checks.cnt_002 import evaluate

# 평면 40m x 30m -> 최대 대각선 50m. 문턱은 1/2 = 25m, 소화설비 있으면 1/3 = 16.7m
CFG = {"auto_extinguishing_system": False, "stair_extent_mm": 3000}


@dataclass
class R:
    room_no: str
    name: str
    floor: str | None = "3F"
    area_m2: float | None = 150.0
    plan_x: float | None = 0.0
    plan_y: float | None = 0.0
    boundary: list | None = None
    boundary_method: str | None = None


def _floor(stair_xy, floor="3F", area_each=150.0, n=4):
    """거실 4개(600㎡ > 400㎡)로 평면 40m x 30m 를 만들고 계단을 놓는다."""
    corners = [(0.0, 0.0), (40000.0, 0.0), (40000.0, 30000.0), (0.0, 30000.0)]
    out = [R(f"R{i}", f"작업실{i}", floor, area_each, *corners[i % 4])
           for i in range(n)]
    out += [R(f"ST{i}", f"피난계단{i}", floor, 12.0, x, y)
            for i, (x, y) in enumerate(stair_xy)]
    return out


def test_나란히_붙은_계단은_위반이다():
    """CNT-001 이 놓치던 바로 그 경우."""
    v = evaluate(_floor([(0.0, 0.0), (2000.0, 0.0)]), CFG)
    hit = [x for x in v if x["severity"] == "critical"]
    assert hit, v
    assert "제8조제2항제1호" in hit[0]["clause"]
    assert hit[0]["evidence"]["문턱_m"] == 25.0


def test_대각선_양끝의_계단은_통과한다():
    assert evaluate(_floor([(0.0, 0.0), (40000.0, 30000.0)]), CFG) == []


def test_자동식_소화설비가_있으면_문턱이_3분의_1_이다():
    """50m 대각선. 1/2=25m 는 못 넘고 1/3=16.7m 는 넘는 20m 이격."""
    rooms = _floor([(0.0, 0.0), (20000.0, 0.0)])
    assert [x for x in evaluate(rooms, CFG) if x["severity"] == "critical"]
    assert evaluate(rooms, dict(CFG, auto_extinguishing_system=True)) == []


def test_스프링클러를_모르면_판정하지_않는다():
    """문턱이 1/2 이냐 1/3 이냐로 갈린다. 엄격한 쪽을 고르는 것도 값을 만드는 것이다."""
    v = evaluate(_floor([(0.0, 0.0), (2000.0, 0.0)]),
                 dict(CFG, auto_extinguishing_system=None))
    assert v[0]["severity"] == "blocked" and v[0]["판정"] == "못 함"
    assert "통과한 것이 아니다" in v[0]["이유"]


def test_계단실_크기를_모르면_단정하지_않는다():
    """출입구 좌표가 없으므로 **수치를 붙여 '판정 못 함'** 을 낸다. 위반이 아니다."""
    v = evaluate(_floor([(0.0, 0.0), (2000.0, 0.0)]),
                 dict(CFG, stair_extent_mm=None))
    assert v[0]["severity"] == "blocked"
    assert "출입구" in v[0]["이유"]
    assert v[0]["중심점_거리_m"] == 2.0


def test_계단실이_크면_확정하지_못한다():
    """중심점은 가깝지만 계단실이 커서 출입구가 멀 수 있으면 위반이라 하지 않는다."""
    v = evaluate(_floor([(0.0, 0.0), (2000.0, 0.0)]),
                 dict(CFG, stair_extent_mm=30000))
    assert v[0]["severity"] == "blocked"
    assert "단정하지 않는다" in v[0]["이유"]


def test_계단이_하나면_이_규칙의_대상이_아니다():
    """조문 자신이 '2개소 이상의 직통계단을 설치하는 경우'로 한정한다. CNT-001 소관."""
    assert evaluate(_floor([(0.0, 0.0)]), CFG) == []


def test_거실_400제곱미터_미만이면_대상이_아니다():
    """영 제34조제2항 4호가 안 걸리면 제8조제2항도 안 걸린다."""
    rooms = _floor([(0.0, 0.0), (2000.0, 0.0)], area_each=50.0)
    assert evaluate(rooms, CFG) == []


def test_1층과_2층은_대상이_아니다():
    for fl in ("1F", "2F"):
        assert evaluate(_floor([(0.0, 0.0), (2000.0, 0.0)], floor=fl), CFG) == []


def test_면적을_모르면_CNT_001_에_맡기고_말하지_않는다():
    """대상 층인지부터 못 정한다. 두 규칙이 같은 말을 두 번 하지 않게 한다."""
    rooms = _floor([(0.0, 0.0), (2000.0, 0.0)])
    rooms[0].area_m2 = None
    assert evaluate(rooms, CFG) == []


def test_좌표가_없는_방이_섞이면_적어준다():
    """대각선이 작아지면 문턱도 낮아진다 - **위반을 놓치는 쪽**이라 통과가 더 위험하다."""
    rooms = _floor([(0.0, 0.0), (40000.0, 30000.0)])
    rooms += [R("X", "작업실X", "3F", 100.0, None, None)]
    v = [x for x in evaluate(rooms, CFG) if x["severity"] == "info"]
    assert v and "놓치는 쪽" in v[0]["message"]


def test_폴리곤이_있으면_그것으로_계단실_크기를_잡는다():
    rooms = _floor([(0.0, 0.0), (2000.0, 0.0)])
    for r in rooms[-2:]:
        r.boundary = [(0.0, 0.0), (1000.0, 0.0), (1000.0, 1000.0), (0.0, 1000.0)]
        r.boundary_method = "polyline"
    v = evaluate(rooms, dict(CFG, stair_extent_mm=None))
    assert [x for x in v if x["severity"] == "critical"]
