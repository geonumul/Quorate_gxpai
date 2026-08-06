# -*- coding: utf-8 -*-
"""FD-001 식품 작업장 분리. 신규 (2026-07-24).

## 이 규칙에서 제일 조심할 것은 '창고'다

    NON_FOOD_WORDS 에 '창고' 가 있다. 그런데 원료창고, 자재창고, 냉장창고는
    **식품 취급 시설이라 작업장 쪽**이다.

'창고'만 보고 식품 외 용도로 몰면 제조실과 원료창고가 붙어 있다는 이유로
거짓 위반이 쏟아진다. 식품 공장에서 그건 지극히 정상인 배치다.

HF-001 에서 '일반복도'가 '복도'로 걸려 판정을 놓친 것과 같은 종류의 함정이다.
낱말 검사 순서가 곧 판정 결과다.

## 문이 있으면 위반인가. 아니다

HACCP 고시가 분리를 '벽ㆍ층 등에 의하여 별도의 방으로 구별되는 경우'로 정의한다.
문이 달려도 별도의 방은 별도의 방이다. 그래서 **위반이라 단정하지 않는다.**
확인 대상으로만 올린다. 이 시험이 그 태도를 잠근다.
"""
from __future__ import annotations

from gxpai.compliance.checks._model import AdjPair, RoomView
from gxpai.compliance.checks.fd_001 import evaluate, side_of


def _rooms(pairs):
    return [RoomView(room_no=no, name=nm, grade=None, regime=None, area_m2=None)
            for no, nm in pairs]


def _adj(a, b):
    return [AdjPair(a=a, b=b, via_door=True)]


def test_제조실과_사무실이_붙으면_확인대상():
    rooms = _rooms([("101", "제조가공실"), ("102", "사무실")])
    got = evaluate(_adj("101", "102"), rooms, {})
    assert len(got) == 1
    assert got[0]["severity"] == "minor"
    assert "식품제조ㆍ가공 외의 용도" in got[0]["evidence"]["원문"]


def test_원료창고는_작업장쪽이다():
    """'창고'가 NON_FOOD_WORDS 에 있다는 이유로 걸리면 안 된다.

    식품 공장에서 제조실과 원료창고가 붙어 있는 건 정상이다.
    이걸 위반으로 내면 리포트가 쓰레기가 되고 아무도 안 읽는다.
    """
    rooms = _rooms([("101", "제조가공실"), ("102", "원료창고")])
    assert evaluate(_adj("101", "102"), rooms, {}) == []


def test_낱말_판정_순서():
    assert side_of("원료창고") == "작업장"
    assert side_of("자재창고") == "작업장"
    assert side_of("냉장보관실") == "작업장"
    assert side_of("제조가공실") == "작업장"
    assert side_of("기계실") == "식품외"
    assert side_of("숙직실") == "식품외"
    assert side_of("복도") is None            # 통로는 어느 쪽도 아니다
    assert side_of("주차장") == "식품외"
    assert side_of(None) is None
    assert side_of("알 수 없는 방") is None    # 모르면 판정하지 않는다


def test_문_정보가_없으면_판정하지_않는다():
    """via_door 가 전부 None 은 '문이 없다'가 아니라 '문 정보가 없다'다.

    이 구분을 다섯 번 넘게 틀렸다. [] 와 None 은 다르다.
    """
    rooms = _rooms([("101", "제조가공실"), ("102", "사무실")])
    adj = [AdjPair(a="101", b="102", via_door=None)]
    assert evaluate(adj, rooms, {}) == []


def test_같은_쪽끼리는_안_걸린다():
    rooms = _rooms([("101", "제조가공실"), ("102", "포장실")])
    assert evaluate(_adj("101", "102"), rooms, {}) == []


def test_위반이라_단정하지_않는다():
    """조문상 문이 곧 분리 위반은 아니다. 그 태도가 문구에 남아 있어야 한다."""
    rooms = _rooms([("101", "제조가공실"), ("102", "기계실")])
    ev = evaluate(_adj("101", "102"), rooms, {})[0]
    assert "단정하지" in ev["message"]
    assert "보류" in ev["evidence"]["판단"]
    assert "별도의 방" in ev["evidence"]["분리의_정의"]


def test_같은_쌍을_두_번_내지_않는다():
    rooms = _rooms([("101", "제조가공실"), ("102", "사무실")])
    adj = [AdjPair(a="101", b="102", via_door=True),
           AdjPair(a="102", b="101", via_door=True)]
    assert len(evaluate(adj, rooms, {})) == 1
