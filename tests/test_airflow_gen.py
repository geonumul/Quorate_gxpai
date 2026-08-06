"""기류 화살표·에어락 유형·인터락 **생성** 시험 (`generate/airflow.py`).

`test_airflow.py` 는 도면에서 풍량을 **읽는** 쪽이다. 여기는 **내는** 쪽이다.

셋 다 이미 가진 것에서 나온다. 차압에서 방향이, 등급에서 유형이,
에어락이라는 사실에서 인터락 요구가 나온다. 새로 물어볼 것이 없다.
"""
from __future__ import annotations

import ezdxf

from gxpai.generate.airflow import build, draw_arrows, draw_interlocks
from gxpai.generate.assign import assign
from gxpai.generate.csp import place
from gxpai.generate.doors import place_doors
from gxpai.ingest.questionnaire import parse_text
from gxpai.scenario.cases import ALL, OSD


def _run(case=OSD):
    res = place(parse_text(case.questionnaire))
    dr = place_doors(res.rooms)
    return res, dr, build(res.rooms, dr.doors, assign(res.rooms))


# ───────────────────────────── 기류
def test_화살표가_높은_데서_낮은_데로_간다():
    """차압이 방향을 정한다. 거꾸로 그리면 도면이 거짓말을 한다."""
    res, _dr, af = _run()
    pa = {a.room_no: a.pressure_pa for a in assign(res.rooms)}
    assert af.arrows
    for a in af.arrows:
        assert pa[a.frm] > pa[a.to], (a.frm, a.to)


def test_동압_구간에는_화살표를_안_그린다():
    """**안 그리는 것이 정보다.**

    1068·1089 범례가 '차압계 설치가 요구되지 않는 위치'를 따로 표시한다.
    아무 데나 화살표를 그리면 '여기 기류가 관리된다'고 말하는 것이 된다.
    """
    res, dr, af = _run()
    pa = {a.room_no: a.pressure_pa for a in assign(res.rooms)}
    drawn = {frozenset((a.frm, a.to)) for a in af.arrows}
    for d in dr.doors:
        x, y = pa.get(d.a), pa.get(d.b)
        if x is not None and y is not None and x == y:
            assert frozenset((d.a, d.b)) not in drawn


def test_압력을_모르면_방향도_모른다():
    """등급 없는 방에는 압력이 없다. 없으면 화살표도 없다."""
    res, dr, _af = _run()
    assert build(res.rooms, dr.doors, []).arrows == []


def test_화살표에_차압과_근거가_붙는다():
    _res, _dr, af = _run()
    assert all(a.diff_pa > 0 for a in af.arrows)
    assert all(a.basis for a in af.arrows)


# ───────────────────────────── 에어락 유형
def test_등급이_다르면_Cascade_다():
    """**Bubble/Sink 는 양쪽 등급이 같을 때만** 쓴다(859/771/994/1077 범례).

    우리 경계 에어락은 등급이 다른 구역을 잇는다. Cascade 말고는 없다.
    """
    for c in ALL:
        _res, _dr, af = _run(c)
        assert af.airlocks
        for al in af.airlocks:
            if len(al["이웃 등급"]) >= 2:
                assert al["유형"] == "Cascade", al


def test_등급이_같으면_유형을_비워_둔다():
    """Cascade / Bubble / Sink 가 다 가능하다. **고르면 지어내는 것이다.**"""
    _res, _dr, af = _run()
    for al in af.airlocks:
        if len(al["이웃 등급"]) < 2:
            assert al["유형"] is None
            assert "우리가 고르면" in al["근거"]


def test_에어락마다_근거가_붙는다():
    _res, _dr, af = _run()
    for al in af.airlocks:
        assert al["근거"].strip()


# ───────────────────────────── 인터락
def test_문이_둘_이상인_에어락은_인터락을_요구한다():
    """별표1 제4호 파목 - 양쪽 문이 동시에 열리면 에어락이 아니다."""
    _res, _dr, af = _run()
    assert af.interlocks
    for it in af.interlocks:
        assert it["요구"] == (it["문 수"] >= 2)


def test_인터락_장치_종류를_지어내지_않는다():
    """전기식·기계식·경보 중 무엇인지 **모른다.** 위치만 표시한다."""
    _res, _dr, af = _run()
    for it in af.interlocks:
        assert it["장치"] is None
        assert "별표1" in it["근거"]


# ───────────────────────────── 그리기
def test_화살표를_그린다():
    _res, _dr, af = _run()
    doc = ezdxf.new(setup=True)
    doc.layers.add("기류")
    n = draw_arrows(doc.modelspace(), af.arrows)
    assert n == len(af.arrows)
    # 몸통 하나 + 머리 둘
    assert sum(1 for e in doc.modelspace() if e.dxftype() == "LINE") == n * 3


def test_인터락_표시를_그린다():
    res, _dr, af = _run()
    doc = ezdxf.new(setup=True)
    doc.layers.add("인터락")
    n = draw_interlocks(doc.modelspace(), af.interlocks, res.rooms)
    assert n == sum(1 for i in af.interlocks if i["요구"])
    txt = [e.dxf.text for e in doc.modelspace() if e.dxftype() == "TEXT"]
    assert txt and all(t == "ITL" for t in txt)


def test_빈_입력도_터지지_않는다():
    af = build([], [], [])
    assert af.arrows == [] and af.airlocks == [] and af.interlocks == []


def test_한계를_적는다():
    """**차압이 바뀌면 방향도 바뀐다.** 확정으로 읽히면 안 된다."""
    _res, _dr, af = _run()
    joined = " ".join(af.notes)
    assert "배정한 차압에서 낸 방향" in joined
    assert "안 그리는 것이 정보다" in joined


# ───────────────────────────── 경계 사슬 순서 (회귀)
def test_경계_사슬_등급이_오르내리지_않는다():
    """**회귀 시험.** 전실을 갱의실 뒤에 놨더니 등급이

        복도(NC) -> 탈의실(CNC) -> 전실(NC) -> 복도(CNC)

    로 올라갔다 내려갔다 다시 올라갔다. 더러운 쪽에서 들어가 갱의하고
    깨끗한 쪽으로 나오는 것이 동선이니 전실이 먼저다.
    그 결과 탈의실의 이웃 등급이 한 종류뿐이라 에어락 유형도 못 정했다.
    """
    for c in ALL:
        _res, _dr, af = _run(c)
        undecided = [a for a in af.airlocks if a["유형"] is None]
        assert not undecided, (c.key, undecided)
