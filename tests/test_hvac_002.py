# -*- coding: utf-8 -*-
"""HVAC-002 유해물질 목적 필요환기량 (산안규칙 제430조).

**HVAC-001(청정도 ACH)과 절대 섞으면 안 된다.** 근거가 다르고 단위가 다르다.
그리고 적용 대상이 좁다 - '유기화합물'은 아무 용제가 아니라 **별표12 제1호 목록**이다.
`web/src/data/regulations.ts` 의 `VENT-RATE` 는 이 범위를 "유해물질을 취급하는
작업장"으로 넓혀 놨다. 없는 의무를 만들어내는 방향의 오류다. 여기서는 XML 원문만 봤다.

시험에 쓰는 물성치는 **계산 검산용 임의값**이다. 실제 물질의 값이 아니다.
"""
from __future__ import annotations

from dataclasses import dataclass

from gxpai.compliance.checks.hvac_002 import evaluate, required_cmh

# 24.1 x 1.0 x 1.0 x 1 / (100 x 100) x 10^6 = 2,410 ㎥/hr
IPA = {"name": "이소프로필알코올", "specific_gravity": 1.0,
       "molecular_weight": 100.0, "exposure_limit_ppm": 100.0,
       "usage_l_per_hr": 1.0, "k": 1}


@dataclass
class R:
    room_no: str
    name: str
    airflow_cmh: float | None = None
    design_airflow_cmh: float | None = None


def _cfg(**kw):
    c = {"substances_by_room": {"C1": [dict(IPA)]}}
    c.update(kw)
    return c


def _sev(v, s):
    return [x for x in v if x.get("severity") == s]


def test_계산식이_조문_그대로다():
    """작업시간 1시간당 필요환기량 = 24.1 x 비중 x 사용량 x K / (분자량 x 노출기준) x 10^6."""
    assert abs(required_cmh(IPA) - 2410.0) < 1e-6


def test_풍량이_모자라면_위반이다():
    v = _sev(evaluate([R("C1", "코팅실", design_airflow_cmh=2000.0)], _cfg()), "major")
    assert v and "2,410" in v[0]["message"]
    assert "제430조" in v[0]["clause"] and "전체환기장치" in v[0]["clause"]


def test_풍량이_넉넉하면_아무_말도_안_한다():
    assert evaluate([R("C1", "코팅실", design_airflow_cmh=3000.0)], _cfg()) == []


def test_발주처_설계풍량이_우리_합산값을_이긴다():
    """둘이 어긋나는 것이 곧 발견이다. 섞으면 신호가 사라진다."""
    room = R("C1", "코팅실", airflow_cmh=100.0, design_airflow_cmh=3000.0)
    assert evaluate([room], _cfg()) == []
    v = _sev(evaluate([R("C1", "코팅실", airflow_cmh=100.0)], _cfg()), "major")
    assert v[0]["evidence"]["풍량_출처"] == "도면 급기구 합산"


def test_에탄올은_별표12_제1호에_없어_적용_대상이_아니다():
    """**여기가 핵심이다.** 에탄올에 제430조를 들이대면 없는 의무를 만들어낸다.
    에탄올이 산안규칙 [별표 1] 위험물질에 품명으로 있는 것은 제17조(비상구) 축이다."""
    cfg = _cfg(substances_by_room={"C1": [dict(IPA, name="에탄올")]})
    v = evaluate([R("C1", "코팅실", design_airflow_cmh=1.0)], cfg)
    assert v[0]["severity"] == "info" and "적용 대상이 아니다" in v[0]["message"]
    assert not _sev(v, "major")


def test_목록에_있는지_모르는_물질은_판정하지_않는다():
    cfg = _cfg(substances_by_room={"C1": [dict(IPA, name="정체불명용제")]})
    v = evaluate([R("C1", "코팅실", design_airflow_cmh=1.0)], cfg)
    assert v[0]["severity"] == "blocked" and "별표 12" in v[0]["이유"]


def test_발주처가_직접_밝히면_그_값이_이긴다():
    cfg = _cfg(substances_by_room={"C1": [dict(IPA, name="정체불명용제", annex12=True)]})
    assert _sev(evaluate([R("C1", "코팅실", design_airflow_cmh=1.0)], cfg), "major")


def test_계수가_빠지면_빠진_칸의_이름을_말한다():
    """짐작해 채우면 **우리가 만든 값을 우리가 검사하게 된다.**"""
    sub = dict(IPA)
    sub["exposure_limit_ppm"] = None
    v = evaluate([R("C1", "코팅실", design_airflow_cmh=1.0)],
                 _cfg(substances_by_room={"C1": [sub]}))
    assert v[0]["severity"] == "blocked" and "노출기준" in v[0]["이유"]


def test_안전계수_K_는_1_2_3_뿐이다():
    v = evaluate([R("C1", "코팅실", design_airflow_cmh=1.0)],
                 _cfg(substances_by_room={"C1": [dict(IPA, k=5)]}))
    assert v[0]["severity"] == "blocked" and "K" in v[0]["이유"]


def test_혼합물질이면_각각의_환기량을_합한다():
    """제430조제2항 본문."""
    cfg = _cfg(substances_by_room={"C1": [dict(IPA), dict(IPA, name="IPA")]})
    v = _sev(evaluate([R("C1", "코팅실", design_airflow_cmh=4000.0)], cfg), "major")
    assert v and abs(v[0]["evidence"]["필요환기량_cmh"] - 4820.0) < 1e-6
    assert "본문" in v[0]["evidence"]["합산_근거"]


def test_상가작용이_없다고_밝히면_최댓값을_쓴다():
    """제430조제2항 **단서**. 사실이 있어야 쓴다."""
    cfg = _cfg(substances_by_room={"C1": [dict(IPA), dict(IPA, name="IPA")]},
               additive_effect=False)
    assert evaluate([R("C1", "코팅실", design_airflow_cmh=3000.0)], cfg) == []


def test_상가작용을_안_밝히면_본문을_쓰고_그렇다고_적는다():
    cfg = _cfg(substances_by_room={"C1": [dict(IPA), dict(IPA, name="IPA")]})
    v = _sev(evaluate([R("C1", "코팅실", design_airflow_cmh=100.0)], cfg), "major")
    assert "상가작용 유무를 안 밝혀" in v[0]["evidence"]["합산_근거"]


def test_풍량을_모르면_판정하지_않는다():
    v = evaluate([R("C1", "코팅실")], _cfg())
    assert v[0]["severity"] == "blocked" and v[0]["필요환기량_cmh"] == 2410.0


def test_물질_정보를_받은_방이_없으면_대상이_없다고_말한다():
    """0건이 아니다. **검사해서 통과한 것이 아니다.**"""
    v = evaluate([R("C1", "코팅실", design_airflow_cmh=1.0)], {})
    assert v[0]["severity"] == "info" and "통과한 것이 아니다" in v[0]["message"]


def test_도면에_없는_방을_주면_말해_준다():
    v = evaluate([R("X", "다른방")], _cfg())
    assert v[0]["severity"] == "blocked" and "그런 방이 도면에 없다" in v[0]["이유"]
