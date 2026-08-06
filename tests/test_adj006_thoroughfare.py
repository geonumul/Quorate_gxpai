# -*- coding: utf-8 -*-
"""ADJ-006 - 작업소를 통로로 쓰고 있다. 신규 (2026-07-14).

조문: 별표17 제3.2.1호 마목
    "작업소, 보관소 및 품질관리구역은 해당 장소에서 작업을 하지 않는 작업원의
     통로로 사용되지 아니하여야 한다"

완제(별표17) 조문이라 우리 기준 시설에 실제로 적용된다.

## 이 시험이 지키는 것

1. 단절점 알고리즘이 정확할 것. 여기가 틀리면 규칙 전체가 거짓말을 한다.
2. 복도, 전실, 갱의실이 단절점인 것은 정상이다. 그게 그것들의 존재 이유다.
3. **같은 공정 단위의 부속실은 위반이 아니다.**
   처음 돌렸을 때 기준 시설에서 6건이 나왔는데 4건이 이것이었다:
       과립1실 -> 과립액 조제1실,  코팅2실 -> 코팅액 조제2실 ...
   조제실은 그 공정에 딸린 부속실이다. 거기 들어가는 사람은 그 구역 작업자다.
   조문은 "작업을 하지 않는 작업원의 통로"를 금지한다. 이건 위반이 아니다.
4. 문 데이터가 없으면 판정하지 않는다.
"""
from __future__ import annotations

from gxpai.compliance.checks import adj_006
from gxpai.compliance.checks._model import AdjPair, RoomView

CFG = {"enabled": True}


def _rooms(*pairs):
    return [RoomView(room_no=no, name=nm) for no, nm in pairs]


def _doors(*pairs):
    return [AdjPair(a=a, b=b, via_door=True) for a, b in pairs]


# ── 단절점 알고리즘 ──────────────────────────────────────────────
def _g(pairs):
    d: dict = {}
    for a, b in pairs:
        d.setdefault(a, set()).add(b)
        d.setdefault(b, set()).add(a)
    return d


def test_단절점_알고리즘이_정확하다():
    """여기가 틀리면 규칙 전체가 거짓말을 한다."""
    ap = adj_006._articulation_points
    assert ap(_g([("A", "B"), ("B", "C")])) == {"B"}                  # 사슬
    assert ap(_g([("A", "B"), ("B", "C"), ("C", "A")])) == set()      # 삼각형
    assert ap(_g([("B", "A"), ("B", "C"), ("B", "D")])) == {"B"}      # 별
    assert ap(_g([("A", "B"), ("B", "C"), ("C", "A"), ("C", "D")])) == {"C"}
    assert ap(_g([("A", "B")])) == set()                              # 간선 하나
    assert ap(_g([("A", "B"), ("C", "D")])) == set()                  # 덩어리 둘


# ── 규칙 ─────────────────────────────────────────────────────────
def test_작업소가_통로면_위반이다():
    """복도 - 타정실 - 포장실. 타정실을 지나야만 포장실에 갈 수 있다."""
    v = adj_006.evaluate(
        _doors(("1", "2"), ("2", "3")),
        _rooms(("1", "복도"), ("2", "타정실"), ("3", "포장실")),
        CFG)
    assert len(v) == 1
    assert v[0]["rooms"] == ["2"]
    assert "타정실" in v[0]["message"]


def test_복도가_통로인_것은_정상이다():
    """복도는 통로로 쓰라고 만든 공간이다. 이걸 위반으로 찍으면 안 된다."""
    assert adj_006.evaluate(
        _doors(("1", "2"), ("2", "3")),
        _rooms(("1", "타정실"), ("2", "복도"), ("3", "포장실")),
        CFG) == []


def test_전실과_갱의실도_통로가_본래_용도다():
    for passage in ("전실", "에어락", "갱의실(남)", "탈의실(여)A", "1차 갱의실"):
        assert adj_006.evaluate(
            _doors(("1", "2"), ("2", "3")),
            _rooms(("1", "타정실"), ("2", passage), ("3", "포장실")),
            CFG) == [], f"{passage} 는 통로가 본래 용도다"


def test_같은_공정_단위의_부속실은_위반이_아니다():
    """실도면에서 나온 거짓 위반 4건이 전부 이것이었다.

    과립액 조제실은 과립 공정에 딸린 부속실이다. 거기 들어가는 사람은 그 구역
    작업자다. 조문은 '작업을 하지 않는 작업원의 통로'를 금지한다.
    """
    for work, sub in [("(N)과립1실", "(N)과립액 조제1실"),
                      ("(N)과립2실", "(N)과립액 조제2실"),
                      ("(N)코팅1실", "(N)코팅액 조제1실"),
                      ("(N)코팅2실", "(N)코팅액 조제2실")]:
        v = adj_006.evaluate(
            _doors(("1", "2"), ("2", "3")),
            _rooms(("1", "복도"), ("2", work), ("3", sub)),
            CFG)
        assert v == [], f"{work} -> {sub} 는 같은 공정 단위다. 거짓 위반이다"


def test_다른_공정이면_위반으로_잡는다():
    """부속실 예외가 너무 넓으면 진짜 위반을 놓친다. 반대 방향도 지킨다."""
    v = adj_006.evaluate(
        _doors(("1", "2"), ("2", "3")),
        _rooms(("1", "복도"), ("2", "(N)PTP 1실"), ("3", "(N)부자재 반입 2실")),
        CFG)
    assert len(v) == 1


def test_기계실_사무실은_조문_대상이_아니다():
    """조문은 작업소, 보관소, 품질관리구역만 말한다."""
    for name in ("기계실", "공조실", "EPS-1", "사무실", "휴게실", "화장실"):
        assert adj_006.evaluate(
            _doors(("1", "2"), ("2", "3")),
            _rooms(("1", "타정실"), ("2", name), ("3", "포장실")),
            CFG) == [], f"{name} 은 조문 대상이 아니다"


def test_문_데이터가_없으면_판정하지_않는다():
    """via_door 가 전부 None = '문 정보가 없다'이지 '문이 없다'가 아니다.
    벽 인접으로 단절점을 계산하면 엉뚱한 답이 나온다."""
    adj = [AdjPair(a="1", b="2", via_door=None), AdjPair(a="2", b="3", via_door=None)]
    assert adj_006.evaluate(
        adj, _rooms(("1", "복도"), ("2", "타정실"), ("3", "포장실")), CFG) == []


def test_막다른_방은_통로가_아니다():
    """문이 하나뿐인 방은 통로가 될 수 없다."""
    assert adj_006.evaluate(
        _doors(("1", "2")), _rooms(("1", "복도"), ("2", "타정실")), CFG) == []


def test_검사_범위를_정직하게_밝힌다():
    """문 그래프에 없는 방은 검사조차 못 했다.
    '위반 없음'과 '검사 못 함'을 구분하지 않으면 리포트가 거짓말을 한다."""
    rooms = _rooms(("1", "복도"), ("2", "타정실"), ("3", "포장실"),
                   ("4", "창고"), ("5", "제조실"))       # 4, 5 는 문 그래프에 없다
    v = adj_006.evaluate(_doors(("1", "2"), ("2", "3")), rooms, CFG)
    assert len(v) == 1
    scope = v[0]["evidence"]["검사_범위"]
    assert "3개" in scope and "2개" in scope
    assert "검사 못 함" in scope


def test_게이트가_꺼져_있으면_돌지_않는다():
    assert adj_006.run(None, "run1", "f1", {"config": {"enabled": False}}) == []


# ── 기계실이면 조문이 하나 더 걸린다 ────────────────────────────
def test_기계실로_가는_통과동선은_조문이_두_개다():
    """별표17 제3.3호 사목: "가급적 유지관리를 위해 작업구역 밖에서 접근할 수 있어야 한다"

    유지관리 인원이 작업소를 가로질러 기계실에 간다면 그게 바로 이 조문이 피하려는
    상황이다. 참고도면의 F2I12(세척및무균준비실) -> F2I13(Auto clave 기계실)이 그렇다.

    별도 규칙(ADJ-007)을 만들지 않았다. 만들면 **같은 문을 두 번 보고**하게 된다.
    같은 위반에 조문을 하나 더 붙인다.
    """
    v = adj_006.evaluate(
        _doors(("1", "2"), ("2", "3")),
        _rooms(("1", "복도"), ("2", "세척실"), ("3", "Auto clave 기계실")),
        CFG)
    assert len(v) == 1
    extra = v[0]["evidence"]["함께_걸리는_조문"]
    assert extra is not None, "기계실인데 3.3 사목을 인용하지 않았다"
    assert "3.3호 사목" in extra["clause"]
    assert extra["해당_방"] == ["3"]


def test_기계실이_아니면_그_조문은_안_붙는다():
    """조문을 남발하면 신뢰가 떨어진다."""
    v = adj_006.evaluate(
        _doors(("1", "2"), ("2", "3")),
        _rooms(("1", "복도"), ("2", "(N)PTP 1실"), ("3", "(N)부자재 반입 2실")),
        CFG)
    assert len(v) == 1
    assert v[0]["evidence"]["함께_걸리는_조문"] is None
