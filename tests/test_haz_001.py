# -*- coding: utf-8 -*-
"""HAZ-001 위험물 옥내저장소 구조 기준.

**적용 관문이 이 규칙의 전부다.** 지정수량 미만이면 그 창고는 옥내저장소가 아니라
별표5 자체가 안 걸린다(위험물안전관리법 제5조제1항). 용제 몇 통 두는 창고에
1,000㎡ 기준을 들이대면 **없는 의무를 만들어내는 판정**이다.
"""
from __future__ import annotations

from dataclasses import dataclass

from gxpai.compliance.checks.haz_001 import evaluate

# 알코올류를 지정수량(400L)의 2.5배 두고, 별동 단층으로 확인된 상태
CFG = {"stored_liters": 1000, "designated_quantity_liters": 400,
       "hazard_group": "가", "separate_building": True,
       "storage_building_floors": 1}


@dataclass
class R:
    room_no: str
    name: str
    floor: str | None = "1F"
    area_m2: float | None = 300.0


def _sev(v, s):
    return [x for x in v if x.get("severity") == s]


def test_위험물_방이_없으면_볼_것이_없었다고_말한다():
    """**0건과 '볼 것이 없었다'는 다르다.**"""
    v = evaluate([R("A", "타정실")], CFG)
    assert v[0]["severity"] == "info"
    assert "통과한 것이 아니라" in v[0]["message"]


def test_저장량을_모르면_판정하지_않는다():
    v = evaluate([R("H", "위험물보관소")], dict(CFG, stored_liters=None))
    assert v[0]["severity"] == "blocked" and v[0]["판정"] == "못 함"
    assert "60중량% 단서" in v[0]["이유"]


def test_지정수량_미만이면_옥내저장소가_아니다():
    """별표5 를 들이대면 **없는 의무를 만들어내는 판정**이 된다."""
    v = evaluate([R("H", "용제보관소")], dict(CFG, stored_liters=100))
    assert v[0]["severity"] == "info" and "옥내저장소가 아니다" in v[0]["message"]


def test_바닥면적_상한을_넘으면_위반이다():
    """가목(제4류 특수인화물ㆍ제1석유류ㆍ알코올류) 1,000㎡."""
    rooms = [R("H1", "위험물보관소1", area_m2=700.0),
             R("H2", "위험물보관소2", area_m2=400.0)]
    v = _sev(evaluate(rooms, CFG), "major")
    assert v and "1,100㎡" in v[0]["message"]
    assert "1,000㎡" in v[0]["clause"]
    # 조문: '2 이상의 구획된 실이 있는 경우에는 각 실의 바닥면적의 합계'
    assert v[0]["evidence"]["바닥면적_합계_m2"] == 1100.0


def test_나목이면_상한이_2000이다():
    rooms = [R("H1", "위험물보관소", area_m2=1500.0)]
    assert _sev(evaluate(rooms, dict(CFG, hazard_group="나")), "major") == []
    assert _sev(evaluate(rooms, CFG), "major")          # 가목이면 초과


def test_위험물_구분을_모르면_판정하지_않는다():
    v = evaluate([R("H", "위험물보관소", area_m2=5000.0)],
                 dict(CFG, hazard_group=None))
    assert _sev(v, "blocked") and "가목인지 나목인지" in _sev(v, "blocked")[0]["이유"]
    assert not _sev(v, "major")


def test_다목은_격벽의_내화여부를_몰라_판정하지_않는다():
    v = evaluate([R("H", "위험물보관소", area_m2=5000.0)],
                 dict(CFG, hazard_group="다"))
    assert _sev(v, "blocked") and "격벽" in _sev(v, "blocked")[0]["이유"]


def test_면적을_모르는_방이_있으면_합계를_못_낸다():
    rooms = [R("H1", "위험물보관소1", area_m2=None),
             R("H2", "위험물보관소2", area_m2=400.0)]
    v = _sev(evaluate(rooms, CFG), "blocked")
    assert v and "합계" in v[0]["이유"]


def test_독립된_건축물이_아니면_위반이다():
    v = _sev(evaluate([R("H", "위험물보관소")], dict(CFG, separate_building=False)),
             "major")
    assert v and "독립된 건축물" in v[0]["message"]
    assert "Ⅰ.4" in v[0]["clause"]


def test_독립_건축물_여부를_모르면_판정하지_않는다():
    v = _sev(evaluate([R("H", "위험물보관소")], dict(CFG, separate_building=None)),
             "blocked")
    assert v and "독립된 건축물" in v[0]["이유"]


def test_여러_층이어도_인화점을_모르면_단정하지_않는다():
    """별표5 Ⅱ 는 제4류 중 **인화점 70℃ 이상**만 다층을 허용한다."""
    rooms = [R("H1", "위험물보관소1", floor="1F", area_m2=100.0),
             R("H2", "위험물보관소2", floor="2F", area_m2=100.0)]
    v = evaluate(rooms, dict(CFG, multistory_exempt=None))
    assert _sev(v, "blocked") and "인화점" in _sev(v, "blocked")[0]["이유"]
    assert not [x for x in _sev(v, "major") if "단층" in x["message"]]


def test_다층_특례_대상이_아니면_단층_위반이다():
    rooms = [R("H1", "위험물보관소1", floor="1F", area_m2=100.0),
             R("H2", "위험물보관소2", floor="2F", area_m2=100.0)]
    v = [x for x in _sev(evaluate(rooms, dict(CFG, multistory_exempt=False)), "major")
         if "단층" in x["message"]]
    assert v and "Ⅰ.5" in v[0]["clause"]
    # 처마높이는 **판정하지 않았다**고 근거에 적어야 한다
    assert "판정하지 않았다" in v[0]["evidence"]["처마높이"]


def test_저장창고_층수를_모르면_단층인지_못_정한다():
    """받은 층에만 없다는 것이 단층이라는 뜻은 아니다 - 우리는 3ㆍ4층만 받았다."""
    v = _sev(evaluate([R("H", "위험물보관소")],
                      dict(CFG, storage_building_floors=None)), "blocked")
    assert v and "단층인지" in v[0]["이유"]


def test_판정하지_않은_항목을_세어서_알린다():
    v = [x for x in evaluate([R("H", "위험물보관소")], CFG)
         if x["severity"] == "info"]
    assert v and "처마높이" in v[-1]["message"] and "보유공지" in v[-1]["message"]
