"""기둥. **그리드 교점에 선다. 크기와 구조 종류는 우리가 안 정한다.**"""
from __future__ import annotations

from gxpai.generate.sheet_frame import GridSpec
from gxpai.generate.structure import build, to_table


class _S:
    def __init__(self, no, name, poly, kind="room"):
        self.room_no, self.name, self.polygon, self.kind = no, name, poly, kind


def _room(name, x0, y0, x1, y1, kind="room"):
    return _S(name, name, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], kind)


def test_그리드_교점마다_기둥이_선다():
    r = build([_room("A", 0, 0, 12000, 6000)],
              GridSpec(x_spans=[6000, 6000], y_spans=[6000]))
    assert len(r.columns) == 3 * 2
    assert {c.tag for c in r.columns} >= {"X1-Y1", "X3-Y2"}


def test_모서리_기둥은_관통이_아니다():
    """**벽에 붙은 기둥은 정상이다.** 관통이라 부르면 외곽이 전부 문제로 잡힌다."""
    r = build([_room("A", 0, 0, 6000, 6000)],
              GridSpec(x_spans=[6000], y_spans=[6000]))
    assert r.clashes == []


def test_방_한가운데_기둥은_관통이다():
    r = build([_room("큰방", 0, 0, 12000, 12000)],
              GridSpec(x_spans=[6000, 6000], y_spans=[6000, 6000]))
    assert [c["기둥"] for c in r.clashes] == ["X2-Y2"]
    assert r.clashes[0]["방"] == "큰방"


def test_복도를_지나는_기둥은_안_센다():
    """복도에 기둥이 서는 것은 흔하다."""
    r = build([_room("복도", 0, 0, 12000, 12000, "corridor")],
              GridSpec(x_spans=[6000, 6000], y_spans=[6000, 6000]))
    assert r.clashes == []


def test_관통을_숨기지_않는다():
    """조용히 그리면 도면이 거짓말이 된다. **수가 곧 배치 문제다.**"""
    r = build([_room("큰방", 0, 0, 12000, 12000)],
              GridSpec(x_spans=[6000, 6000], y_spans=[6000, 6000]))
    assert any("거짓말이 된다" in n for n in r.notes)


def test_기둥_단면을_정하지_않는다():
    """층수·하중·스팬이 정하는 값이고 구조계산이 한다."""
    r = build([_room("A", 0, 0, 6000, 6000)],
              GridSpec(x_spans=[6000], y_spans=[6000]))
    t = to_table(r)
    assert all(c["단면"] is None for c in t["기둥"])
    assert any("단면 크기를 정하지 않았다" in n for n in r.notes)


def test_구조_종류는_발주처가_준다():
    r = build([_room("A", 0, 0, 6000, 6000)],
              GridSpec(x_spans=[6000], y_spans=[6000]))
    assert to_table(r)["구조 종류"] is None
    assert any("발주처가 준다" in n for n in r.notes)


def test_구조_종류를_주면_적는다():
    r = build([_room("A", 0, 0, 6000, 6000)],
              GridSpec(x_spans=[6000], y_spans=[6000]),
              kind="철근콘크리트조")
    assert to_table(r)["구조 종류"] == "철근콘크리트조"
    assert not any("구조 종류가 없다" in n for n in r.notes)


def test_스팬이_없으면_기둥을_안_세운다():
    """**축선이 없으면 자리를 못 정한다.** 아무 데나 세우면 안 된다."""
    r = build([_room("A", 0, 0, 6000, 6000)], GridSpec())
    assert r.columns == []
    assert any("그리드 스팬이 없다" in n for n in r.notes)


def test_그리드가_없으면_조용히_넘어가지_않는다():
    r = build([_room("A", 0, 0, 6000, 6000)], None)
    assert r.columns == [] and r.notes
