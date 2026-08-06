# -*- coding: utf-8 -*-
"""COR-001 복도 유효너비.

**우리가 복도를 그리면서 법정 하한이 코드에 없었다.** 그 구멍을 막는 규칙이라
시험의 절반은 "재료가 없으면 판정하지 않는다"를 지키는지 보는 것이다.
폭을 잘못 재는 것보다 **못 쟀다고 말하는 것**이 낫다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from gxpai.compliance.checks.cor_001 import evaluate, min_width_mm

# 표 넷째 줄 대상임을 밝히고, 폴리곤이 중심선이며 벽이 50mm 라고 알려 준 상태
CFG = {"other_use_row": True, "polygon_is_centerline": True,
       "wall_thickness_mm": 50, "boundary_method_default": "generated"}


@dataclass
class R:
    room_no: str
    name: str
    floor: str | None = "3F"
    area_m2: float | None = 100.0
    polygon: list = field(default_factory=list)
    boundary_method: str | None = None


def _box(w, h, x0=0.0, y0=0.0):
    return [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]


def _floor(corridor_w_mm, n_rooms=3, area_each=100.0):
    """거실 3개(합계 300㎡ > 200㎡)와 복도 하나."""
    out = [R(f"R{i}", f"작업실{i}", area_m2=area_each) for i in range(n_rooms)]
    out.append(R("C1", "청정복도", polygon=_box(corridor_w_mm, 30000.0)))
    return out


def test_기준_아래면_위반이다():
    v = evaluate(_floor(1100.0), CFG)
    assert [x for x in v if x["severity"] == "major"]
    # 유효너비 = 1,100 - 벽 50 = 1,050
    assert "1,050mm" in v[0]["message"]
    assert "제15조의2제1항" in v[0]["clause"]


def test_2400으로_그린_복도는_통과한다():
    """생성 쪽이 쓰는 값. 2,400 - 50 = 2,350 >= 1,200."""
    assert evaluate(_floor(2400.0), CFG) == []


def test_양옆에_거실이면_기준이_1_5m_로_올라간다():
    """1,300 - 50 = 1,250. 느슨한 쪽(1.2m)은 통과, 양옆 거실(1.5m)은 위반."""
    assert evaluate(_floor(1300.0), CFG) == []
    v = evaluate(_floor(1300.0), dict(CFG, rooms_both_sides=True))
    assert v and v[0]["severity"] == "major"
    assert v[0]["evidence"]["기준_m"] == 1.5


def test_양옆_거실을_모르면_느슨한_쪽으로_판정하고_그렇다고_적는다():
    v = evaluate(_floor(1100.0), CFG)
    assert v[0]["evidence"]["기준_m"] == 1.2
    assert "느슨한 쪽" in v[0]["evidence"]["판단"]


def test_거실_200제곱미터_미만이면_조문_대상이_아니다():
    """표 넷째 줄이 '당해 층 거실의 바닥면적 합계가 200㎡ 이상인 경우'다."""
    assert evaluate(_floor(1000.0, n_rooms=1, area_each=150.0), CFG) == []


def test_floodfill_폴리곤으로는_폭을_재지_않는다():
    """`_contour` 가 스스로 '오목한 방은 형태가 다소 뭉개진다'고 적었다."""
    rooms = _floor(1000.0)
    rooms[-1].boundary_method = "floodfill"
    v = evaluate(rooms, CFG)
    assert v[0]["severity"] == "blocked" and v[0]["판정"] == "못 함"
    assert "뭉개진다" in v[0]["이유"]


def test_중심선인지_마감면인지_모르면_판정하지_않는다():
    v = evaluate(_floor(1000.0), dict(CFG, polygon_is_centerline=None))
    assert v[0]["severity"] == "blocked"
    assert "마감면" in v[0]["이유"]


def test_벽_두께를_모르면_판정하지_않는다():
    """빼지 않으면 벽 두께만큼 넓게 나와 **위반을 놓친다.**"""
    v = evaluate(_floor(1000.0), dict(CFG, wall_thickness_mm=None))
    assert v[0]["severity"] == "blocked"
    assert "벽 두께" in v[0]["이유"]


def test_용도_줄을_안_밝히면_판정하지_않는다():
    """학교ㆍ공동주택ㆍ오피스텔ㆍ의료시설은 표의 **다른 줄**이라 수치가 다르다."""
    v = evaluate(_floor(1000.0), dict(CFG, other_use_row=None))
    assert v[0]["severity"] == "blocked"
    assert "통과한 것이 아니다" in v[0]["이유"]


def test_면적을_모르는_거실이_있으면_판정하지_않는다():
    rooms = _floor(1000.0)
    rooms[0].area_m2 = None
    v = evaluate(rooms, CFG)
    assert v[0]["severity"] == "blocked" and "면적을 모른다" in v[0]["이유"]


def test_층을_모르면_판정하지_않는다():
    rooms = _floor(1000.0)
    for r in rooms:
        r.floor = None
    v = evaluate(rooms, CFG)
    assert v[0]["severity"] == "blocked" and "층을 아는 방이 하나도 없다" in v[0]["이유"]


def test_복도가_없는_층은_아무_말도_하지_않는다():
    rooms = [R(f"R{i}", f"작업실{i}") for i in range(3)]
    assert evaluate(rooms, CFG) == []


def test_최소폭은_직사각형의_짧은_변이다():
    assert min_width_mm(_box(2400.0, 30000.0)) == 2400.0


def test_최소폭은_ㄱ자_복도의_팔_너비다():
    """볼록껍질 최소폭을 쓰면 오목한 부분이 메워져 **위반을 놓친다.**"""
    w, L = 1200.0, 20000.0
    l_shape = [(0, 0), (0, L), (w, L), (w, w), (L, w), (L, 0)]
    assert abs(min_width_mm(l_shape) - w) < 1e-6
