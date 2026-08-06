"""사용점(유틸리티) 위치도 시험.

유틸리티는 **방 속성**이다(012 `사용점 위치도`가 그렇게 적어 놓았다).
그런데 세 가지를 조심해야 한다 - 약어의 뜻, 생략 규칙, 수량 미정.
"""
from __future__ import annotations

import ezdxf

from gxpai.generate.csp import place
from gxpai.generate.utility import (
    BY_CODE,
    UTILITIES,
    build,
    draw,
    to_table,
    utilities_for,
)
from gxpai.ingest.questionnaire import parse_text
from gxpai.scenario.cases import ALL, OSD


# ───────────────────────────── 864 표를 재현하나
def test_864_방별_표를_그대로_낸다():
    """**규칙이 데이터를 맞춘 것이 아니라 데이터가 규칙을 골라 줬다.**

    864 사용점 위치도의 방별 표 전문이 근거다.
    """
    assert utilities_for("IBC 세척실") == ["PW", "IA", "SINK"]
    assert utilities_for("과립실") == ["PW", "IA", "SINK"]
    assert utilities_for("타정실") == ["IA"]
    assert utilities_for("원자재 시험실") == ["PW"]


def test_과립실과_과립액_조제실이_다르다():
    """864 가 둘을 다르게 적었다. 액체 조제실에는 압축공기가 없다.

    이것이 `_regime` 의 '액 붙으면 액체' 추정에 대한 **첫 실물 근거**다.
    """
    assert "IA" in utilities_for("과립실")
    assert "IA" not in utilities_for("과립액 조제실")
    assert utilities_for("과립액 조제실") == ["PW", "SINK"]


def test_앞에_붙은_구역_이름을_기능으로_읽지_않는다():
    """`칭량탈의실` 은 칭량 구역의 탈의실이지 칭량하는 방이 아니다.

    낱말 **바로 뒤에 `실`·`부스` 가 오거나 이름이 끝날 때**만 기능으로 본다.
    """
    assert utilities_for("칭량실") == ["IA"]
    assert utilities_for("칭량탈의실") == []
    assert utilities_for("칭량갱의실") == []
    assert utilities_for("칭량전 보관실") == []


# ───────────────────────────── 약어
def test_약어와_뜻을_함께_적는다():
    """**`code` 만으로는 유일하지 않다.**

    `PA` 가 864 에서는 Plant Air, 1116 에서는 Process Air 다.
    같은 도면 범례에서 `PS` 가 Plant Steam 과 Pure Steam 둘 다를 가리킨 적도 있다.
    """
    res = build(place(parse_text(OSD.questionnaire)).rooms)
    rows = to_table(res)
    assert rows
    for r in rows:
        for u in r["유틸리티"]:
            assert u["code"] and u["full_name"] and u["category"]
            assert u["full_name"] != u["code"]


def test_같은_뜻이_두_코드로_갈려_있다():
    """WFI 는 Cold 와 Hot, PS 는 Plant 와 Pure. 한 코드로 뭉치면 뜻이 사라진다."""
    names = {u.full_name for u in UTILITIES}
    assert "Water For Injection_Cold" in names
    assert "Water For Injection_Hot" in names
    assert "Plant Steam" in names and "Pure Steam" in names
    assert len({u.code for u in UTILITIES}) == len(UTILITIES)


# ───────────────────────────── 없다고 말하지 않는다
def test_생략_규칙을_없음으로_읽지_않는다():
    """012 주의문 - NC구역 화장실·탕비실·휴게실 상수는 **당연해서 생략**한다.

    **도면에 안 그려진 것이 없는 게 아니다.**
    """
    from gxpai.generate.dxf_writer import RoomShape

    sq = [(0, 0), (3000, 0), (3000, 3000), (0, 3000)]
    res = build([RoomShape("001", "화장실", None, sq)])
    assert res.points
    p = res.points[0]
    assert p.omitted is True
    assert "없는 것이 아니다" in p.basis


def test_수량과_자리를_적지_않는다():
    """012 주의문 - '상세설계 시 IA, PA 수량 및 세부적인 사용점 설치 위치에
    대하여 사용자 협의 후 설계에 반영'. **도면 자신이 나중에 정한다고 했다.**
    """
    res = build(place(parse_text(OSD.questionnaire)).rooms)
    for r in to_table(res):
        assert r["수량"] is None
        assert r["설치 위치"] is None
    assert any("나중에 정한다" in n for n in res.notes)


def test_모르는_방은_비운다():
    """아무거나 붙이면 **없는 배관을 그리는 것**이 된다."""
    res = build(place(parse_text(OSD.questionnaire)).rooms)
    assert res.unknown
    assert any("매핑을 모르는 방" in n for n in res.notes)
    # 비운 방은 표에도 안 들어간다
    named = {p.room_name for p in res.points}
    assert not (set(res.unknown) & named)


def test_한_시설의_값임을_밝힌다():
    res = build(place(parse_text(OSD.questionnaire)).rooms)
    assert any("한 시설의 값" in n for n in res.notes)
    assert any("약어만 보면 틀린다" in n for n in res.notes)


def test_프로파일이_이긴다():
    """제형·공정이 다르면 매핑이 달라진다."""
    mine = (("타정", ("PW",)),)
    assert utilities_for("타정실", mine) == ["PW"]


# ───────────────────────────── 그리기
def test_방마다_코드를_적는다(tmp_path):
    shapes = place(parse_text(OSD.questionnaire)).rooms
    res = build(shapes)
    doc = ezdxf.new(setup=True)
    doc.layers.add("사용점")
    n = draw(doc.modelspace(), res, shapes)
    assert n == len([p for p in res.points if p.codes])
    p = tmp_path / "u.dxf"
    doc.saveas(p)
    txt = [e.dxf.text for e in ezdxf.readfile(str(p)).modelspace()
           if e.dxftype() == "TEXT"]
    assert any("PW" in t for t in txt)


def test_모든_시나리오에서_터지지_않는다():
    for c in ALL:
        res = build(place(parse_text(c.questionnaire)).rooms)
        assert res.notes
        for p in res.points:
            assert all(code in BY_CODE for code in p.codes)


def test_빈_입력도_터지지_않는다():
    assert build([]).points == []
