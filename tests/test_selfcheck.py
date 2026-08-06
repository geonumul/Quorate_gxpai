"""생성 자기검증 시험 - **검사 엔진과 같은 함수로** 생성 결과를 본다.

검사기와 생성기가 서로 다른 기준을 쓰면 우리가 만든 도면을 우리 검사기가
위반이라고 하는 일이 생긴다. 그래서 `compliance/checks/*.evaluate()` 를 그대로 부른다.
"""
from __future__ import annotations

from gxpai.compliance.checks import adj_007
from gxpai.generate.dxf_writer import RoomShape
from gxpai.generate.selfcheck import (
    adjacency_from_polygons,
    run,
    to_room_views,
)


def _box(x0, y0, w, h):
    return [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]


def test_변이_맞닿으면_인접이다():
    rooms = [RoomShape("A", "방1", "D", _box(0, 0, 6000, 5000)),
             RoomShape("B", "방2", "D", _box(6000, 0, 5000, 5000))]
    pairs = adjacency_from_polygons(rooms)
    assert len(pairs) == 1
    assert {pairs[0].a, pairs[0].b} == {"A", "B"}


def test_떨어져_있으면_인접이_아니다():
    rooms = [RoomShape("A", "방1", "D", _box(0, 0, 6000, 5000)),
             RoomShape("B", "방2", "D", _box(9000, 0, 5000, 5000))]
    assert adjacency_from_polygons(rooms) == []


def test_꼭짓점만_스치면_인접이_아니다():
    """점 하나로 만나는 것은 벽을 공유하는 게 아니다."""
    rooms = [RoomShape("A", "방1", "D", _box(0, 0, 5000, 5000)),
             RoomShape("B", "방2", "D", _box(5000, 5000, 5000, 5000))]
    assert adjacency_from_polygons(rooms) == []


def test_겹침이_임계보다_짧으면_인접이_아니다():
    """벽이 200mm 만 스친 것은 문이 들어갈 수 없다."""
    rooms = [RoomShape("A", "방1", "D", _box(0, 0, 5000, 5000)),
             RoomShape("B", "방2", "D", _box(5000, 4800, 5000, 5000))]
    assert adjacency_from_polygons(rooms) == []


def test_사선_벽도_인접으로_잡는다():
    """가나 프로젝트에 사선 벽이 있다. 축 정렬을 가정하면 놓친다.

    정사각형을 대각선으로 자른 두 삼각형. 공유 변이 **사선**이다.
    """
    tri_a = [(0, 0), (5000, 0), (0, 5000)]
    tri_b = [(5000, 0), (5000, 5000), (0, 5000)]
    pairs = adjacency_from_polygons([RoomShape("A", "a", "D", tri_a),
                                     RoomShape("B", "b", "D", tri_b)])
    assert len(pairs) == 1


def test_꼭짓점_하나만_공유하는_삼각형은_인접이_아니다():
    """회귀 방지. 사선을 다루면서 점 접촉을 인접으로 만들면 안 된다."""
    tri_a = [(0, 0), (5000, 0), (5000, 5000)]
    tri_b = [(5000, 0), (10000, 0), (10000, 5000)]   # (5000,0) 만 공유
    assert adjacency_from_polygons([RoomShape("A", "a", "D", tri_a),
                                    RoomShape("B", "b", "D", tri_b)]) == []


def test_via_door_는_None_이다():
    """생성 단계에서 문을 아직 모른다. True 로 채우면 없는 통행을 만든다."""
    rooms = [RoomShape("A", "방1", "D", _box(0, 0, 6000, 5000)),
             RoomShape("B", "방2", "D", _box(6000, 0, 5000, 5000))]
    assert adjacency_from_polygons(rooms)[0].via_door is None


def test_면적을_폴리곤에서_낸다():
    rooms = [RoomShape("A", "방1", "D", _box(0, 0, 6000, 5000))]
    v = to_room_views(rooms)[0]
    assert abs(v.area_m2 - 30.0) < 1e-6         # 6m x 5m
    assert v.grade_source == "generated"


def test_생성_배치를_ADJ007_로_검사한다():
    """D 와 NC 를 붙여 놓으면 우리 규칙이 잡아야 한다."""
    rooms = [RoomShape("A", "타정1실", "D", _box(0, 0, 6000, 5000)),
             RoomShape("B", "사무실", "NC", _box(6000, 0, 5000, 5000))]
    res = run(rooms,
              [("ADJ-007", lambda p, v, c: adj_007.evaluate(p, v, c))],
              {"ADJ-007": {"clean_grades": ["D"], "outside_grades": ["NC"]}})
    assert res.rooms == 2 and res.pairs == 1
    assert not res.ok
    assert res.violations[0]["rule_id"] == "ADJ-007"
    assert res.by_severity() == {"major": 1}


def test_완충구역을_넣으면_통과한다():
    """생성기가 고쳐야 할 방향을 시험이 보여 준다."""
    rooms = [RoomShape("A", "타정1실", "D", _box(0, 0, 6000, 5000)),
             RoomShape("M", "일반복도", "CNC", _box(6000, 0, 2000, 5000)),
             RoomShape("B", "사무실", "NC", _box(8000, 0, 5000, 5000))]
    res = run(rooms,
              [("ADJ-007", lambda p, v, c: adj_007.evaluate(p, v, c))],
              {"ADJ-007": {"clean_grades": ["D"], "outside_grades": ["NC"]}})
    assert res.ok
    assert res.pairs == 2


def test_규칙이_터지면_0건으로_삼키지_않는다():
    """규칙 예외를 조용히 넘기면 생성 결과가 통과한 것처럼 보인다."""
    def boom(pairs, views, cfg):
        raise ValueError("일부러 터뜨림")

    rooms = [RoomShape("A", "방1", "D", _box(0, 0, 6000, 5000))]
    res = run(rooms, [("BOOM-001", boom)])
    assert not res.ok
    assert res.violations[0]["severity"] == "error"
    assert res.violations[0]["rule_id"] == "BOOM-001"
    assert "우리 버그" in res.violations[0]["evidence"]["판단"]
