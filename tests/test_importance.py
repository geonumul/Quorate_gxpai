"""중요도 LEVEL 1~5. **분류 기준과 우선순위는 864 도면이 적어 놓았다.**"""
from __future__ import annotations

import pytest

from gxpai.generate.importance import LEVELS, build, level_of, to_table

RANK = {"A": 5, "B": 4, "C": 3, "D": 2, "CNC": 1, "NC": 0}
CMIN = RANK["D"]


def _lv(name, grade):
    return level_of(name, grade, RANK, CMIN)[0]


def test_노출을_청정도보다_먼저_본다():
    """범례 우선순위 a) 노출여부 b) 노출정도 c) 청정도.

    청정도를 먼저 보면 순서가 뒤집힌다 - 같은 D 구역에 타정실(1)과 전실(3)이 있다.
    """
    assert _lv("타정실", "D") == 1
    assert _lv("전실", "D") == 3
    assert _lv("포장실", "D") == 2


@pytest.mark.parametrize("n", ["칭량실", "혼합실", "과립실", "타정실", "코팅실",
                               "충전실", "조제실", "여과실"])
def test_지속_노출은_핵심지역(n):
    """`공정 진행중 지속적인 의약품 노출, 분진발생` - [Core & Critical Area]"""
    assert _lv(n, "D") == 1


@pytest.mark.parametrize("n", ["포장실", "공정검사실", "검체채취실", "반제품보관실"])
def test_부분_노출은_중요지역(n):
    """`공정 시작시 투입 또는 회수시 부분 노출` - [Major Area]"""
    assert _lv(n, "D") == 2


@pytest.mark.parametrize("n", ["전실", "갱의실", "탈의실", "에어락", "청정복도"])
def test_노출이_없으면_일반지역(n):
    """`중요 및 핵심구역의 준비구역` 이 여기 들어간다 - [Minor Area]"""
    assert _lv(n, "D") == 3


def test_청정도_비관리구역은_4나_5다():
    assert _lv("자재보관실", "CNC") == 4
    assert _lv("사무실", "NC") == 5
    assert _lv("휴게실", "NC") == 5


def test_비관리구역에서는_노출_낱말이_등급을_못_이긴다():
    """CNC 창고에 `포장` 이 들어가도 청정도 관리구역이 아니면 1·2 가 안 된다."""
    assert _lv("포장자재보관실", "CNC") in (4, 5)


def test_등급을_모르면_안_정한다():
    """**5(비관리)로 채우면 사무실로 둔갑한다.**"""
    assert _lv("미상실", None) is None
    assert _lv("미상실", "ZZZ") is None


class _S:
    def __init__(self, no, name, grade, kind="room"):
        self.room_no, self.name, self.grade, self.kind = no, name, grade, kind


def test_못_정한_방을_세어_준다():
    r = build([_S("1", "타정실", "D"), _S("2", "미상실", None)])
    assert r.unknown == ["미상실"]
    assert any("비워 뒀다" in n for n in r.notes)


def test_제안이라고_적는다():
    r = build([_S("1", "타정실", "D")])
    assert any("제안이지 확정이 아니다" in n for n in r.notes)
    assert any("864" in n for n in r.notes)


def test_중요도와_오염도가_다른_축이라고_적는다():
    """라벨이 똑같이 LEVEL 1~5 라 섞이기 쉽다."""
    r = build([_S("1", "타정실", "D")])
    assert any("오염도" in n and "다른 축" in n for n in r.notes)


def test_다섯_단계가_다_있다():
    assert set(LEVELS) == {1, 2, 3, 4, 5}
    assert LEVELS[1][0] == "핵심지역" and LEVELS[5][0] == "비관리지역"


def test_표에_영문_구분과_근거가_같이_나온다():
    t = to_table(build([_S("1", "타정실", "D")]))
    assert t[0]["중요도"] == "LEVEL 1"
    assert "Core & Critical" in t[0]["영문"]
    assert "864" in t[0]["근거"]
