"""에어락(전실) 판정 재료 - **도면 범례에서 읽어낸 것** (2026-07-30).

## 어디서 왔나

개념설계 도면의 `실간차압도` 범례에 에어락 유형별 압력 도해가 **수치까지** 들어 있었다.
평면만 보고 기하를 재느라 여태 못 봤다. 범례가 규칙집이었다.

    859 생물학적제제동 B동 실간차압도 p2 (2022-01-13)
    1116 HK이노엔 오송 OSD 실간차압도 (2024-12-23)
    1089 혁신항암치료연구센터 실간차압도 (2024-06-21)

## 무엇을 알았나

**1) 제형에 따라 압력 체계가 다르다.** 859 도면 한 장에 표가 둘 나란히 있다.

    무균제제   기준 12.5Pa, 허용 ΔP 10~15Pa  (±20%)
      Cascade 25 → 12.5 → 0  /  Bubble 0 → 12.5 → 0  /  Sink 12.5 → 0 → 12.5
    비무균제제 기준 15Pa,   허용 ΔP 9~21Pa   (±40%)
      Cascade 30 → 15 → 0    /  Bubble 0 → 15 → 0    /  Sink 15 → 0 → 15

    -> 02_내용고형제_B 의 `차압` 레이어에 있던 `9~21` 이 이것이었다.
       우리는 12.5 와 15 를 같은 계열로 보고 섞었다. **제형으로 갈라야 한다.**

**2) 유형은 압력 관계로 판별된다.** 식약처 2010 시설기준 안내서 p.23~24 의
   Cascade/Sink/Bubble 과 **패턴이 같다**(안내서는 15/22.5/30, 도면은 12.5 또는 15 단위).
   근거가 둘이므로 구현해도 된다.

**3) 유형은 아무 자리에나 쓰는 게 아니다.** (2026-07-30 추가, 범례 3건 일치)

    Cascade / Cascade(by equilibration) : "청정도 변경시 **또는** 동일 청정도에서 적용"
    Bubble / Sink                       : "**동일 청정도간** 적용"

    출처: 1077 의료기기 제조소 / 994 내용고형제·주사제 / 979 병원 첨단세포치료제
    -> 등급이 다른 자리에 Bubble/Sink 가 있으면 **유형 오용**이다(`type_mismatch`).

**3-1) by equilibration 은 가운데 압력을 괄호로 적는다.**

    1077 :  12.5Pa -- (7.5Pa) -- 0Pa    ΔP(10~15Pa)  <- ΔP 표기가 하나뿐
    994  :    15Pa --   (5Pa) -- 0Pa    ΔP(9~21Pa)

    괄호 = 설정값이 아니라 **평형으로 생긴 결과값**. 그래서 ΔP 는 **양 끝 사이**를 잰다.
    (12.5-0=12.5, 15-0=15. 가운데와의 차 7.5/5 는 재지 않는다)
    -> 아래 `evaluate_airlock` 이 CASCADE_EQ 를 `abs(left-right)` 로 재는 게 맞다.
    -> 파서에 넣을 신호: **압력값에 괄호가 붙어 있으면 by equilibration**.

**4) 에어락 등급은 양옆 중 높은 쪽이다.**

    580 의료기기 청정도 범례 : "전실(Air Lock or Anteroom)로써 At Rest 의 상위 청정도 등급을 따름"
    고시 별표1 제4호 타목     : "에어락 최종단계는 비작업시 인접 청정실과 동일 등급"
    새GMP QnA 문16          : "전실 및 패스박스는 청정도가 높은 지역의 청정도로 관리"

    셋이 일치한다.

## 무엇을 하지 않나

- **수치를 우리가 정하지 않는다.** 아래 값은 도면에서 읽은 것이고, 시설마다 다를 수 있다.
  프로파일이 값을 주면 그것이 이긴다(`spec_for(scope, profile)`).
  실제로 가나(QUINTEX) 프로젝트는 `등급 변경 12Pa / 동일 등급 5Pa` 로 또 다르다.
- 압력이 없는 방은 **판정하지 않는다**. 0 으로 채우지 않는다.
"""
from __future__ import annotations

from dataclasses import dataclass

from ._scope import API, FINISHED, STERILE

# 유형 코드
CASCADE = "cascade"
CASCADE_EQ = "cascade_by_equilibration"
BUBBLE = "bubble"
SINK = "sink"
UNKNOWN = "unknown"

TYPE_KO = {
    CASCADE: "Cascade airlock",
    CASCADE_EQ: "Cascade airlock (by equilibration)",
    BUBBLE: "Bubble airlock",
    SINK: "Sink airlock",
    UNKNOWN: "판정 불가",
}


@dataclass(frozen=True)
class PressureSpec:
    """한 시설의 에어락 압력 기준. **도면 범례에서 읽은 값이 기본값**이다."""
    nominal_pa: float          # 에어락 기준 압력
    delta_min_pa: float        # 허용 ΔP 하한
    delta_max_pa: float        # 허용 ΔP 상한
    source: str                # 이 값이 어디서 왔나 (감사 추적)

    def delta_ok(self, dp: float) -> bool:
        return self.delta_min_pa <= abs(dp) <= self.delta_max_pa


# 859 생물학적제제동 실간차압도 p2 범례에서 읽은 값.
# **한 도면에 무균/비무균 표가 나란히 있어 대조가 가능했다.**
_SPEC_BY_SCOPE = {
    STERILE: PressureSpec(12.5, 10.0, 15.0,
                          "도면범례 859 생물학적제제동 실간차압도 p2 (무균제제)"),
    FINISHED: PressureSpec(15.0, 9.0, 21.0,
                           "도면범례 859 생물학적제제동 실간차압도 p2 (비무균제제)"),
    API: PressureSpec(15.0, 9.0, 21.0,
                      "도면범례 859 (비무균제제 표를 원료의약품에 준용 - **추정**)"),
}


def spec_for(facility_scope: str | None, profile: dict | None = None) -> PressureSpec | None:
    """이 시설에 쓸 압력 기준.

    **프로파일이 있으면 프로파일이 이긴다.** 도면 범례 값은 어디까지나 기본값이다.
    시설마다 자사 기준이 다르다(가나 12/5, 코루제약 12/6, 04_주사제필러 10~15/10).
    모르면 None -> 규칙이 판정하지 않는다.
    """
    if profile:
        n = profile.get("airlock_nominal_pa")
        lo = profile.get("airlock_delta_min_pa")
        hi = profile.get("airlock_delta_max_pa")
        if n is not None and lo is not None and hi is not None:
            return PressureSpec(float(n), float(lo), float(hi), "시설 프로파일")
    if facility_scope is None:
        return None
    return _SPEC_BY_SCOPE.get(facility_scope)


def classify(left_pa: float | None, room_pa: float | None,
             right_pa: float | None) -> str:
    """양옆 두 방과 에어락 자신의 압력으로 **유형을 가른다.**

        에어락이 양옆 둘 다보다 높다  -> Bubble   (전실을 보호)
        에어락이 양옆 둘 다보다 낮다  -> Sink     (오염을 전실에 가둠)
        에어락이 양옆 사이            -> Cascade  (한 방향으로 흘러내림)
        에어락 압력을 모른다           -> Cascade(by equilibration) 후보

    `by equilibration` 은 도면에서 **에어락 자체 압력이 표기되지 않고 ΔP 가 하나만**
    적힌 형식이다(급기 없이 양쪽 압력차로 자연 평형). 그래서 room_pa=None 일 때
    양옆 압력이 서로 다르면 이쪽으로 본다. **단정이 아니라 후보**다.
    """
    if left_pa is None or right_pa is None:
        return UNKNOWN
    if room_pa is None:
        return CASCADE_EQ if left_pa != right_pa else UNKNOWN
    hi = max(left_pa, right_pa)
    lo = min(left_pa, right_pa)
    if room_pa > hi:
        return BUBBLE
    if room_pa < lo:
        return SINK
    if lo <= room_pa <= hi and left_pa != right_pa:
        return CASCADE
    # 양옆이 같은데 에어락이 그 사이 = 같은 값. 방향이 없다
    return UNKNOWN


# 유형별 **적용 조건** - 압력이 아니라 **양옆 등급이 같은가**로 갈린다.
#   출처 3건이 같은 문장을 쓴다(2026-07-30 범례 정독):
#     1077 의료기기 제조소 실간차압도  / 994 내용고형제·주사제 실간차압도
#     979 병원 첨단세포치료제 차압표시도
#       "Cascade airlock: 청정도 변경시 또는 동일 청정도에서 적용"
#       "Cascade airlock(by equilibration): 청정도 변경시 또는 동일 청정도에서 적용"
#       "Bubble airlock: 동일 청정도간 적용"
#       "Sink airlock: 동일 청정도간 적용"
#   -> Bubble 과 Sink 는 **등급이 같을 때만** 쓴다. Cascade 는 아무 때나 쓴다.
SAME_GRADE_ONLY = (BUBBLE, SINK)


def type_fits_grades(kind: str, left_grade: str | None,
                     right_grade: str | None) -> bool | None:
    """이 유형을 이 자리에 써도 되나. **판정 불가는 None** 이다(True 아니다).

    등급을 모르면 판정하지 않는다. `False` 를 돌려주면 없는 위반을 만들고,
    `True` 를 돌려주면 있는 위반을 숨긴다. 둘 다 하면 안 된다.
    """
    if kind not in SAME_GRADE_ONLY:
        return True                    # Cascade 계열은 조건이 없다
    if not left_grade or not right_grade:
        return None                    # 등급을 모른다 -> 판정하지 않는다
    return left_grade == right_grade


def grade_of_anteroom(neighbor_grades: list[str | None],
                      rank: dict[str, int]) -> str | None:
    """전실 등급 = **양옆 중 상위 등급**.

    근거가 셋이다(모듈 docstring 참조). 등급을 모르는 이웃은 무시하고,
    하나도 모르면 None(판정하지 않는다).

    `rank` 는 시설 프로파일의 등급 서열이다. **전역 사전을 쓰지 않는다** -
    CNC 문자 대응이 프로젝트마다 다르다(580 F=시험실, 1116 F=보관소).

    ※ 이 저장소의 `grade_rank` 관례는 **클수록 깨끗하다**
      (`{A: 5, B: 4, C: 3, D: 2, CNC: 1, NC: 0}`, rules/gmp_osd_v1.yaml).
      처음에 반대로 짰다가 adj_001/002/005 와 어긋나는 걸 발견해 고쳤다.
      규칙마다 서열 방향이 다르면 **조용히 반대로 판정**한다.
    """
    known = [g for g in neighbor_grades if g and g in rank]
    if not known:
        return None
    return max(known, key=lambda g: rank[g])   # rank 가 클수록 상위(깨끗한) 등급


def evaluate_airlock(left_pa: float | None, room_pa: float | None,
                     right_pa: float | None,
                     spec: PressureSpec | None,
                     left_grade: str | None = None,
                     right_grade: str | None = None) -> dict:
    """에어락 하나를 판정해 사람이 읽을 근거까지 돌려준다.

    반환: {유형, 판정, 근거[]}
      판정 = ok | out_of_range | type_mismatch | undecidable
    **판정 불가를 ok 로 만들지 않는다.** 압력이 없으면 undecidable 이다.

    등급을 주면 **유형이 그 자리에 맞는지도** 본다(Bubble/Sink 는 동일 등급 전용).
    등급을 안 주면 그 검사만 건너뛴다 - 압력 판정은 그대로 돌아간다.
    """
    kind = classify(left_pa, room_pa, right_pa)
    ev: list[str] = [f"유형: {TYPE_KO[kind]}"]

    # 유형이 자리에 맞나 - **압력 기준을 몰라도 이건 볼 수 있다.**
    fits = type_fits_grades(kind, left_grade, right_grade)
    if fits is False:
        return {"kind": kind, "verdict": "type_mismatch",
                "evidence": ev + [
                    f"{TYPE_KO[kind]} 은 **동일 청정도간**에만 쓴다. "
                    f"양옆이 {left_grade} / {right_grade} 로 다르다",
                    "근거: 도면범례 1077 의료기기 / 994 내용고형제·주사제 / 979 세포치료제",
                ]}

    if spec is None:
        return {"kind": kind, "verdict": "undecidable",
                "evidence": ev + ["압력 기준(제형/프로파일)을 모른다 → 판정하지 않는다"]}
    ev.append(f"기준: {spec.nominal_pa}Pa, 허용 ΔP {spec.delta_min_pa}~{spec.delta_max_pa}Pa "
              f"({spec.source})")

    if kind == UNKNOWN:
        return {"kind": kind, "verdict": "undecidable",
                "evidence": ev + ["양옆 또는 에어락 압력이 없어 유형을 가릴 수 없다"]}

    if kind == CASCADE_EQ:
        dp = abs((left_pa or 0) - (right_pa or 0))
        ok = spec.delta_ok(dp)
        ev.append(f"양 끝 ΔP {dp:g}Pa "
                  f"({'허용 범위 안' if ok else '허용 범위 밖'})")
        return {"kind": kind, "verdict": "ok" if ok else "out_of_range",
                "evidence": ev}

    # Cascade / Bubble / Sink 는 양쪽 문마다 ΔP 를 본다
    d_left = abs((room_pa or 0) - (left_pa or 0))
    d_right = abs((room_pa or 0) - (right_pa or 0))
    bad = [f"{side} ΔP {d:g}Pa"
           for side, d in (("좌", d_left), ("우", d_right))
           if not spec.delta_ok(d)]
    ev.append(f"좌 ΔP {d_left:g}Pa / 우 ΔP {d_right:g}Pa")
    if bad:
        return {"kind": kind, "verdict": "out_of_range",
                "evidence": ev + ["허용 범위 밖: " + ", ".join(bad)]}
    return {"kind": kind, "verdict": "ok", "evidence": ev}
