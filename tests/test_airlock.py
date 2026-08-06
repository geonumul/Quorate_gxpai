"""에어락 판정 재료 시험 - 도면 범례의 도해를 그대로 넣어 본다.

시험값은 지어낸 것이 아니라 **859 생물학적제제동 실간차압도 p2 범례의 도해**다.
도면이 그린 그림을 코드가 같은 유형으로 읽어내야 한다.
"""
from __future__ import annotations

from gxpai.compliance.checks._airlock import (
    BUBBLE,
    CASCADE,
    CASCADE_EQ,
    SINK,
    UNKNOWN,
    classify,
    evaluate_airlock,
    grade_of_anteroom,
    spec_for,
    type_fits_grades,
)
from gxpai.compliance.checks._scope import API, FINISHED, STERILE


# ---------------------------------------------------------------- 유형 판별
def test_무균_도해_그대로_분류된다():
    # 859 범례 무균제제: Cascade 25 -> 12.5 -> 0
    assert classify(25.0, 12.5, 0.0) == CASCADE
    # Bubble 0 -> 12.5 -> 0
    assert classify(0.0, 12.5, 0.0) == BUBBLE
    # Sink 12.5 -> 0 -> 12.5
    assert classify(12.5, 0.0, 12.5) == SINK


def test_비무균_도해_그대로_분류된다():
    # 859 범례 비무균제제: Cascade 30 -> 15 -> 0
    assert classify(30.0, 15.0, 0.0) == CASCADE
    assert classify(0.0, 15.0, 0.0) == BUBBLE
    assert classify(15.0, 0.0, 15.0) == SINK


def test_by_equilibration_은_에어락_압력이_없다():
    # 도면에서 by equilibration 은 에어락 자체 압력이 표기되지 않는다
    assert classify(12.5, None, 0.0) == CASCADE_EQ
    assert classify(15.0, None, 0.0) == CASCADE_EQ


def test_모르면_판정하지_않는다():
    assert classify(None, 12.5, 0.0) == UNKNOWN
    assert classify(12.5, 12.5, None) == UNKNOWN
    # 양옆이 같고 에어락도 같으면 방향이 없다
    assert classify(10.0, 10.0, 10.0) == UNKNOWN


# ---------------------------------------------------------------- 제형별 기준
def test_제형이_압력_체계를_가른다():
    s = spec_for(STERILE)
    f = spec_for(FINISHED)
    assert (s.nominal_pa, s.delta_min_pa, s.delta_max_pa) == (12.5, 10.0, 15.0)
    assert (f.nominal_pa, f.delta_min_pa, f.delta_max_pa) == (15.0, 9.0, 21.0)
    # 원료의약품은 비무균 표를 준용한다(추정임을 source 에 남긴다)
    assert "추정" in spec_for(API).source


def test_제형을_모르면_기준이_없다():
    assert spec_for(None) is None


def test_프로파일이_도면범례를_이긴다():
    # 가나(QUINTEX)는 등급 변경 12Pa / 동일 등급 5Pa 로 국내 사례와 다르다
    sp = spec_for(STERILE, {"airlock_nominal_pa": 12,
                            "airlock_delta_min_pa": 5,
                            "airlock_delta_max_pa": 12})
    assert sp.nominal_pa == 12
    assert sp.source == "시설 프로파일"


# ---------------------------------------------------------------- 종합 판정
def test_무균_Cascade_는_통과한다():
    r = evaluate_airlock(25.0, 12.5, 0.0, spec_for(STERILE))
    assert r["kind"] == CASCADE and r["verdict"] == "ok"


def test_비무균_기준을_무균에_들이대면_걸린다():
    # 비무균 Cascade(30->15->0)를 무균 기준(10~15)으로 재면 ΔP 15/15 라 아슬하게 통과.
    # 반대로 무균 도해를 비무균 기준(9~21)으로 재도 통과한다.
    # **두 체계가 겹치는 구간이 있다** - 그래서 제형을 먼저 물어야 한다.
    ok_s = evaluate_airlock(30.0, 15.0, 0.0, spec_for(STERILE))
    ok_f = evaluate_airlock(30.0, 15.0, 0.0, spec_for(FINISHED))
    assert ok_s["verdict"] == "ok"
    assert ok_f["verdict"] == "ok"
    # 그러나 ΔP 25 는 무균에서만 걸린다
    bad_s = evaluate_airlock(50.0, 25.0, 0.0, spec_for(STERILE))
    bad_f = evaluate_airlock(50.0, 25.0, 0.0, spec_for(FINISHED))
    assert bad_s["verdict"] == "out_of_range"
    assert bad_f["verdict"] == "out_of_range"   # 25 > 21 이라 비무균도 걸린다


def test_허용범위_밖은_근거에_수치가_남는다():
    r = evaluate_airlock(40.0, 20.0, 0.0, spec_for(STERILE))
    assert r["verdict"] == "out_of_range"
    assert any("ΔP" in e for e in r["evidence"])


def test_기준을_모르면_판정불가지_통과가_아니다():
    r = evaluate_airlock(25.0, 12.5, 0.0, None)
    assert r["verdict"] == "undecidable"


def test_압력이_없으면_판정불가():
    r = evaluate_airlock(None, None, None, spec_for(STERILE))
    assert r["verdict"] == "undecidable"


# ---------------------------------------------------------------- 전실 등급
def test_전실은_상위_등급을_따른다():
    # 저장소 관례: grade_rank 는 **클수록 깨끗하다** (rules/gmp_osd_v1.yaml)
    rank = {"A": 5, "B": 4, "C": 3, "D": 2, "CNC": 1, "NC": 0}
    # 근거 셋: 580 범례 / 고시 별표1 제4호 타목 / 새GMP QnA 문16
    assert grade_of_anteroom(["C", "D"], rank) == "C"
    assert grade_of_anteroom(["D", "CNC"], rank) == "D"
    assert grade_of_anteroom([None, "D"], rank) == "D"
    assert grade_of_anteroom(["NC", "CNC"], rank) == "CNC"


def test_서열_방향을_반대로_쓰면_안_된다():
    """adj_001/002/005 와 같은 방향이어야 한다.

    처음에 이 모듈만 '작을수록 상위'로 짰다가 어긋났다.
    방향이 다르면 위반이 나지 않고 **조용히 반대로 판정**한다.
    """
    rank = {"A": 5, "D": 2}
    assert grade_of_anteroom(["A", "D"], rank) == "A"   # A 가 상위


def test_이웃_등급을_모르면_전실_등급도_모른다():
    rank = {"C": 3, "D": 2}
    assert grade_of_anteroom([None, None], rank) is None
    # rank 에 없는 등급은 무시한다(프로젝트마다 CNC 문자 대응이 다르다)
    assert grade_of_anteroom(["ZZZ"], rank) is None


# ---------------------------------------------------------------- 유형-등급 적합성
def test_Bubble_Sink_는_동일_등급_자리에만_쓴다():
    """도면 범례 3건이 같은 문장을 쓴다(1077 / 994 / 979).

        "Bubble airlock: 동일 청정도간 적용"
        "Sink   airlock: 동일 청정도간 적용"
    """
    assert type_fits_grades(BUBBLE, "C", "C") is True
    assert type_fits_grades(SINK, "C", "C") is True
    assert type_fits_grades(BUBBLE, "B", "C") is False
    assert type_fits_grades(SINK, "C", "D") is False


def test_Cascade_는_등급이_달라도_된다():
    # "Cascade airlock: 청정도 변경시 또는 동일 청정도에서 적용"
    assert type_fits_grades(CASCADE, "B", "C") is True
    assert type_fits_grades(CASCADE, "C", "C") is True
    assert type_fits_grades(CASCADE_EQ, "B", "C") is True


def test_등급을_모르면_유형_적합성도_모른다():
    # None 이지 True 가 아니다. True 로 만들면 있는 위반을 숨긴다
    assert type_fits_grades(BUBBLE, None, "C") is None
    assert type_fits_grades(SINK, "C", None) is None


def test_등급이_다른데_Bubble_이면_유형_오용이다():
    # 979 무균전실: 45 <- 57.5 -> 45 (Bubble). 양옆 등급이 같아야 한다
    ok = evaluate_airlock(45.0, 57.5, 45.0, spec_for(STERILE), "B", "B")
    assert ok["kind"] == BUBBLE and ok["verdict"] == "ok"

    bad = evaluate_airlock(45.0, 57.5, 45.0, spec_for(STERILE), "B", "C")
    assert bad["verdict"] == "type_mismatch"
    assert any("동일 청정도" in e for e in bad["evidence"])


def test_등급을_안_주면_유형검사는_건너뛰고_압력만_본다():
    r = evaluate_airlock(45.0, 57.5, 45.0, spec_for(STERILE))
    assert r["verdict"] == "ok"


def test_979_실제_압력계단이_통과한다():
    """979 병원 첨단세포치료제 B1F 평면의 실제 값.

    계단이 0 - 7.5 - 20 - 32.5 - 45 - 57.5 로, 첫 칸만 7.5 이고 나머지는 12.5 다.
    무균 기준(ΔP 10~15)에 12.5 는 들어맞는다.
    """
    s = spec_for(STERILE)
    # 무균전실-1(57.5) 이 무균세포처리실-1(45) 과 무균갱의실-1(45) 사이에 있다
    assert evaluate_airlock(45.0, 57.5, 45.0, s, "B", "B")["verdict"] == "ok"
    # 퇴실 경로: 퇴실탈의실-1(32.5) -> 퇴실탈의실-2(20) -> 퇴실전실(7.5)
    assert evaluate_airlock(32.5, 20.0, 7.5, s, "C", "D")["kind"] == CASCADE
    # 첫 칸 7.5 는 하한 10 에 못 미친다 -> 도면 자신이 `△7.5Pa 이상` 이라 따로 적어 뒀다
    r = evaluate_airlock(7.5, None, 0.0, s)
    assert r["verdict"] == "out_of_range"
