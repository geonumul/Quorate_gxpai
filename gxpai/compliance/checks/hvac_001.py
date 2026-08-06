# -*- coding: utf-8 -*-
"""HVAC-001 - **환기 횟수가 자사 기준에 못 미친다** (major). 신규 (2026-07-14).

## 대표님이 "제일 중요하다"고 하신 것 (1차 미팅 2026-07-09)

> "**제일 중요한 게 환기 횟수**라는 개념이 있어요. 이 방 안에 공기는
>  **1시간에 몇 번 순환**을 해야 된다는 **조건이 꼭 있거든요.**
>  그 조건을 맞추려면 이 방 안에 전체 **풍량이 필요해요. 풍량을 무조건 줘야 돼요.**
>  근데 차압도 중요하다고 그랬잖아요. 그럼 **풍량을 환기횟수에 맞게 주고**,
>  이 두 개 **차압을 맞추기 위해서 여기서 빼 나가는 거예요.**"

## [주의]그런데 **법정 수치로 판정하지 않는다**

흔히 인용되는 수치(Class 100(A) **600회/hr**, Class 10,000(B) **20회/hr**)는
「GMP 조사평가 매뉴얼」이 인용한 **구 KGMP 해설서**에만 있다.
**현행 고시(별표1, 2023 개정, PIC/S Annex 1 기반)에는 환기 횟수 수치가 없다.**
(별표1의 '환기' 언급 6건을 전수 확인했다 - 전부 EO 멸균 환기 등 다른 맥락)
현행은 **오염관리전략(CCS)** 으로 타당성을 입증하게 한다.

  [2026-07-30 보강] 그런데 **설계 관행으로는 600회/hr 가 살아 있다.**
  1116 HK이노엔 / 1010 내용고형제 리모델링 `환기횟수 표시도` 범례가 실제로 쓴다:
      `풍속: 0.45m/s ±20%(0.36~0.54m/s)` 와 함께 `환기횟수: 600회/hr`
  법이 아니라는 결론은 그대로다. 다만 발주처가 `ach_by_grade: {A: 600}` 을 주면
  그것은 **근거 있는 값**이다. 우리가 기본값으로 박지 않을 뿐이다.

→ **차압(PRES-002)과 똑같이 간다.** 실사관은 *"법정 수치를 지켰나"* 가 아니라
  ***"당신 회사가 정한 기준을 지켰나"*** 를 본다.
  **자사 기준서(프로파일)** 의 값과 대조한다. 법정 수치를 박아 넣지 않는다.

## 계산

    환기 횟수(회/hr) = 급기 풍량(CMH) ÷ (바닥 면적(㎡) × 천장고(m))

**천장고가 없으면 판정하지 않는다.** 추측해서 채우지 않는다.
(발주처 확인요청서 G항 - 천장고 + 자사 환기 기준)

## 상한을 검사하지 않는 이유가 도면 범례로 확인됐다 (2026-07-30)

개념설계 `환기횟수 표시도` 범례(1116 HK이노엔, 1010 내용고형제 리모델링. **문구 동일**):

    44회/hr 이상(40회 + 안전율 10% 이상)   33회/hr 이상(30회 + 안전율 10% 이상)
    22회/hr 이상(20회 + 안전율 10% 이상)   11회/hr 이상(10회 + 안전율 10% 이상)
    *특이사항
      환기횟수는 **냉난방 열부하계산에 의한 결과값과 지정된 환기횟수 중 큰 쪽으로 설계**함.
      (상세설계시 장비 발열부하를 반드시 고려함.)

→ 두 가지가 확정됐다.
  1. **안전율 10% 는 관행이 아니라 명시된 설계 규칙**이다. 40→44 / 30→33 / 20→22 / 10→11.
     그래서 `ach_safety_factor` 를 프로파일에서 받는다(기본값 없음 - 주면 쓴다).
  2. **기준을 넘는 것은 위반이 아니다.** 열부하가 크면 더 올린다.
     IOQ 정답지에서 QC Lab 이 기준의 130~150% 였던 것이 이걸로 설명된다.
     → 상한 검사를 넣지 않는다(원래 안 넣었고, 이제 근거가 생겼다).

## 그런데 **안전율 하나로는 안 된다** (2026-07-30 오후, 같은 날 다시 고침)

1068 병원 첨단바이오의약품 / 1089 혁신항암치료연구센터의 `환기횟수 표시도` 주기는
안전율을 말하지 않는다. **두 수를 따로 적는다.**

    환기횟수: CNC Area                                      - 5회 이상/시간
    환기횟수: CNC Area                                      - 8회 이상/시간
    환기횟수: CNC Area                                      - 10회 이상/시간
    환기횟수: Grade D                          Process 20 / Design 22   (×1.10)
    환기횟수: Grade D (청정도 변경되어 엄격한 관리가 필요한 구역)
                                              Process 20 / Design 30   (×1.50)
    환기횟수: Grade C                          Process 30 / Design 35   (×1.17)
    환기횟수: Grade B 공정구역                  Process 40 / Design 45   (×1.125)
    환기횟수: Grade B (1)청정도 변경구역(갱의구역)
                     2)장비로 인한 제조환경에 대한 잠재적 위험이 있는 구역)
                                              Process 40 / Design 50   (×1.25)

**비율이 등급마다 다르다**(1.10 / 1.50 / 1.17 / 1.125 / 1.25). 안전율 하나를 곱하는
모델은 틀렸다. 1116, 1010 이 우연히 전부 10% 였을 뿐이다.

→ `design_ach_by_grade` 를 따로 받는다. 그 등급에 값이 있으면 **그것이 기준**이고
  안전율은 쓰지 않는다. 없으면 예전처럼 `ach_by_grade × ach_safety_factor` 로 간다.
  `ach_by_grade` 는 이제 **Process Requirements**(공정이 요구하는 최소)에 해당한다.

같은 주기에 딸린 문장 둘도 적어 둔다(아직 규칙으로 만들지 않았다):

    "발열장비가 있는 방의 경우는 장비 발열량을 기반으로 환기횟수를 결정한다.
     (**모든 BSC 및 Clean Bench/Clean Booth도 발열장비로 함**)"
    "CNC구역의 경우에 발열장비가 많은 경우에는 RA를 하부리턴(Low Level Return Type)을
     고려하여야 한다."

  -> 발열장비가 있는 방은 등급 기준이 **하한도 아니다.** 열부하가 정한다.
     우리는 장비 발열량을 모른다. 그래서 이 방들에 미달 판정을 내면 거짓 위반이 될 수 있다.
     `heat_load_rooms` 로 방을 지정하면 건너뛰게 해 둔다.

## 등급별로는 부족하다 - **요구값이 방마다 다르다** (2026-07-31)

발주처 IOQ `서식 11 풍량 및 환기횟수 검증.docx` 를 열었다. 방 17개다.

    갱의실     부피 31.3㎥  설계 630 CMH   요구 20 회/hr   -> 20.1  맞는다
    갱의실-2   부피 10.3㎥  설계 300 CMH   요구 30 회/hr   -> 29.1
    탈의실     부피 12.42㎥ 설계 380 CMH   요구 20 회/hr   -> 30.6

**같은 `갱의실` 인데 하나는 20 이고 하나는 30 이다.** 등급 하나에 값 하나인
`ach_by_grade` 로 판정하면 낮은 쪽이 통째로 거짓 위반이 된다.
-> `required_ach`(방별)가 있으면 **그것이 등급 기준을 이긴다.**

그리고 셋을 갈라 놓았다(migration 020).

    airflow_cmh         우리가 도면 급기구를 방 경계로 묶어 합한 값
    design_airflow_cmh  발주처가 설계서에 적은 값
    volume_m3           발주처가 적은 체적 (우리 `면적 x 천장고` 와 다르다)

**둘이 어긋나는 것이 곧 발견이다.** 한 칸에 담으면 그 신호가 사라진다.
판정은 발주처 값으로 하고, 어긋남은 근거(`풍량_어긋남`)에 실어 보낸다.

### 상한을 안 보는 근거가 실제 자료로 확인됐다

AHU-A003(시험실 계열) 네 방이 요구값을 크게 넘었다.

    한도시험실   880 / 18.63  = 47.2   요구 30   (157%)
    무균시험실  1160 / 26.46  = 43.8   요구 30   (146%)
    갱의실       580 / 13.77  = 42.1   요구 30   (140%)
    탈의실       380 / 12.42  = 30.6   요구 20   (153%)

전부 단일 HEPA 라 합산 오류가 아니다. **발주처가 일부러 더 준 것**이다.
도면 범례가 말한 "열부하계산 결과와 지정 환기횟수 중 큰 쪽" 이 이것이다.
상한 검사를 넣었으면 네 방을 전부 거짓 위반으로 찍었다.

### [함정] 처음엔 HEPA 별 풍량인 줄 알고 합쳤다

한 방에 HEPA 가 넷이면 행이 넷인데 **네 행에 같은 값**이 적혀 있다.
합쳤더니 HEPA 2개 방은 60회, 4개 방은 120회 - 요구값 30 의 정확한 배수였다.
요구값과 대 보지 않았으면 전 방을 2~4배로 부풀린 채 넘어갔다.
**검산이 잡았다.**

## 이 값이 믿을 만한가 - **근거 셋이 일치한다**

  ① 도면이 단위를 명시했다 (천정기구배치도 `B-ZONE` 의 `풍량(CMH)`)
  ② 물리적으로 말이 된다 (천장고 2.7m 가정 시 B 60, C 32, D 19 회/hr)
  ③ **등급이 높을수록 환기가 많다** - 단조 감소한다 (B 60 > C 32 > D 19 > NC 8.5)

  ③은 급기 귀속을 **반경 최근접**에서 **방 경계 안**으로 바꾸고 나서야 나왔다.
    그전엔 `NC 3㎡ 방에 1,697 CMH(187회/hr)` 같은 값이 있었다.
"""
from __future__ import annotations

from ._model import RoomView, load_rooms


def evaluate(rooms: list[RoomView], cfg: dict) -> list[dict]:
    # 자사 기준서. 없으면 판정하지 않는다 - 법정 수치를 대신 쓰지 않는다.
    #   **다만 방별 요구값(required_ach)이 있으면 등급표가 없어도 판정한다.**
    #   IOQ 가 방마다 요구 환기횟수를 직접 적어 준다. 그것이 곧 기준이다.
    spec = cfg.get("ach_by_grade") or {}
    if not spec and not any(r.required_ach for r in rooms):
        return []

    # 천장고는 **도면이 알려준다.** 방 이름 옆에 '(2.7m)' 처럼 적혀 있다(95개 방).
    #   예전엔 발주처가 줘야 하는 값이라고 요청서에 올려 뒀다. 도면이 이미 갖고 있었다.
    #   방마다 다르므로 방별 값을 쓴다. 없는 방은 프로파일의 기본값으로 폴백한다.
    #   둘 다 없으면 그 방은 판정하지 않는다. 짐작으로 채우지 않는다.
    fallback = cfg.get("ceiling_height_m")

    # 안전율. 도면 범례가 "40회 + 안전율 10% 이상 = 44회/hr 이상" 이라고 적는다.
    #   **기본값을 두지 않는다.** 프로파일이 주면 쓰고, 없으면 기준값 그대로 본다.
    #   우리가 1.1 을 임의로 곱하면 없는 의무를 만드는 것이다.
    factor = cfg.get("ach_safety_factor")
    # 설계 요구값(Design Requirements). 1068, 1089 는 등급마다 따로 적는다.
    #   **있으면 이것이 이긴다.** 안전율을 또 곱하지 않는다(이중 적용이 된다).
    design = cfg.get("design_ach_by_grade") or {}
    # 발열장비가 지배하는 방. 등급 기준으로 판정하면 거짓 위반이 난다.
    heat_rooms = set(cfg.get("heat_load_rooms") or ())

    out: list[dict] = []
    for r in rooms:
        if r.room_no in heat_rooms:
            continue                      # 열부하가 정하는 방 -> 등급 기준을 들이대지 않는다

        # ── 풍량. **발주처 설계값이 우리 추출값을 이긴다.**
        #    둘 다 있으면 어긋남을 근거에 적는다 - 그것이 곧 발견이다.
        flow, flow_src = r.airflow_cmh, (r.airflow_source or "도면 급기구 합")
        if r.design_airflow_cmh is not None:
            flow, flow_src = r.design_airflow_cmh, "발주처 설계풍량"
        if flow is None:
            continue

        # ── 기준. **방별 값이 등급 기준을 이긴다.**
        #    IOQ 는 같은 등급 안에서도 방마다 다르게 적는다(갱의실 20, 갱의실-2 30).
        #    등급 기준만 들이대면 낮은 쪽이 전부 거짓 위반이 된다.
        base = spec.get(r.grade) if r.grade else None
        d = design.get(r.grade) if r.grade else None
        if r.required_ach is not None:
            need, basis = float(r.required_ach), "방별 요구값(발주처 자료)"
        elif base is None:
            continue
        else:
            if d is not None:
                need, basis = float(d), "설계요구(Design Requirements)"
            elif factor:
                need, basis = float(base) * float(factor), f"공정요구 x 안전율 {factor}"
            else:
                need, basis = float(base), "공정요구(Process Requirements)"

        # ── 부피. 발주처가 준 체적이 있으면 그것을 쓴다.
        #    없을 때만 `면적 x 천장고` 로 낸다 - 그건 우리가 만든 값이다.
        height = r.ceiling_height_m or fallback
        if r.volume_m3:
            volume, vol_src = float(r.volume_m3), "발주처 체적"
        elif r.area_m2 and height:
            volume = r.area_m2 * float(height)
            vol_src = (f"면적 {r.area_m2:.1f}㎡ x 천장고 {height}m"
                       + ("(도면 표기)" if r.ceiling_height_m else "(프로파일 기본값)"))
        else:
            continue                      # 부피를 모른다 -> 판정하지 않는다
        if volume <= 0:
            continue
        ach = flow / volume
        # **하한만 본다.** 기준을 넘는 것은 위반이 아니다(열부하가 크면 더 올린다).
        if ach >= need:
            continue
        # **우리 추출값과 발주처 설계값이 어긋나면 적어 둔다.**
        #   어느 쪽이 틀렸는지는 우리가 못 정한다. 판정은 발주처 값으로 하고
        #   어긋남만 근거에 실어 검수자가 보게 한다.
        gap = None
        if (r.design_airflow_cmh is not None and r.airflow_cmh is not None
                and r.design_airflow_cmh > 0
                and abs(r.airflow_cmh - r.design_airflow_cmh)
                > r.design_airflow_cmh * 0.1):
            gap = (f"도면 추출 {r.airflow_cmh:,.0f} CMH 대 "
                   f"발주처 설계 {r.design_airflow_cmh:,.0f} CMH - "
                   "우리 추출이 틀렸거나 도면과 설계서가 어긋났다")

        out.append({
            "severity": "major",
            "rooms": [r.room_no],
            "message": (
                f"환기 횟수 미달: {r.room_no}({r.name}, 등급 {r.grade}) 은 "
                f"{ach:.1f}회/hr 인데 기준은 {need:g}회/hr 이다"
                + f" [{basis}]"
                + f" (급기 {flow:,.0f} CMH ÷ 부피 {volume:.1f}㎥)"),
            "evidence": {
                "room": r.room_no, "grade": r.grade,
                "ach": round(ach, 1), "required": need, "기준_종류": basis,
                "base_ach": base, "design_ach": d, "safety_factor": factor,
                "airflow_cmh": flow, "풍량_출처": flow_src,
                "volume_m3": round(volume, 2), "부피_출처": vol_src,
                "도면추출_풍량_cmh": r.airflow_cmh,
                "발주처_설계풍량_cmh": r.design_airflow_cmh,
                "풍량_어긋남": gap,
                "area_m2": r.area_m2, "ceiling_height_m": height,
                "근거": ("**발주처 자사 기준서**(프로파일). 법정 수치가 아니다 - "
                       "현행 고시에는 환기 횟수 수치가 없다. "
                       "설계요구값은 개념설계 환기횟수 표시도 주기의 "
                       "'Process Requirements / Design Requirements' 표기(1068, 1089), "
                       "안전율은 '40회 + 안전율 10% 이상 = 44회/hr 이상' 표기(1116, 1010)에서 "
                       "온 개념이며, 값은 프로파일이 준 것만 쓴다. "
                       "방별 요구값은 발주처 IOQ 검증 서식이 방마다 직접 적은 것이라 "
                       "등급 기준보다 앞선다"),
                "상한": ("검사하지 않는다 - 열부하가 크면 기준보다 높게 "
                       "설계한다(도면 범례 특이사항). 실제로 IOQ 시험실 4개 방이 "
                       "요구값의 130~157% 였다"),
                "판단": ("보류. 기준이 방별 값이면 발주처 자료에서 온 것이라 확실하고, "
                       "등급 기준이면 그 표가 발주처가 준 값인지 확인 필요. "
                       "천장고는 도면 표기에서 읽었다 - 그 표기가 천장고가 맞는지도 확인 필요"),
            },
        })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    return evaluate(load_rooms(cur, run_id), cfg)
