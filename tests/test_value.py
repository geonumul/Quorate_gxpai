"""값의 출처. **제안과 확정을 자료구조가 가른다.** 주기 문장으로 하면 섞인다."""
from __future__ import annotations

import pytest

from gxpai.core.value import Value, resolve, to_table, unresolved


def _v(val, basis, origin="design", key="pressure_pa", src=""):
    return Value(key=key, value=val, origin=origin, basis=basis,
                 source=src, room_no="D101")


# --- 만들 때 막는 것 ---------------------------------------------------------

def test_출처_없이는_못_만든다():
    with pytest.raises(TypeError):
        Value(key="pressure_pa", value=15)          # origin·basis 필수


def test_모르는_출처를_거부한다():
    with pytest.raises(ValueError, match="모르는 origin"):
        _v(15, "client", origin="아무거나")
    with pytest.raises(ValueError, match="모르는 basis"):
        _v(15, "아무거나")


def test_우리_제안을_발주처_요구로_못_넣는다():
    """**실수로도 못 하게 막는다.** 이게 이 모듈의 핵심이다."""
    with pytest.raises(ValueError, match="요구는 발주처·법령에서만"):
        _v(12.5, "proposal", origin="requirement")


def test_결함은_실측에만_있다():
    """논문의 이유 셋째. 계획에 결함을 적을 수는 없다."""
    Value(key="defect", value="누기", origin="measured", basis="extracted")
    with pytest.raises(ValueError, match="결함을 계획에"):
        Value(key="defect", value="누기", origin="design", basis="extracted")


# --- 고르기 ------------------------------------------------------------------

def test_발주처_값이_언제나_이긴다():
    r = resolve([_v(12.5, "proposal"), _v(15, "client"), _v(20, "precedent")])
    assert r.value == 15
    assert r.disagree                          # 다른 값이 있었다


def test_제안은_아무것도_못_밀어낸다():
    r = resolve([_v(12.5, "proposal"), _v(20, "extracted")])
    assert r.value == 20


def test_진_값을_버리지_않는다():
    """**어긋났다는 사실 자체가 발주처에 물을 거리다.**"""
    r = resolve([_v(15, "client"), _v(12.5, "proposal")])
    assert [v.value for v in r.rejected] == [12.5]
    assert "다른 값이 있었다" in r.why


def test_평균을_내지_않는다():
    """12.5 와 15 의 평균 13.75 는 **아무도 쓴 적 없는 값**이다."""
    r = resolve([_v(12.5, "client"), _v(15, "client")])
    assert r.value != 13.75


def test_세기가_같은데_값이_다르면_고르지_않는다():
    """동전 던지기를 하면 안 된다. **고를 근거가 없다고 말한다.**"""
    r = resolve([_v(12.5, "client"), _v(15, "client")])
    assert r.conflict and r.winner is None
    assert "우리가 고르지 않는다" in r.why


def test_같은_값이_여럿이면_충돌이_아니다():
    r = resolve([_v(15, "client"), _v(15.0, "client")])
    assert not r.conflict and r.value == 15


def test_1과_1점0을_다르다고_하지_않는다():
    r = resolve([_v(15, "client"), _v(15.0, "extracted")])
    assert not r.disagree


def test_같은_값이면_어긋난_것이_아니다():
    r = resolve([_v(15, "client"), _v(15, "proposal")])
    assert not r.disagree and "나머지도 같았다" in r.why


def test_후보가_없으면_없다고_한다():
    assert resolve([]).value is None


# --- 산출물 ------------------------------------------------------------------

def test_이긴_값만_내면_거짓말이_된다():
    t = to_table([resolve([_v(15, "client", src="RDR 표"), _v(12.5, "proposal")])])
    assert t[0]["값"] == 15
    assert t[0]["확정인가"] is True
    assert t[0]["다른 값이 있었나"][0]["값"] == 12.5


def test_제안값은_확정이_아니라고_적는다():
    t = to_table([resolve([_v(12.5, "proposal", src="979 도면 계단")])])
    assert t[0]["확정인가"] is False
    assert "제안" in t[0]["출처"]


def test_법령_값도_확정이다():
    t = to_table([resolve([_v(30000, "code", key="egress_mm",
                              src="건축법 시행령 제34조")])])
    assert t[0]["확정인가"] is True


def test_물어볼_것만_추린다():
    rs = [resolve([_v(15, "client")]),                       # 조용하다
          resolve([_v(15, "client"), _v(12.5, "proposal")]),  # 어긋났다
          resolve([_v(12.5, "client"), _v(15, "client")])]    # 충돌
    assert len(unresolved(rs)) == 2


def test_값과_출처를_떼어놓지_않는다():
    assert _v(15, "client").label() == "15 (설계/발주처)"
