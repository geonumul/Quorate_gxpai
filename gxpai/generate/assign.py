"""등급에서 **차압·환기횟수·공조계통을 배정한다.** 신규 (2026-07-30).

질의서는 방 이름과 등급만 준다. 그런데 차압도·환기횟수도·공조구분도를 그리려면
방마다 Pa, 회/hr, AHU 가 있어야 한다. 설계자는 그것을 **등급에서 정한다.**
우리도 같은 방식으로 배정하고, **배정값임을 잃지 않게 표시한다.**

## 차압 - 등급 계단 12.5Pa

979 병원 첨단세포치료제 B1F 실간차압도의 실제 값이 이렇다(관찰기록 027).

    0 - 7.5 - 20 - 32.5 - 45 - 57.5      첫 칸만 7.5, 나머지는 **12.5 간격**

## [2026-07-31] 이 계단이 검사기와 싸운다

979 의 첫 칸 7.5 는 실측이지만, `PRES-002` 는 **1068·1089 주기**의
`청정도가 변경되는 구역의 실간차압 : 10~15Pascal` 로 본다.
**서로 다른 시설의 값이다.** 그대로 두면 우리가 만든 도면이 우리 규칙에 걸린다
(실제 발주처 질의서로 돌렸더니 CNC->D 경계에서 위반 9건).

-> `first_step_pa` 를 인자로 뺐다. 부르는 쪽(`pipeline.py`)이 검사 기준과
   같은 값을 넘긴다. **기본값 7.5 는 그대로 둔다** - 979 근거는 살아 있다.
    무균전실 57.5 / 무균세포처리실 45 / 청정복도 32.5 / 갱의실 20 / 갱의전실 7.5 / 탈의실 0

그리고 주기가 기준을 적는다.

    "청정도가 변경되는 구역의 실간차압 : 10~15Pascal"
    "분진발생 등 오염예방이 요구되는 청정실 : 10~15Pascal(**12.5±2.5Pascal**)"
      (1068 / 1089, 문구 동일)

**12.5Pa 는 우리가 고른 수가 아니다.** 도면이 쓰는 값이고, 12.5±2.5 가 10~15 와 같다.

## 그러나 **같은 등급이라도 압력이 다르다**

979 에서 청정복도(C) 32.5 와 퇴실복도(C) 20 이 다르다(관찰기록 027).
**압력은 등급이 아니라 오염 흐름 경로상의 위치로 정해진다.**
우리는 경로를 모르므로 **등급만으로 배정한다.** 그래서 이 값은 **제안**이지 정답이 아니다.
`pressure_source='등급배정'` 으로 표시하고 도면에도 그 사실을 적는다.

## 환기횟수 - 설계요구값이 있으면 그것을

1068 / 1089 환기횟수 표시도가 등급별로 두 수를 준다(24번 문서 2절).

    Grade B 공정구역  Process 40 / **Design 45**
    Grade C          Process 30 / **Design 35**
    Grade D          Process 20 / **Design 22**
    CNC              5 / 8 / 10 (구역 성격별)

**비율이 등급마다 다르다**(1.125 / 1.17 / 1.10). 안전율 하나로 계산하면 안 된다.
그래서 표를 그대로 쓴다. 시설이 다른 값을 주면 프로파일이 이긴다.

## 하지 않는 것

- **배정값을 도면값처럼 말하지 않는다.** 모든 배정에 출처를 붙인다.
- 등급이 없는 방에는 아무것도 배정하지 않는다. 0Pa 로 채우면 동압이라고 말하는 것이 된다.
- 봉쇄형(분진실이 저압)을 자동으로 만들지 않는다. 그건 공정을 알아야 한다
  (`_regime.py` 가 이름으로 추정하지만 **추정이다**). 프로파일이 지정할 때만 뒤집는다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# 등급 서열. 저장소 관례대로 **클수록 깨끗하다**(rules/gmp_osd_v1.yaml).
RANK: dict[str, int] = {"A": 5, "B": 4, "C": 3, "D": 2,
                        "E": 1, "F": 1, "G": 1, "CNC": 1, "NC": 0}
# 등급 한 칸당 차압(Pa). 979 도면의 계단이 12.5 다.
STEP_PA = 12.5
# NC 를 0 으로 두고 한 칸씩 올린다. 979 는 첫 칸만 7.5 였다(CNC->D 경계).
FIRST_STEP_PA = 7.5

# 등급별 설계요구 환기횟수(회/hr). 1068 / 1089 환기횟수 표시도.
DESIGN_ACH: dict[str, float] = {"A": 600.0, "B": 45.0, "C": 35.0, "D": 22.0,
                                "CNC": 10.0, "E": 10.0, "F": 10.0, "G": 10.0}
# 공정요구값(참고). 판정에는 설계요구값을 쓴다.
PROCESS_ACH: dict[str, float] = {"B": 40.0, "C": 30.0, "D": 20.0, "CNC": 5.0}


@dataclass
class Assignment:
    """방 하나에 배정한 값과 **그 근거**."""
    room_no: str
    grade: str | None = None
    pressure_pa: float | None = None
    ach: float | None = None
    ahu: str | None = None
    source: dict = field(default_factory=dict)


def pressure_ladder(grades: list[str | None],
                    rank: dict[str, int] | None = None,
                    step_pa: float = STEP_PA,
                    first_step_pa: float = FIRST_STEP_PA) -> dict[str, float]:
    """등급 -> Pa 계단. **쓰인 등급만** 올린다.

    979 의 계단을 따른다: NC 0, 첫 칸 7.5, 그다음부터 12.5 씩.
    등급이 하나뿐이면 전부 0 이다(계단이 없다).
    """
    rk = rank or RANK
    used = sorted({g for g in grades if g and g in rk}, key=lambda g: rk[g])
    out: dict[str, float] = {}
    pa = 0.0
    for i, g in enumerate(used):
        if i == 0:
            pa = 0.0
        elif i == 1:
            pa = first_step_pa
        else:
            pa += step_pa
        out[g] = pa
    return out


def assign(rooms, *, rank: dict[str, int] | None = None,
           design_ach: dict[str, float] | None = None,
           step_pa: float = STEP_PA,
           first_step_pa: float = FIRST_STEP_PA,
           ahu_by_section: bool = True) -> list[Assignment]:
    """`RoomShape` 목록에 차압·환기횟수·AHU 를 배정한다.

    **등급이 없는 방에는 아무것도 배정하지 않는다.**
    """
    rk = rank or RANK
    ach_tbl = design_ach or DESIGN_ACH
    # **첫 칸을 안 넘겨서 생성기와 검사기가 싸웠다.** `first_step_pa` 기본값 7.5 는
    #   979 도면 실측인데, 검사기는 1068·1089 주기의 `10~15Pa` 로 본다.
    #   서로 다른 시설의 값이라 우리 도면이 우리 규칙에 걸렸다(실제로 위반 9건).
    #   -> 부르는 쪽이 검사 기준과 같은 값을 넘길 수 있게 인자로 뺐다
    ladder = pressure_ladder([getattr(r, "grade", None) for r in rooms],
                             rk, step_pa, first_step_pa)

    out: list[Assignment] = []
    for r in rooms:
        g = getattr(r, "grade", None)
        if not g:
            out.append(Assignment(room_no=r.room_no, grade=None,
                                  source={"판단": "등급을 모른다 -> 배정하지 않는다"}))
            continue
        pa = ladder.get(g)
        ach = ach_tbl.get(g)
        sec = getattr(r, "section", "") or ""
        ahu = None
        if ahu_by_section:
            # 실제 도면의 AHU 는 **구역 x 등급**으로 갈린다
            #   1068 `P1AHU1(Grade C, D, CNC)` / `P1AHU2(Grade B)`
            #   무균(B 이상)은 따로 뽑는다
            zone = "P" if sec else "P"
            band = "B" if rk.get(g, 0) >= rk.get("B", 4) else "G"
            ahu = f"AHU-{zone}-{band}"
        out.append(Assignment(
            room_no=r.room_no, grade=g, pressure_pa=pa, ach=ach, ahu=ahu,
            source={
                "pressure": (f"등급 계단 배정({step_pa:g}Pa 간격). "
                             "979 실간차압도의 실제 계단 0-7.5-20-32.5-45-57.5 와 "
                             "1068·1089 주기 '10~15Pascal(12.5±2.5Pascal)' 근거. "
                             "**같은 등급이라도 경로에 따라 다르다 - 이 값은 제안이다**"),
                "ach": ("등급별 설계요구값(Design Requirements). "
                        "1068·1089 환기횟수 표시도. 비율이 등급마다 달라 "
                        "안전율 하나로 계산하지 않는다"),
                "ahu": ("구역 x 등급으로 계통을 가른다. 1068 `P1AHU1(Grade C, D, CNC)` / "
                        "`P1AHU2(Grade B)` 처럼 무균을 따로 뽑는다. **초안이다**"),
            }))
    return out


def to_values(assigns: list[Assignment], *,
              client: dict | None = None) -> list:
    """배정 결과 -> `Value` 목록. **우리 값은 전부 `proposal` 이다.**

    `client` 는 발주처가 준 값(`{방번호: {키: 값}}`). 있으면 **언제나 이긴다.**
    지금까지는 우리 배정값과 발주처 값이 같은 칸에 들어가 주기 문장으로만
    구별됐다. 이제 자료구조가 가른다 - `proposal` 은 아무것도 못 밀어낸다.

    질의서에서 읽은 값도 여기로 들어와야 한다(`basis="client"`).
    아직 안 이었다 - `SpecRoom.attrs` 의 온습도·차압을 잇는 것이 다음이다.
    """
    from ..core.value import Value

    out = []
    cl = client or {}
    for a in assigns:
        got = cl.get(a.room_no, {})
        for key, mine in (("pressure_pa", a.pressure_pa), ("ach", a.ach)):
            if key in got and got[key] is not None:
                out.append(Value(key=key, value=got[key], origin="requirement",
                                 basis="client", room_no=a.room_no,
                                 source="발주처가 준 값"))
            if mine is not None:
                out.append(Value(
                    key=key, value=mine, origin="design", basis="proposal",
                    room_no=a.room_no,
                    source=a.source.get(key.split("_")[0], "")))
        if a.grade:
            out.append(Value(key="grade", value=a.grade, origin="design",
                             basis="extracted", room_no=a.room_no,
                             source="질의서 청정도 칸"))
    return out


def to_room_map(assigns: list[Assignment]) -> dict[str, Assignment]:
    return {a.room_no: a for a in assigns}


# 온습도. **방 속성이 아니라 AHU 속성**이다 - 방은 AHU 를 통해 조건을 받는다.
#   1068 / 1089 공조구분도가 AHU 마다 이 묶음을 붙인다(24번 문서 3절).
#
#       P1AHU1(Grade C, D, CNC)  온도 공정 20~25℃ / 디자인 22±2℃
#                                습도 공정 70%RH 이하 / 디자인 65%RH 이하
#       P1AHU2(Grade B) 무균     온도 공정 18~24℃ / 디자인 21±2℃
#
#   **환기횟수와 같은 2단 구조**다 - 디자인이 공정보다 엄격하다(폭이 좁고 상한이 낮다).
#   이 설계사의 일관된 방식이지 우연이 아니다.
#
#   [주의] **이 수는 한 설계사의 값이다.** 제형·공정에 따라 달라진다
#   (저습 구역은 40%RH, 냉장실은 3~7℃). 프로파일이 주면 그것이 이긴다.
AHU_CONDITIONS: dict[str, dict] = {
    "무균": {
        "온도_공정": "18~24℃", "온도_디자인": "21±2℃",
        "습도_공정": "70%RH 이하", "습도_디자인": "65%RH 이하",
    },
    "일반": {
        "온도_공정": "20~25℃", "온도_디자인": "22±2℃",
        "습도_공정": "70%RH 이하", "습도_디자인": "65%RH 이하",
    },
}


def ahu_table(assigns: list[Assignment], conditions: dict | None = None
              ) -> list[dict]:
    """**AHU 일람표.** 계통마다 담당 등급·방 수와 온습도를 적는다.

    온습도를 방마다 적지 않는 이유가 있다. 도면이 AHU 에 붙여 놓았고,
    실제로 그것이 맞다 - 한 AHU 가 여러 방에 같은 공기를 보낸다.
    방마다 적으면 **한 계통 안에서 값이 달라도 안 보인다.**
    """
    cond = conditions or AHU_CONDITIONS
    by: dict[str, dict] = {}
    for a in assigns:
        if not a.ahu:
            continue
        d = by.setdefault(a.ahu, {"AHU": a.ahu, "등급": set(), "방 수": 0,
                                  "환기횟수(회/hr)": set()})
        d["등급"].add(a.grade)
        d["방 수"] += 1
        if a.ach is not None:
            d["환기횟수(회/hr)"].add(a.ach)

    out = []
    for name, d in sorted(by.items()):
        sterile = name.endswith("-B")
        c = cond["무균" if sterile else "일반"]
        out.append({
            "AHU": name,
            "담당 등급": sorted(g for g in d["등급"] if g),
            "방 수": d["방 수"],
            "환기횟수(회/hr)": sorted(d["환기횟수(회/hr)"]),
            **c,
            "SA 필터": None,          # 모른다 - Terminal HEPA 여부는 공정이 정한다
            "RA 비율": None,          # 1089 무균은 0%(전배기), 일반은 80~90%
            "근거": ("1068·1089 공조구분도의 AHU 온습도 묶음. "
                   "**공정/디자인 2단 구조는 환기횟수와 같다.** "
                   "이 수는 **한 설계사의 값**이다 - 저습 구역(40%RH)이나 "
                   "냉장실(3~7℃)은 다르다. 프로파일이 주면 그것이 이긴다"),
        })
    return out
