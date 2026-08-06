"""실시도면 항목 시험 - 치수선·벽체 일람·면적표·도면 목록.

**낼 수 있는 것과 모르는 것을 가른다.** 치수와 면적은 우리 배치에서
그대로 나오지만, 벽체 심재와 내화등급은 발주처가 정한다.
도면에서 본 값을 기본값으로 채우면 그 시설의 값을 이 시설에 씌우는 것이 된다.
"""
from __future__ import annotations

import ezdxf

from gxpai.generate.csp import place
from gxpai.generate.detail import (
    area_summary,
    area_table,
    build,
    draw_dimensions,
    sheet_index,
    wall_schedule,
)
from gxpai.generate.dxf_writer import RoomShape
from gxpai.ingest.questionnaire import parse_text

Q = """제조공정별 Room List (정제공정)
[표 2]
No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고
 | 탈의 | 칭량탈의실 | ● | ● | CNC | 인원수:8명
 | 칭량 | 칭량실 | ● | ● | D | 칭량부스 장비수량:1EA
 | 타정 | 타정실 | ● | ● | D | 타정기 장비수량:2EA
 | 사무 | 제조사무실 | ● | ● | NC | 인원수:4명
"""


def _shapes():
    return place(parse_text(Q)).rooms


# ───────────────────────────── 면적
def test_면적을_폴리곤에서_낸다():
    """우리가 만든 배치니까 **정확히 안다.** 추정이 아니다."""
    sq = [(0, 0), (4000, 0), (4000, 3000), (0, 3000)]
    rows = area_table([RoomShape("001", "시험실", "D", sq)])
    assert rows[0].area_m2 == 12.0            # 4m x 3m
    assert rows[0].width_mm == 4000
    assert rows[0].depth_mm == 3000


def test_모든_도형이_면적표에_들어간다():
    """복도와 전실도 면적이다. 빼면 합계가 틀린다."""
    shapes = _shapes()
    rows = area_table(shapes)
    assert len(rows) == len([s for s in shapes if len(s.polygon) >= 3])
    assert {r.kind for r in rows} >= {"room", "corridor"}


def test_연면적이라고_부르지_않는다():
    """**우리 폴리곤은 벽 중심선이 아니라 실 경계다.**

    벽 두께와 코어(계단·EV·PS)가 빠져 있어 용적률 산정에 쓸 수 없다.
    이름을 잘못 붙이면 그대로 용적률 계산에 들어간다.
    """
    s = area_summary(area_table(_shapes()))
    assert "실면적 합계(㎡)" in s
    assert not [k for k in s if "연면적" in k]
    assert "연면적이 아니다" in s["판단"]


def test_면적_합계가_종류별_합과_같다():
    s = area_summary(area_table(_shapes()))
    assert round(sum(s["종류별(㎡)"].values()), 1) == round(s["실면적 합계(㎡)"], 1)


def test_빈_목록도_터지지_않는다():
    assert area_table([]) == []
    assert area_summary([])["실 수"] == 0


# ───────────────────────────── 벽체
def test_벽체_사양을_지어내지_않는다():
    """**심재·내화등급은 발주처가 정한다.**

    도면에서 `THK150 64K그라스울 판넬` 을 봤지만 그것은 그 시설의 값이다.
    기본값으로 채우면 검수자가 확정으로 읽고 그대로 시공한다.
    """
    for w in wall_schedule(_shapes()):
        assert w["심재"] is None
        assert w["내화등급"] is None
        assert w["마감"] is None
        assert w["근거"].strip()


def test_두께는_우리가_쓴_값을_적는다():
    rows = wall_schedule(_shapes())
    part = next(w for w in rows if w["구분"] == "실간 칸막이벽")
    assert part["두께(mm)"] > 0


def test_외벽은_안_만든다고_적는다():
    rows = wall_schedule(_shapes())
    outer = next(w for w in rows if w["구분"] == "외벽")
    assert outer["두께(mm)"] is None
    assert "만들지 않는다" in outer["근거"]


# ───────────────────────────── 도면 목록
def test_도면_목록에_번호가_올라간다():
    from pathlib import Path

    rows = sheet_index([Path("a.dxf"), Path("b.dxf"), Path("c.dxf")],
                       "GX-CD-004", 100)
    assert [r["도면번호"] for r in rows] == ["GX-CD-004", "GX-CD-005",
                                          "GX-CD-006"]
    assert all(r["축척"] == "1/100" for r in rows)


def test_축척을_모르면_비운다():
    from pathlib import Path

    rows = sheet_index([Path("a.dxf")], "GX-CD-004", None)
    assert rows[0]["축척"] is None


# ───────────────────────────── 치수선
def test_치수선을_그린다():
    doc = ezdxf.new(setup=True)
    doc.layers.add("치수")
    n = draw_dimensions(doc.modelspace(), _shapes())
    assert n >= 3                       # 전체 폭·깊이 + 방마다
    txt = [e.dxf.text for e in doc.modelspace() if e.dxftype() == "TEXT"]
    assert any("x" in t for t in txt)   # `4,200 x 3,000`


def test_너무_좁은_방에는_치수를_안_적는다():
    """**글자가 겹친다. 억지로 적지 않는다.**"""
    tiny = RoomShape("001", "쪽방", "D",
                     [(0, 0), (400, 0), (400, 400), (0, 400)])
    doc = ezdxf.new(setup=True)
    doc.layers.add("치수")
    draw_dimensions(doc.modelspace(), [tiny])
    txt = [e.dxf.text for e in doc.modelspace() if e.dxftype() == "TEXT"]
    assert not [t for t in txt if " x " in t]


def test_도형이_없으면_아무것도_안_그린다():
    doc = ezdxf.new(setup=True)
    assert draw_dimensions(doc.modelspace(), []) == 0


# ───────────────────────────── 묶음
def test_build_가_한_번에_다_낸다():
    from pathlib import Path

    d = build(_shapes(), [Path("a.dxf")], "GX-CD-004", 100)
    assert d.areas and d.walls and d.sheets
    assert d.notes
    assert any("연면적이 아니다" in n for n in d.notes)
    assert any("비워 뒀다" in n for n in d.notes)
