"""낱말 사전. **더하는지 바꾸는지 명시해야 한다.**"""
from __future__ import annotations

from pathlib import Path

import pytest

from gxpai.core.profile import Profile, load
from gxpai.core.words import check_pairs, merge, words_of

ROOT = Path(__file__).resolve().parent.parent / "profiles"
BASE = ("갱의", "탈의", "전실")


def test_안_주면_기본_그대로():
    """**낱말표는 없어도 판정이 된다.** 등급표와 다르다 - 덜 잡을 뿐이다."""
    assert merge(BASE, None) == BASE


def test_더하기():
    """같은 산업의 다른 제형. 무균에 `동결건조` 를 더한다."""
    assert merge(BASE, {"extend": ["퇴실"]}) == ("갱의", "탈의", "전실", "퇴실")


def test_바꾸기():
    """다른 산업. 반도체는 `갱의` 대신 `개싱` 이다."""
    assert merge(BASE, {"replace": ["개싱"]}) == ("개싱",)


def test_중복을_안_늘린다():
    assert merge(BASE, {"extend": ["갱의", "퇴실"]}).count("갱의") == 1


def test_공백과_대소문자를_같은_것으로_본다():
    assert merge(("air lock",), {"extend": ["AIRLOCK"]}) == ("air lock",)


def test_목록만_주면_거부한다():
    """더하는 것인지 바꾸는 것인지 모른다. **기본을 정하면 반대쪽이 조용히 틀린다.**"""
    with pytest.raises(TypeError):
        merge(BASE, ["그냥", "목록"])


def test_명시_안_하면_거부한다():
    with pytest.raises(ValueError, match="명시해야 한다"):
        merge(BASE, {"words": ["x"]})


def test_프로파일에서_꺼낸다():
    p = Profile(name="x", words={"gowning": {"extend": ["퇴실"]}})
    assert "퇴실" in words_of(p, "gowning", BASE)
    assert words_of(p, "airlock", BASE) == BASE      # 안 준 것은 기본
    assert words_of(None, "gowning", BASE) == BASE


def test_짝을_같이_안_옮기면_잡는다():
    """`충전실` 이 `전실` 을 품는다. 부정 표가 안 맞으면 무균충전실이 에어락이 된다."""
    p = Profile(name="x", words={"airlock": {"replace": ["개싱"]}})
    got = check_pairs(p)
    assert got and "not_airlock" in got[0]


def test_짝을_같이_옮기면_조용하다():
    p = Profile(name="x", words={"airlock": {"replace": ["개싱"]},
                                 "not_airlock": {"replace": ["개싱기계실"]}})
    assert check_pairs(p) == []


def test_더하기는_짝을_안_따진다():
    """기본 부정 표가 그대로 살아 있으므로 문제없다."""
    p = Profile(name="x", words={"airlock": {"extend": ["무균전실"]}})
    assert check_pairs(p) == []


# --- 실제 프로파일 ---------------------------------------------------------

def test_무균_프로파일이_낱말을_더한다():
    """**바꾸는 게 아니라 더한다** - 같은 GMP 라 기본 낱말이 그대로 유효하다."""
    p = load(ROOT / "gmp_sterile_v1.json")
    assert p.words
    assert all("extend" in v for v in p.words.values())
    assert check_pairs(p) == []


def test_무균_낱말이_실제로_먹는다():
    p = load(ROOT / "gmp_sterile_v1.json")
    got = words_of(p, "exposed_continuous", ("칭량", "혼합"))
    assert "동결건조" in got and "칭량" in got


def test_내용고형제는_낱말을_안_덮는다():
    """기본이 내용고형제에 맞춰져 있으므로 더할 것이 없다."""
    p = load(ROOT / "gmp_osd_v1.json")
    assert not p.words
    assert words_of(p, "gowning", BASE) == BASE


# --- 실제 모듈이 프로파일 낱말을 읽나 -------------------------------------

class _S:
    def __init__(self, no, name, grade, kind="room"):
        self.room_no, self.name, self.grade, self.kind = no, name, grade, kind


def test_중요도가_프로파일_낱말을_읽는다():
    """`적재실` 은 기본 낱말표에 없다. 무균 프로파일이 더하면 노출 공정이 된다."""
    from gxpai.generate.importance import build

    p = load(ROOT / "gmp_sterile_v1.json")
    r = [_S("1", "적재실", "B")]
    assert build(r).items[0].level == 3            # 기본: 노출 없음
    assert build(r, profile=p).items[0].level == 1  # 무균: 지속 노출


def test_훈증이_프로파일_낱말을_읽는다():
    from gxpai.generate.fumigation import build

    p = load(ROOT / "gmp_sterile_v1.json")
    r = [_S("1", "바이알세척실", "C")]
    assert build(r).zones == []                     # 기본: 대상 아님
    assert build(r, profile=p).zones[0].kind == "vhp_option"


def test_프로파일이_없어도_돈다():
    """**낱말표는 없어도 판정이 된다.** 등급표와 다르다."""
    from gxpai.generate.importance import build

    assert build([_S("1", "칭량실", "D")]).items[0].level == 1
