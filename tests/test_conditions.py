"""질의서에서 온습도·차압 뽑기. **추정을 발주처 값으로 바꾸는 자리다.**"""
from __future__ import annotations

import pytest

from gxpai.ingest.questionnaire import parse_conditions as pc


def test_공정조건과_디자인조건은_다른_칸이다():
    """`18~24℃` 는 합격 범위, `21±2℃` 는 맞출 설정점. 한 칸에 담으면 못 쓴다."""
    got = pc("온도 공정 18~24℃ / 디자인 21±2℃")
    assert got["temp_process_c"] == [18.0, 24.0]
    assert got["temp_design_c"] == [21.0, 2.0]


def test_습도도_마찬가지():
    got = pc("습도 45~65%RH, 55±10%RH")
    assert got["humidity_process_pct"] == [45, 65]
    assert got["humidity_design_pct"] == [55, 10]


@pytest.mark.parametrize("s", ["여유율 20%", "가동률 80%", "예비율 10~15%"])
def test_맨_퍼센트를_습도로_읽지_않는다(s):
    """`%` 는 습도만의 기호가 아니다. `RH` 나 `습도` 가 있어야 습도다."""
    got = pc(s)
    assert not any(k.startswith("humidity") for k in got)


def test_차압_부호는_방향이다():
    """`-15Pa` 를 절댓값으로 만들면 **음압실이 양압실이 된다.**"""
    assert pc("차압 -15Pa")["pressure_pa"] == -15.0
    assert pc("차압 +15Pa")["pressure_pa"] == 15.0


def test_mmAq_는_Pa_로_바꾼다():
    assert pc("1.5mmAq")["pressure_pa"] == pytest.approx(14.7, abs=0.1)


def test_차압을_범위로_주면_범위로_받는다():
    """PRES-002 의 `diff_grade_pa` 가 이 모양이다."""
    assert pc("실간차압 10~15Pa")["pressure_range_pa"] == [10.0, 15.0]


def test_폭을_안_주면_0_으로_지어내지_않는다():
    got = pc("온도 22℃, 습도 50%RH")
    assert got["temp_setpoint_c"] == 22.0
    assert got["humidity_setpoint_pct"] == 50
    # 허용폭을 **안 준 것**이지 0 인 것이 아니다
    assert "temp_design_c" not in got and "humidity_design_pct" not in got


def test_없으면_아무것도_안_넣는다():
    assert pc("남,여 통합 Cabinet 수량:4ea") == {}
    assert pc("") == {}


def test_비고에서_같이_뽑힌다():
    from gxpai.ingest.questionnaire import parse_remark
    got = parse_remark("장비수량:2ea 온도 18~24℃ 차압 15Pa")
    assert got["equipment_count"] == 2
    assert got["temp_process_c"] == [18.0, 24.0]
    assert got["pressure_pa"] == 15.0


def test_뒤집힌_범위는_버린다():
    """`24~18℃` 는 오타다. 그대로 담으면 검증이 전부 불합격을 낸다."""
    assert "temp_process_c" not in pc("온도 24~18℃")


# ─────────────────────────────────────────────────────────────────────
# 2026-07-31. **인원을 남녀로 나눠 적는다.** 실제 질의서(지엘라파 2025-08-11).
#
#     인원수:남(10), 여(20)
#     인원수 신발장:남(10), 여(20)
#
# 콜론 뒤에 바로 숫자를 기대하던 정규식이 이걸 통째로 버렸다.
# 예외도 안 나고 0 도 아니고 그냥 칸이 안 생겼다 - 갱의실 규모 근거를 잃는다.
# ─────────────────────────────────────────────────────────────────────

def test_남녀_분리_인원을_뽑는다():
    from gxpai.ingest.questionnaire import parse_remark
    a = parse_remark("인원수:남(10), 여(20)", "탈의실(여)")
    assert a["capacity_male"] == 10 and a["capacity_female"] == 20


def test_실명이_어느_쪽인지_말해_준다():
    """**합치면 총원이 두 배가 된다.**

    같은 비고가 `탈의실(남)` 과 `탈의실(여)` 두 행에 똑같이 붙는다.
    합(30)을 두 방에 다 넣으면 60명이 된다. 실제는 30명이다.
    """
    from gxpai.ingest.questionnaire import parse_remark
    r = "인원수:남(10), 여(20)"
    assert parse_remark(r, "탈의실(남)")["capacity_persons"] == 10
    assert parse_remark(r, "탈의실(여)")["capacity_persons"] == 20
    # 남녀 표시가 없으면 그 방에 둘 다 들어간다 -> 합. **그리고 그렇게 적는다**
    a = parse_remark(r, "갱의실")
    assert a["capacity_persons"] == 30 and "합" in a["capacity_note"]


def test_남녀_통합_표기를_한쪽으로_읽지_않는다():
    """`남,여 통합 갱의실` 은 여실이 아니다. `여` 글자가 들어 있을 뿐이다."""
    from gxpai.ingest.questionnaire import _norm_gender
    for n in ("남,여 통합 갱의실", "남녀 갱의실", "남.여 탈의실", "갱의실", ""):
        assert _norm_gender(n) is None
    assert _norm_gender("탈의실(남)") == "male"
    assert _norm_gender("여자탈의실") == "female"


def test_기존_표기가_안_깨진다():
    from gxpai.ingest.questionnaire import parse_remark
    assert parse_remark("인원: 5명")["capacity_persons"] == 5
    assert parse_remark("인원수:12")["capacity_persons"] == 12
    # `20개 (남.여 각각)` 은 방마다 20명이라는 뜻이다. 나누지 않는다
    a = parse_remark("인원수:20개 (남.여 각각)", "탈의실(여)")
    assert a["capacity_persons"] == 20 and "capacity_male" not in a


def test_실제_질의서_총원이_두_배가_아니다():
    """합성 비고로 시나리오를 굳힌다. 남실·여실이 같은 비고를 공유한다."""
    from gxpai.ingest.questionnaire import parse_remark
    r = "인원수 신발장:남(10), 여(20)"
    총 = sum(parse_remark(r, n)["capacity_persons"]
             for n in ("갱의실(남)", "갱의실(여)"))
    assert 총 == 30                    # 60 이 나오면 두 방에 합을 다 넣은 것이다
