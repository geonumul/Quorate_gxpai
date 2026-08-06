# -*- coding: utf-8 -*-
"""HVAC-001 - **환기 횟수는 자사 기준서로 판정한다** 회귀 시험.

## 대표님이 "제일 중요"하다고 하신 것 (1차 미팅 2026-07-09)

> "**제일 중요한 게 환기 횟수**라는 개념이 있어요. 1시간에 몇 번 순환해야 된다는
>  **조건이 꼭 있거든요.** … **풍량을 환기횟수에 맞게 주고**, 차압을 맞추기 위해 빼 나가는 거예요"

## [주의]그런데 **법정 수치로 판정하지 않는다**

수치(A 600회/hr, B 20회/hr)는 **구 KGMP 해설서**에만 있다.
**현행 고시(별표1)에는 환기 횟수 수치가 없다** - '환기' 언급 6건을 전수 확인했고
전부 EO 멸균 등 다른 맥락이었다.

→ **차압(PRES-002)과 똑같이 간다.** 실사관은 "법정 수치를 지켰나"가 아니라
  **"당신 회사가 정한 기준을 지켰나"** 를 본다.

한때 나는 "그러니 규칙을 아예 만들지 않는다"고 했다. **반만 맞았다.**
법정 수치를 박지 않는 건 옳지만, **자사 기준 기반 규칙은 만들어야 한다.**
"""
from __future__ import annotations

import pathlib

from gxpai.compliance.checks import hvac_001
from gxpai.compliance.checks._model import RoomView

SPEC = {"enabled": True, "ceiling_height_m": 2.7,
        "ach_by_grade": {"A": 600, "B": 40, "C": 25, "D": 15}}


def _room(no, grade, cmh, area):
    return RoomView(room_no=no, name=f"{no}실", grade=grade,
                    airflow_cmh=cmh, area_m2=area)


def test_자사_기준에_못_미치면_위반():
    # 30㎡ × 2.7m = 81㎥. C 등급 기준 25회 → 2,025 CMH 필요. 1,500 밖에 없다
    v = hvac_001.evaluate([_room("R1", "C", 1500.0, 30.0)], SPEC)
    assert len(v) == 1
    assert v[0]["evidence"]["required"] == 25
    assert v[0]["evidence"]["ach"] < 25


def test_자사_기준을_채우면_위반_아님():
    assert hvac_001.evaluate([_room("R1", "C", 2200.0, 30.0)], SPEC) == []


def test_자사_기준이_없으면_판정하지_않는다():
    """가장 중요하다. **법정 수치를 대신 쓰지 않는다.**

    기준서가 없다고 'A는 600회/hr' 를 갖다 쓰면, **근거 없는 관행을 법인 것처럼**
    판정하는 것이다. 현행 고시에는 그 수치가 없다.
    """
    없음 = {"enabled": True, "ceiling_height_m": 2.7}          # ach_by_grade 없음
    assert hvac_001.evaluate([_room("R1", "C", 100.0, 30.0)], 없음) == []


def test_천장고가_없으면_판정하지_않는다():
    """환기 횟수 = 풍량 ÷ (면적 × **천장고**). 천장고를 추측해 채우지 않는다."""
    없음 = {"enabled": True, "ach_by_grade": {"C": 25}}        # ceiling_height_m 없음
    assert hvac_001.evaluate([_room("R1", "C", 100.0, 30.0)], 없음) == []


def test_기준에_없는_등급은_건너뛴다():
    assert hvac_001.evaluate([_room("R1", "CNC", 10.0, 30.0)], SPEC) == []


def test_풍량이나_면적이_없으면_건너뛴다():
    assert hvac_001.evaluate([_room("R1", "C", None, 30.0)], SPEC) == []
    assert hvac_001.evaluate([_room("R1", "C", 100.0, None)], SPEC) == []


def test_안전율은_프로파일이_줄_때만_곱한다():
    """도면 범례가 '40회 + 안전율 10% 이상 = 44회/hr 이상' 이라고 적는다.

    (1116 HK이노엔 / 1010 내용고형제 리모델링 환기횟수 표시도. 문구 동일)
    그렇다고 우리가 1.1 을 임의로 곱하면 **없는 의무를 만드는 것**이다.
    프로파일이 주면 쓰고, 없으면 기준값 그대로 본다.
    """
    # 30㎡ x 2.7m = 81㎥. C 25회 -> 2,025 CMH. 2,100 이면 안전율 없이는 통과
    없음 = hvac_001.evaluate([_room("R1", "C", 2100.0, 30.0)], SPEC)
    assert 없음 == []
    # 안전율 1.1 이면 27.5회 -> 2,227 CMH 필요. 2,100 은 미달
    있음 = hvac_001.evaluate([_room("R1", "C", 2100.0, 30.0)],
                            {**SPEC, "ach_safety_factor": 1.1})
    assert len(있음) == 1
    ev = 있음[0]["evidence"]
    assert ev["base_ach"] == 25 and ev["safety_factor"] == 1.1
    assert abs(ev["required"] - 27.5) < 1e-9


def test_기준을_넘는_것은_위반이_아니다():
    """도면 범례 특이사항: '환기횟수는 열부하계산 결과와 지정 환기횟수 중 큰 쪽으로 설계'

    IOQ 정답지에서 QC Lab 이 기준의 130~150% 였던 것이 이걸로 설명된다.
    **상한을 검사하면 여유 설계를 전부 위반으로 잡는다.**
    """
    # 기준 25회인데 100회를 줘도 위반이 아니다
    assert hvac_001.evaluate([_room("R1", "C", 8100.0, 30.0)], SPEC) == []


def test_법정_수치를_규칙_파일에_박아넣지_않았나():
    """설계 결정을 고정한다.

    누군가 `ach_by_grade: {A: 600, B: 20}` 를 규칙 파일의 **기본값**으로 넣으려 하면
    이 시험이 막는다. 그건 **구 KGMP 해설서**이지 현행 법이 아니다.
    발주처 자사 기준서가 와야 채운다.
    """
    rules = pathlib.Path("rules/gmp_osd_v1.yaml").read_text(encoding="utf-8")
    i = rules.find("id: HVAC-001")
    assert i > 0
    block = rules[i:i + 2500]
    # 주석(#)이 아닌 실제 설정으로 수치가 들어가 있으면 안 된다
    for line in block.splitlines():
        st = line.strip()
        if st.startswith("#"):
            continue
        assert "ach_by_grade:" not in st, (
            "환기 기준을 규칙 파일에 박아 넣었다. 구 KGMP 해설서 수치를 법으로 "
            "착각한 것이 아닌지 확인하라. 발주처 자사 기준서가 와야 채운다.")
        assert "ceiling_height_m:" not in st, "천장고는 발주처가 줘야 한다"


# ────────────────────────────────────────────── 설계요구값(Design Requirements)
def test_설계요구값이_있으면_안전율을_또_곱하지_않는다():
    """1068 병원 첨단바이오 / 1089 항암치료연구센터 환기횟수 표시도 주기.

        Grade D  Process 20 / Design 22    (x1.10)
        Grade C  Process 30 / Design 35    (x1.17)
        Grade B  Process 40 / Design 45    (x1.125)

    **비율이 등급마다 다르다.** 안전율 하나를 곱하는 모델은 틀렸다.
    설계요구값이 오면 그것이 기준이고, 안전율은 쓰지 않는다(이중 적용 금지).
    """
    cfg = {"ach_by_grade": {"C": 30}, "design_ach_by_grade": {"C": 35},
           "ach_safety_factor": 1.1, "ceiling_height_m": 2.7}
    # 30㎡ x 2.7m = 81㎥. 35회 -> 2,835 CMH 필요
    통과 = hvac_001.evaluate([_room("R1", "C", 2900.0, 30.0)], cfg)
    assert 통과 == []
    미달 = hvac_001.evaluate([_room("R1", "C", 2700.0, 30.0)], cfg)
    assert len(미달) == 1
    ev = 미달[0]["evidence"]
    assert ev["required"] == 35.0            # 30 x 1.1 = 33 이 아니다
    assert ev["design_ach"] == 35
    assert "설계요구" in ev["기준_종류"]


def test_설계요구값이_없는_등급은_안전율로_간다():
    cfg = {"ach_by_grade": {"C": 30, "D": 20},
           "design_ach_by_grade": {"C": 35},      # D 는 없다
           "ach_safety_factor": 1.1, "ceiling_height_m": 2.7}
    # D: 20 x 1.1 = 22회. 81㎥ x 22 = 1,782 CMH
    미달 = hvac_001.evaluate([_room("R1", "D", 1700.0, 30.0)], cfg)
    assert len(미달) == 1
    assert abs(미달[0]["evidence"]["required"] - 22.0) < 1e-9
    assert "안전율" in 미달[0]["evidence"]["기준_종류"]


def test_발열장비가_지배하는_방은_판정하지_않는다():
    """주기: '발열장비가 있는 방의 경우는 장비 발열량을 기반으로 환기횟수를 결정한다.
             (모든 BSC 및 Clean Bench/Clean Booth도 발열장비로 함)'

    등급 기준은 이 방들에 하한으로도 쓰이지 않는다. 우리는 발열량을 모른다.
    """
    cfg = {"ach_by_grade": {"C": 30}, "ceiling_height_m": 2.7,
           "heat_load_rooms": ["R1"]}
    assert hvac_001.evaluate([_room("R1", "C", 100.0, 30.0)], cfg) == []
    # 지정하지 않은 방은 그대로 판정한다
    assert len(hvac_001.evaluate([_room("R2", "C", 100.0, 30.0)], cfg)) == 1


# ─────────────────────────────────────────────────────────────────────
# 2026-07-31. **발주처 IOQ 검증 서식을 열고 나서 드러난 구멍들.**
#
# 값은 실제 자료의 **비율만 옮긴 합성값**이다. 고객 자료는 저장소에 안 들어간다.
# ─────────────────────────────────────────────────────────────────────

def test_방별_요구값이_등급기준을_이긴다():
    """**같은 이름의 방인데 요구 환기횟수가 다르다.**

    IOQ 에서 `갱의실` 은 20 회/hr, `갱의실-2` 는 30 회/hr 이었다.
    등급 하나에 값 하나인 `ach_by_grade` 로 판정하면 20 짜리가 거짓 위반이 된다.
    """
    # 부피 31.3㎥, 설계 630 CMH -> 20.1 회/hr. 방별 요구는 20 이라 통과다.
    #   그런데 등급 D 기준은 위 SPEC 에서 15 가 아니라... C 로 놓아 25 를 들이댄다
    r = RoomView(room_no="R-A", name="갱의실", grade="C",
                 volume_m3=31.3, design_airflow_cmh=630.0, required_ach=20.0)
    assert hvac_001.evaluate([r], SPEC) == []

    # 방별 값을 빼면 등급 기준 25 회가 걸려 **거짓 위반**이 난다.
    #   이 시험이 곧 방별 값이 필요한 이유다.
    bare = RoomView(room_no="R-A", name="갱의실", grade="C",
                    volume_m3=31.3, design_airflow_cmh=630.0)
    assert len(hvac_001.evaluate([bare], SPEC)) == 1


def test_방별_요구값에_미달하면_잡는다():
    # 부피 20㎥ 에 300 CMH = 15 회/hr. 방별 요구 30 회 -> 미달
    r = RoomView(room_no="R-B", name="세척실", grade="C",
                 volume_m3=20.0, design_airflow_cmh=300.0, required_ach=30.0)
    v = hvac_001.evaluate([r], SPEC)
    assert len(v) == 1
    assert v[0]["evidence"]["기준_종류"] == "방별 요구값(발주처 자료)"
    assert v[0]["evidence"]["부피_출처"] == "발주처 체적"


def test_등급표가_없어도_방별_값만으로_판정한다():
    """`ach_by_grade` 가 비어도 방별 요구값이 있으면 판정한다.

    예전엔 등급표가 없으면 통째로 `return []` 했다. 발주처가 등급표 대신
    방별 표를 주는 경우가 실제로 있다(IOQ).
    """
    cfg = {"enabled": True}
    r = RoomView(room_no="R-C", name="복도", volume_m3=50.0,
                 design_airflow_cmh=500.0, required_ach=30.0)   # 10 회/hr
    v = hvac_001.evaluate([r], cfg)
    assert len(v) == 1 and v[0]["evidence"]["required"] == 30.0


def test_기준을_넘는_것은_위반이_아니다():
    """AHU-A003 시험실 네 방이 요구값의 130~157% 였다. 전부 단일 HEPA 다.

    상한 검사를 넣었으면 발주처가 일부러 더 준 방을 거짓 위반으로 찍었다.
    """
    # 18.63㎥ 에 880 CMH = 47.2 회/hr. 요구 30 의 157%
    r = RoomView(room_no="R-D", name="한도시험실", grade="C",
                 volume_m3=18.63, design_airflow_cmh=880.0, required_ach=30.0)
    assert hvac_001.evaluate([r], SPEC) == []


def test_발주처_설계값이_우리_추출값을_이기고_어긋남을_남긴다():
    """둘을 한 칸에 담으면 신호가 사라진다.

    판정은 발주처 값으로 하되, 우리 도면 추출값과 10% 넘게 어긋나면
    근거에 적어 검수자가 보게 한다. 어느 쪽이 틀렸는지는 우리가 못 정한다.
    """
    # 발주처 300 CMH 로는 15 회 -> 미달. 우리 추출은 900 이라 통과였을 값이다
    r = RoomView(room_no="R-E", name="칭량실", grade="C", volume_m3=20.0,
                 airflow_cmh=900.0, design_airflow_cmh=300.0, required_ach=30.0)
    v = hvac_001.evaluate([r], SPEC)
    assert len(v) == 1
    e = v[0]["evidence"]
    assert e["airflow_cmh"] == 300.0 and e["풍량_출처"] == "발주처 설계풍량"
    assert e["풍량_어긋남"] and "900" in e["풍량_어긋남"]


def test_어긋나지_않으면_어긋남을_적지_않는다():
    # 10% 안쪽이면 조용히 넘어간다. 매번 적으면 진짜 어긋남이 묻힌다
    r = RoomView(room_no="R-F", name="칭량실", grade="C", volume_m3=20.0,
                 airflow_cmh=310.0, design_airflow_cmh=300.0, required_ach=30.0)
    assert hvac_001.evaluate([r], SPEC)[0]["evidence"]["풍량_어긋남"] is None


def test_발주처_체적이_면적x천장고를_이긴다():
    """면적 x 천장고는 **우리가 만든 값**이다. 발주처 체적이 있으면 그것을 쓴다.

    면적 30㎡ x 2.7m = 81㎥ 로 계산하면 600/81 = 7.4 회 -> 미달.
    발주처 체적 20㎥ 면 600/20 = 30 회 -> 통과. 결론이 뒤집힌다.
    """
    r = RoomView(room_no="R-G", name="포장실", grade="C", area_m2=30.0,
                 volume_m3=20.0, design_airflow_cmh=600.0, required_ach=30.0)
    assert hvac_001.evaluate([r], SPEC) == []


def test_부피를_모르면_판정하지_않는다():
    # 체적도 없고 면적도 없다 -> 짐작으로 채우지 않는다
    r = RoomView(room_no="R-H", name="미상실", grade="C",
                 design_airflow_cmh=100.0, required_ach=30.0)
    assert hvac_001.evaluate([r], {"enabled": True}) == []
