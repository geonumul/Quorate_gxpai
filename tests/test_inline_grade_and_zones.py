# -*- coding: utf-8 -*-
"""이름 안에 박힌 등급, 그리고 구역 단위 청정도 표. 신규 (2026-07-24).

## 무엇을 놓치고 있었나

주사제 도면은 등급을 따로 안 적고 **방 이름에 붙여** 놨다.

    청정복도1 (Grade D) 약 2.1M
    조제복도 (Grade C)

`grades.py` 의 정규식이 `^[(]...[)]$` 로 묶여 있어서 **한 건도 못 잡았다.**
예외도 안 나고, 0건이었다. 등급이 0건이면 ADJ-001, PRES-001 같은 등급 규칙이
전부 "판정 대상 없음"으로 조용히 지나간다. 무균 규칙 5종이 여태 아무것도
안 걸린 이유가 이거다.

실측으로 04_주사제필러 30건 + 12건, 05_주사제 1건을 놓치고 있었다.
고친 뒤 0건 -> 60건(방 9개 x 도면 5벌).

## 여기서 잠그는 것

1. 이름 안에 박힌 등급을 잡는다
2. 구역 단위 표(AHU-203 ... Grade C)는 **방 등급으로 끌려오지 않는다**
3. ACH 표에서 등급, 값 짝이 **뒤집혀 있어도** 물리로 바로잡는다
"""
from __future__ import annotations

import ezdxf
import pytest

from gxpai.ingest.extractors.cleanliness_table import CleanlinessTableExtractor
from gxpai.ingest.extractors.grades import GradeExtractor

PROFILE = {
    "floorplan": {
        "room_layers": ["RM"],
        "room_no_regex": r"^\(?(\d{3,4})\)?$",
    },
    "label_entity_types": ["TEXT", "MTEXT"],
}


def _doc(texts):
    """(레이어, 문자열, x, y) 목록으로 최소 DXF 를 만든다."""
    doc = ezdxf.new()
    msp = doc.modelspace()
    for layer, s, x, y in texts:
        if layer not in doc.layers:
            doc.layers.add(layer)
        msp.add_text(s, dxfattribs={"layer": layer, "insert": (x, y)})
    return doc


def test_이름에_박힌_등급을_잡는다():
    doc = _doc([
        ("RM", "2028", 0, 0),
        ("RM", "조제복도 (Grade C)", 0, 300),
        ("RM", "2022", 5000, 0),
        ("RM", "청정복도1 (Grade D) 약 2.1M", 5000, 300),
    ])
    got = {r.payload["room_no"]: r.payload["grade"]
           for r in GradeExtractor().extract(doc, PROFILE)}
    assert got == {"2028": "C", "2022": "D"}


def test_괄호앞에_한글이름이_없으면_방등급이_아니다():
    """'AHU-203 의약품 조제 및 충전 구역 (Grade C)' 는 **구역 표**다.

    이걸 방 등급으로 받으면 표 근처 방들이 엉뚱한 등급을 뒤집어쓴다.
    AHU 번호가 앞에 오므로 괄호 앞 조각에 한글이 없다 - 그걸로 가른다.
    """
    doc = _doc([
        ("RM", "2028", 0, 0),
        ("RM", "AHU-203 (Grade C)", 0, 300),
    ])
    assert GradeExtractor().extract(doc, PROFILE) == []


def test_단독_등급라벨은_여전히_잡힌다():
    """예전 경로를 깨뜨리지 않았는지. 기준 시설 참고도면이 이 꼴이다."""
    doc = _doc([
        ("RM", "2028", 0, 0),
        ("RM", "(D)", 0, 300),
    ])
    got = GradeExtractor().extract(doc, PROFILE)
    assert [(r.payload["room_no"], r.payload["grade"], r.payload["source"])
            for r in got] == [("2028", "D", "grade_text")]


def test_이름에_박힌_등급이_멀리있는_라벨을_이긴다():
    """가까운 것이 이겨야 한다. 이름과 한 문자열이면 그 방 것이 확실하다."""
    doc = _doc([
        ("RM", "2028", 0, 0),
        ("RM", "조제복도 (Grade C)", 0, 400),
        ("RM", "(B)", 0, 200),            # 더 가깝지만 옆방 것일 수 있다
    ])
    got = {r.payload["room_no"]: (r.payload["grade"], r.payload["source"])
           for r in GradeExtractor().extract(doc, PROFILE)}
    assert got["2028"] == ("C", "grade_inline")


# ── 구역 단위 청정도 표 ──────────────────────────────────────

ZONE_PROFILE = {"cleanliness": {"table_layers": ["0"]},
                "label_entity_types": ["TEXT", "MTEXT"]}


def test_AHU_구역과_등급을_읽는다():
    doc = _doc([
        ("0", "AHU-105 무균 시험실 구역 (Grade B)", 0, 0),
        ("0", "AHU-203 의약품 조제 및 충전 구역 (Grade C)", 0, 100),
    ])
    zones = [r.payload for r in CleanlinessTableExtractor().extract(doc, ZONE_PROFILE)
             if r.kind == "cleanliness_zone"]
    assert {z["ahu"]: z["grade"] for z in zones} == {"AHU-105": "B", "AHU-203": "C"}


@pytest.mark.parametrize("line", [
    "(Grade C, Grade D) 20,30회/hr 이상",       # 값이 등급 순서와 **반대**
    "(Grade C, Grade D)–  30, 20회/hr 이상",    # 이건 순서대로
])
def test_ACH_짝이_뒤집혀도_바로잡는다(line):
    """같은 도면에 두 표기가 **다 나온다.** 실측이다.

    앞뒤 순서를 믿으면 C 와 D 가 뒤바뀐다. 청정도가 높을수록 환기를 많이 하므로
    **더 깨끗한 등급에 큰 값**을 준다는 물리로 바로잡는다.
    """
    doc = _doc([("0", line, 0, 0)])
    ach = [r.payload["ach_by_grade"]
           for r in CleanlinessTableExtractor().extract(doc, ZONE_PROFILE)
           if r.kind == "ach_standard"]
    assert ach == [{"C": 30, "D": 20}]


def test_ACH_는_판정에_바로_쓰지_않는다():
    """설계사가 도면에 적은 값이지 발주처가 확인해 준 자사 기준서가 아니다."""
    doc = _doc([("0", "(Grade C, Grade D) 20,30회/hr 이상", 0, 0)])
    rec = next(r for r in CleanlinessTableExtractor().extract(doc, ZONE_PROFILE)
               if r.kind == "ach_standard")
    assert "보류" in rec.payload["판단"]
