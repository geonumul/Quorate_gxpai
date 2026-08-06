# -*- coding: utf-8 -*-
"""OPN-004 - **관찰창은 있어야 하지만 탈의실·갱의실은 예외다.**

발주처 F&DS(Clean Room) 5.1 이 그 예외를 문장으로 적었다.
규칙이 예외를 모르면 옷 갈아입는 방을 전부 위반으로 찍는다.
"""
from __future__ import annotations

from gxpai.compliance.checks import opn_004
from gxpai.compliance.checks._model import OpeningView, RoomView

CFG = {"enabled": True,
       "grade_rank": {"A": 5, "B": 4, "C": 3, "D": 2, "CNC": 1, "NC": 0},
       "clean_min_rank": 2}
ROOMS = [RoomView(room_no="101", name="충전실", grade="C"),
         RoomView(room_no="102", name="복도-2", grade="C"),
         RoomView(room_no="103", name="갱의실", grade="D"),
         RoomView(room_no="104", name="탈의실(남)", grade="CNC"),
         RoomView(room_no="105", name="기계실", grade="NC"),
         RoomView(room_no="106", name="미상실", grade=None)]


def _d(a, b, glass=None, kind="door"):
    return OpeningView(kind=kind, room_a_no=a, room_b_no=b,
                       has_sight_glass=glass, raw_label=f"{a}-{b}")


def test_청정실_문에_관찰창이_없으면_잡는다():
    v = opn_004.evaluate([_d("101", "102", False)], ROOMS, CFG)
    assert len(v) == 1 and v[0]["severity"] == "minor"


def test_갱의실과_탈의실은_예외다():
    """**F&DS 가 명시한 예외.** 들여다보이면 안 되는 방이다."""
    assert opn_004.evaluate([_d("102", "103", False)], ROOMS, CFG) == []
    assert opn_004.evaluate([_d("102", "104", False)], ROOMS, CFG) == []


def test_None_은_없다가_아니라_모른다():
    """관찰창 자료가 없는 시설의 전 문을 위반으로 찍으면 진짜 위반이 묻힌다."""
    assert opn_004.evaluate([_d("101", "102", None)], ROOMS, CFG) == []
    assert opn_004.evaluate([_d("101", "102", True)], ROOMS, CFG) == []


def test_비청정_구역은_대상이_아니다():
    assert opn_004.evaluate([_d("105", "105", False)], ROOMS, CFG) == []


def test_등급을_모르면_판정하지_않는다():
    assert opn_004.evaluate([_d("106", "106", False)], ROOMS, CFG) == []


def test_패스박스와_마우스홀은_여기서_안_본다():
    """패스박스 관찰창은 F&DS 가 따로 요구한다(양쪽 문에). 별도 규칙 감이다."""
    for k in ("pass_box", "pass_through", "mouse_hole", "window"):
        assert opn_004.evaluate([_d("101", "102", False, kind=k)], ROOMS, CFG) == []


def test_프로파일이_예외_낱말을_덮어쓴다():
    """회사마다 이름이 다르다. `Locker Room` `Changing Room`."""
    rooms = [RoomView(room_no="201", name="충전실", grade="C"),
             RoomView(room_no="202", name="Locker Room", grade="D")]
    # 기본 낱말에 LOCKER 가 있으니 예외다
    assert opn_004.evaluate([_d("201", "202", False)], rooms, CFG) == []
    # 프로파일이 낱말을 좁히면 위반이 된다 - **덮어쓰기가 먹는지 본다**
    cfg = {**CFG, "no_glass_words": ["탈의"]}
    assert len(opn_004.evaluate([_d("201", "202", False)], rooms, cfg)) == 1


def test_꺼져_있으면_아무것도_안_한다():
    assert opn_004.evaluate([_d("101", "102", False)], ROOMS, {}) == []
