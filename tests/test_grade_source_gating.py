# -*- coding: utf-8 -*-
"""제형 기본값으로 등급 규칙을 판정하지 않는다. 신규 (2026-07-24).

## 무슨 일이 있었나

주사제 시설(04_주사제필러)에 무균 규칙을 **처음으로** 돌렸다.
기준 시설이 완제라 별표1 규칙 5종은 그동안 계속 "적용 대상 아님"이었다.

ADJ-001 이 **16건**을 잡았다. 좋아할 뻔했다. 그런데 들여다보니 전부 이랬다.

    "2081(등급 B) <-> 2089(등급 D) 등급 2단계 차"
     ^^^^ 제형 기본값        ^^^^ 도면에서 읽음

    방 272개 중 등급 169개
       도면에서 읽음     9개  <- 사실
       제형 기본값 B   160개  <- 우리 가정

**우리 가정을 도면 값과 맞대 놓고 위반이라 부르고 있었다.**

제형 기본값은 1차 미팅 발언("주사제는 B 이상")에서 우리가 유추한 것이다.
그걸 복도, 사무실, 계단실까지 전부 깔아 놓았으니 위반이 안 나올 수가 없다.
근거 없는 관행을 법인 것처럼 판정하지 않는다는 철칙에 정면으로 어긋난다.

## 근거인 것과 아닌 것

    drawing          도면이 말한 것            근거다
    zone             사람이 프로파일에 지정한 것  근거다
    product_default  우리가 제형에서 유추한 것    **근거가 아니다**

## 0건으로 만드는 것도 위험하다

기본값 짝을 빼면 ADJ-001 이 0건이 된다. 그러면 리포트에
**"검사했고 위반 없음"** 이라고 찍힌다. 읽는 사람은 '깨끗하다'로 받아들인다.

처음에 사유 조건을 'n_real 이 적을 때'로 걸었다가 정확히 그 일이 났다.
진짜 등급이 9개라 조건에 안 걸렸고, 사유 없이 0건으로 나왔다.
-> 기본값이 **하나라도** 섞여 있으면 반드시 말한다.
"""
from __future__ import annotations

from gxpai.compliance.checks._model import AdjPair, RoomView
from gxpai.compliance.checks.adj_001 import evaluate

CFG = {"grade_rank": {"A": 4, "B": 3, "C": 2, "D": 1, "CNC": 0, "NC": 0},
       "max_jump": 1}


def _r(no, name, grade, source):
    return RoomView(room_no=no, name=name, grade=grade, grade_source=source)


def _adj(a, b):
    return [AdjPair(a=a, b=b, via_door=True)]


def test_둘_다_도면이면_판정한다():
    rooms = [_r("2081", "무균충전실", "B", "drawing"),
             _r("2089", "일반복도", "D", "drawing")]
    got = evaluate(_adj("2081", "2089"), rooms, CFG)
    assert len(got) == 1


def test_한쪽이_제형기본값이면_판정하지_않는다():
    """실제로 이 짝이 16건 나왔다. 전부 거짓이었다."""
    rooms = [_r("2081", "무균충전실", "B", "product_default"),
             _r("2089", "일반복도", "D", "drawing")]
    assert evaluate(_adj("2081", "2089"), rooms, CFG) == []


def test_양쪽_다_기본값이어도_판정하지_않는다():
    rooms = [_r("2081", "무균충전실", "B", "product_default"),
             _r("2089", "일반복도", "B", "product_default")]
    assert evaluate(_adj("2081", "2089"), rooms, CFG) == []


def test_사람이_지정한_구역은_근거다():
    """zone 은 프로파일에 사람이 적은 것이다. 우리 유추가 아니다.

    발주처가 등급 구역을 주면 이 경로로 들어오고, 그때 규칙이 켜진다.
    """
    rooms = [_r("2081", "무균충전실", "B", "zone"),
             _r("2089", "일반복도", "D", "zone")]
    assert len(evaluate(_adj("2081", "2089"), rooms, CFG)) == 1


def test_출처가_없으면_예전대로_판정한다():
    """grade_source 를 안 채우는 옛 데이터가 있다. 그것까지 막으면 기준 시설이 깨진다."""
    rooms = [_r("2081", "무균충전실", "B", None),
             _r("2089", "일반복도", "D", None)]
    assert len(evaluate(_adj("2081", "2089"), rooms, CFG)) == 1
