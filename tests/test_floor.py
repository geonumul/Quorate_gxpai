"""층. **1층이 기본값이 아니다.** 실제 시설은 2~5층인데 한 층으로 뭉개면 전부 틀린다."""
from __future__ import annotations

import pytest

from gxpai.generate.csp import place
from gxpai.ingest.questionnaire import SpecRoom, parse_floor, parse_text


@pytest.mark.parametrize(("s", "want"), [
    ("1층", "1F"), ("2F", "2F"), ("B1", "B1"),
    ("지하1층", "B1"), ("지상 3 층", "3F"), ("(4층)", "4F"),
    ("3층 제조부", "3F"),
])
def test_층_표기를_하나로_모은다(s, want):
    assert parse_floor(s) == want


def test_지하와_지상을_섞지_않는다():
    """지하 1층과 지상 1층을 같게 만들면 피난거리도 방화구획도 틀린다."""
    assert parse_floor("지하1층") != parse_floor("1층")


@pytest.mark.parametrize("s", ["칭량실", "2,700mm", "천장고 2.7m", "수량:3개", ""])
def test_층이_아닌_숫자를_층으로_읽지_않는다(s):
    """`2,700mm` 를 `2F` 로 읽으면 방이 엉뚱한 층으로 간다."""
    assert parse_floor(s) is None


def test_모르면_1층으로_안_채운다():
    """**빈 값과 1층은 다르다.** 채우면 실제 5층 시설이 1층으로 배치된다."""
    rooms = parse_text(
        "No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고\n"
        "1 | 칭량 | 칭량실 | ● | ● | D | 장비수량:2ea")
    assert rooms[0].floor is None


def test_비고에서_층을_읽는다():
    rooms = parse_text(
        "No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고\n"
        "1 | 포장 | 포장실 | ● | ● | D | B1 보관")
    assert rooms[0].floor == "B1"


def test_층이_여러_개면_배치기가_경고한다():
    """**조용히 한 평면에 뭉개면 안 된다.** 산출물이 1층짜리 시설처럼 보인다."""
    rs = [SpecRoom(name="칭량실", grade="D", needed=True, floor="1F"),
          SpecRoom(name="포장실", grade="D", needed=True, floor="2F"),
          SpecRoom(name="복도", grade="CNC", needed=True, floor="1F")]
    warns = place(rs).warnings
    assert any("층이 2개" in w for w in warns)
    assert any("틀린 근거로 판정된다" in w for w in warns)


def test_층이_하나면_조용하다():
    rs = [SpecRoom(name="칭량실", grade="D", needed=True, floor="1F")]
    assert not any("층이" in w for w in place(rs).warnings)


def test_층을_아예_모르면_조용하다():
    """층 정보가 없는 질의서까지 경고하면 **경고가 잡음이 된다.**"""
    rs = [SpecRoom(name="칭량실", grade="D", needed=True)]
    assert not any("층이" in w for w in place(rs).warnings)
