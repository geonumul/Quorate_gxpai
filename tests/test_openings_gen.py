"""패스박스·차압계 **생성** 시험 (`generate/openings.py`).

둘 다 차압 경계에서 나온다. 등급이 바뀌는 자리가 곧 그 둘이 필요한 자리다.
"""
from __future__ import annotations

import ezdxf

from gxpai.generate.airflow import build as build_airflow
from gxpai.generate.assign import assign
from gxpai.generate.csp import place
from gxpai.generate.doors import place_doors
from gxpai.generate.openings import PB_H_MM, PB_W_MM, build, draw
from gxpai.ingest.questionnaire import parse_text
from gxpai.scenario.cases import ALL, OSD


def _run(case=OSD):
    res = place(parse_text(case.questionnaire))
    dr = place_doors(res.rooms)
    a = assign(res.rooms)
    af = build_airflow(res.rooms, dr.doors, a)
    return res, dr, a, af, build(res.rooms, dr.doors, a, af.arrows)


# ───────────────────────────── 패스박스
def test_자재_경계에만_패스박스를_놓는다():
    """사람 갈래에는 안 놓는다. **물건이 지나는 자리**가 패스박스 자리다."""
    res, _dr, _a, _af, op = _run()
    lane = {s.room_no: getattr(s, "lane", None) for s in res.rooms}
    assert op.pass_boxes
    for pb in op.pass_boxes:
        assert "material" in {lane.get(pb.a), lane.get(pb.b)}


def test_등급이_같으면_패스박스가_아니다():
    """등급이 안 바뀌면 경계가 아니다. 아무 데나 놓으면 도면이 어지럽다."""
    res, _dr, _a, _af, op = _run()
    g = {s.room_no: s.grade for s in res.rooms}
    for pb in op.pass_boxes:
        assert g[pb.a] != g[pb.b], pb


def test_패스박스_인터락은_선택이_아니다():
    """**양쪽이 동시에 열리면 등급 경계가 뚫린다.** 근거 4곳."""
    for c in ALL:
        _res, _dr, _a, _af, op = _run(c)
        for pb in op.pass_boxes:
            assert pb.interlock_required is True
            assert "인터락 필수" in pb.basis


def test_패스박스가_낮은_등급에서_높은_등급을_가리킨다():
    """어느 쪽이 청정 쪽인지 모르면 인터락 방향도 못 정한다."""
    _res, _dr, a, _af, op = _run()
    pa = {x.room_no: x.pressure_pa for x in a}
    for pb in op.pass_boxes:
        assert (pa[pb.a] or 0) <= (pa[pb.b] or 0)


def test_크기가_가장_흔한_값임을_밝힌다():
    """**가장 흔하다는 것이 옳다는 뜻은 아니다.**"""
    _res, _dr, _a, _af, op = _run()
    assert all(pb.w_mm == PB_W_MM and pb.h_mm == PB_H_MM
               for pb in op.pass_boxes)
    assert any("가장 흔한 값" in n for n in op.notes)


# ───────────────────────────── 차압계
def test_차압계는_화살표가_있는_자리에만():
    """**동압 구간에 달면 잴 것이 없다.**"""
    _res, _dr, _a, af, op = _run()
    assert len(op.gauges) == len(af.arrows)
    pairs = {frozenset((x.frm, x.to)) for x in af.arrows}
    for g in op.gauges:
        assert frozenset((g.a, g.b)) in pairs


def test_차압계_종류를_고르지_않는다():
    """참고도면 시트3 이 아날로그 21 : 디지털 7 로 섞어 쓴다. 발주처가 정한다."""
    _res, _dr, _a, _af, op = _run()
    for g in op.gauges:
        assert g.kind is None
        assert "발주처가 정한다" in g.basis


def test_차압계에_차압값이_붙는다():
    _res, _dr, _a, _af, op = _run()
    assert all(g.diff_pa > 0 for g in op.gauges)


# ───────────────────────────── 안 하는 것
def test_마우스홀_에어커튼은_놓지_않는다():
    """**언제 쓰는지 근거가 없다.** 공정 설비를 알아야 한다."""
    _res, _dr, _a, _af, op = _run()
    assert any("마우스홀" in n and "근거가 없다" in n for n in op.notes)


def test_빈_입력도_터지지_않는다():
    op = build([], [], [], [])
    assert op.pass_boxes == [] and op.gauges == []


# ───────────────────────────── 그리기
def test_그린_것이_다시_읽힌다(tmp_path):
    res, _dr, _a, _af, op = _run()
    doc = ezdxf.new(setup=True)
    for ly in ("패스박스", "차압계"):
        doc.layers.add(ly)
    npb, ng = draw(doc.modelspace(), op)
    assert (npb, ng) == (len(op.pass_boxes), len(op.gauges))
    p = tmp_path / "x.dxf"
    doc.saveas(p)
    back = ezdxf.readfile(str(p))
    txt = [e.dxf.text for e in back.modelspace() if e.dxftype() == "TEXT"]
    assert any(t.startswith("P/B ") for t in txt)
    assert "DPG" in txt
