"""**중요도 구분 LEVEL 1~5.** 신규 (2026-07-31).

## 근거 - 도면이 분류 기준을 적어 놓았다

864 `내용고형제 작업소_중요도 구분도` 범례 원문. 우리가 지어낸 것이 아니다.

    청정도 관리구역
      LEVEL 1  핵심지역 [Core & Critical Area, High Risk]
        공정 진행중 지속적인 (원료)의약품 노출, 분진발생, 제습요구 작업실 /
        오염 및 교차오염 위험이 높은 작업실
      LEVEL 2  중요지역 [Major Area, Medium Risk]
        공정 시작시(원료, 반제품 투입) 또는 회수시에 의약품 부분 노출,
        오염 및 교차오염 위험이 핵심지역보다 상대적으로 낮은 작업실
      LEVEL 3  일반지역 [Minor Area, Low Risk]
        의약품 노출이 없으며 위험이 중요지역보다 낮은 구역 또는 없는 구역 /
        **중요 및 핵심구역의 준비구역**
    청정도 비관리구역
      LEVEL 4  관리지역 [Controlled Not Classified, Rare Risk]
        청정도는 관리하지 않으나 일정 수준의 GMP 관리가 필요한 지역
      LEVEL 5  비관리지역 [Non Controlled, No Risk]
        관리지역을 출입하기 위한 지역 또는 보조 구역 / 사무구역 등

그리고 **분류 기준의 우선순위까지** 적혀 있다.

    a) 의약품 노출여부
    b) 의약품 노출의 정도(100% 또는 일부)
    c) 청정도

이 순서를 그대로 코드로 옮긴다. **우리가 순서를 정하지 않았다.**

## 왜 중요한가 - 값 하나가 아니라 관리 강도를 정한다

같은 범례의 주기 4번.

    작업실 중요도 구분에 따라 **환경모니터링 주기, Sampling 위치, 청소주기 및 절차,
    차압, 환기횟수 등의 엄격도**를 조정하여 관리함으로써 의약품 품질에 미치는
    영향을 최소화함

중요도는 도면 한 장이 아니라 **운영 기준의 뿌리**다.

## [함정] 중요도와 오염도는 라벨이 똑같다

    중요도 LEVEL 1~5   **제품 품질** 위험 (1116·1010·864 중요도 구분도)
    오염도 LEVEL 1~5   **독성 노출** 위험 (1073 오염도 구분도)

폐기물 처리구역은 중요도로는 낮고 오염도로는 3 이다. `_model.py` 가 이미
두 칸으로 나눠 뒀다. **이 모듈은 중요도만 다룬다.**

## 이 값은 제안이다

노출 여부를 우리는 **방 이름으로 추정한다.** 실제로는 공정 설명서를 봐야 한다.
그리고 낱말표는 **864 한 시설**에서 읽은 것이다. 도면에 그렇게 적는다.
[[generated-values-are-proposals]]
"""
from __future__ import annotations

from dataclasses import dataclass, field

LEVELS: dict[int, tuple[str, str]] = {
    1: ("핵심지역", "Core & Critical Area, High Risk Area"),
    2: ("중요지역", "Major Area, Medium Risk Area"),
    3: ("일반지역", "Minor Area, Low Risk Area"),
    4: ("관리지역", "Controlled Not Classified Area, Rare Risk Area"),
    5: ("비관리지역", "Non Controlled Area, No Risk"),
}

# **의약품이 계속 열려 있는 공정.** 범례의 `지속적인 (원료)의약품 노출, 분진발생`.
#   분진이 나는 공정이 여기 다 들어간다 - 864 가 그렇게 묶었다
EXPOSED_CONTINUOUS = (
    "칭량", "혼합", "배합", "과립", "건조", "정립", "타정", "코팅", "선별",
    "충전", "분쇄", "체과", "조립", "캡슐", "성형", "조제", "여과", "밀봉",
)
# **투입·회수 때만 부분 노출.** 범례의 `공정 시작시(원료, 반제품 투입) 또는 회수시`
EXPOSED_PARTIAL = (
    "투입", "회수", "반제품", "중간체", "공정검사", "IPC", "샘플", "검체",
    "포장", "내포장", "라벨",
)
# **노출이 없는 준비구역.** 범례가 `중요 및 핵심구역의 준비구역` 을 LEVEL 3 으로 둔다
PREP_AREA = (
    "전실", "갱의", "탈의", "샤워", "에어락", "에어록", "복도", "세척", "세정",
    "준비", "대기", "퇴실", "손세정",
)
# 사무·후생. 범례가 `사무구역 등` 이라고 명시
SUPPORT = ("사무", "회의", "휴게", "탕비", "화장실", "식당", "락커", "경비")

# 청정도 관리구역인가. **등급 라벨이 아니라 프로파일 순위로 가른다**
#   (반도체·식품이면 라벨이 다르다 - `_grades` 와 같은 이유)
DEFAULT_CLEAN_MIN = "D"


@dataclass
class Importance:
    room_no: str
    level: int | None = None
    label: str = ""
    basis: str = ""


@dataclass
class ImportanceResult:
    items: list = field(default_factory=list)
    unknown: list = field(default_factory=list)
    notes: list = field(default_factory=list)


def _has(name: str, words) -> bool:
    n = (name or "").replace(" ", "").upper()
    return bool(n) and any(w.replace(" ", "").upper() in n for w in words)


def level_of(name: str, grade: str | None, rank: dict,
             clean_min_rank: int | None, words: dict | None = None
             ) -> tuple[int | None, str]:
    """방 하나의 중요도. **범례가 적은 우선순위를 그대로 따른다.**

        a) 의약품 노출여부  ->  b) 노출 정도  ->  c) 청정도

    그래서 **노출부터 본다.** 청정도를 먼저 보면 순서가 뒤집힌다 -
    같은 D 구역 안에도 타정실(LEVEL 1)과 전실(LEVEL 3)이 같이 있다.
    """
    # **낱말표는 프로파일이 더할 수 있다.** 무균은 `동결건조` 가 노출 공정이다.
    #   안 주면 코드 기본(864 한 시설에서 읽은 것)을 그대로 쓴다
    w = words or {}
    cont = w.get("exposed_continuous", EXPOSED_CONTINUOUS)
    part = w.get("exposed_partial", EXPOSED_PARTIAL)
    prep = w.get("prep_area", PREP_AREA)
    sup = w.get("support", SUPPORT)
    r = rank.get((grade or "").strip().upper()) if grade else None
    clean = (r is not None and clean_min_rank is not None
             and r >= clean_min_rank)

    # a) 노출 여부 + b) 노출 정도. **청정도 관리구역 안에서만 1·2 가 된다**
    if clean:
        if _has(name, cont):
            return 1, ("공정 진행중 지속적인 의약품 노출·분진발생 작업실. "
                       "864 범례 [Core & Critical Area]")
        if _has(name, part):
            return 2, ("공정 시작·회수 시 의약품 부분 노출. "
                       "864 범례 [Major Area]")
        return 3, ("청정도 관리구역이나 의약품 노출이 없다. "
                   "864 범례 [Minor Area] - 핵심·중요구역의 준비구역 포함")

    # c) 청정도. 관리구역이 아니면 4·5 로 간다
    if r is None:
        # **등급을 모르면 판정하지 않는다.** 5 로 채우면 사무실로 둔갑한다
        return None, "등급을 몰라 중요도를 못 정했다"
    if _has(name, sup):
        return 5, ("관리지역 출입·보조 구역, 사무구역. 864 범례 [Non Controlled]")
    if _has(name, prep):
        return 4, ("청정도는 관리 안 하나 GMP 관리가 필요한 지역. "
                   "864 범례 [Controlled Not Classified]")
    return 4, ("청정도 비관리구역이나 자재·완제품을 다루는 지역으로 본다. "
               "864 범례 [Controlled Not Classified]")


def build(shapes, rank: dict | None = None, profile=None,
          clean_min: str = DEFAULT_CLEAN_MIN) -> ImportanceResult:
    """방마다 중요도를 붙인다. **모르면 안 붙인다.**"""
    from ..core.words import words_of
    from .csp import RANK

    rk = rank or RANK
    cmin = rk.get(clean_min.upper())
    words = {k: words_of(profile, k, base) for k, base in (
        ("exposed_continuous", EXPOSED_CONTINUOUS),
        ("exposed_partial", EXPOSED_PARTIAL),
        ("prep_area", PREP_AREA), ("support", SUPPORT))}
    res = ImportanceResult()
    for s in shapes:
        if getattr(s, "kind", "room") not in ("room", "gowning", "corridor"):
            continue
        lv, why = level_of(s.name or "", getattr(s, "grade", None), rk,
                           cmin, words)
        if lv is None:
            res.unknown.append(s.name or s.room_no)
            continue
        res.items.append(Importance(room_no=s.room_no, level=lv,
                                    label=LEVELS[lv][0], basis=why))
    res.notes = [
        "**분류 기준과 우선순위는 864 도면이 적어 놓은 것이다** - "
        "a) 의약품 노출여부 b) 노출 정도 c) 청정도. 우리가 정한 순서가 아니다",
        "**노출 여부를 방 이름으로 추정했다.** 실제로는 공정 설명서를 봐야 한다. "
        "이 값은 제안이지 확정이 아니다",
        "낱말표는 **864 한 시설**에서 읽었다. 제형이 다르면 달라진다",
        "중요도(제품 품질 위험)와 **오염도(독성 노출 위험)는 다른 축**이다. "
        "라벨이 똑같이 LEVEL 1~5 라 섞이기 쉽다 - 여기는 중요도만 본다",
        "864 주기 4번: 중요도에 따라 **환경모니터링 주기·Sampling 위치·"
        "청소주기·차압·환기횟수의 엄격도**를 조정한다. 도면 한 장이 아니라 "
        "운영 기준의 뿌리다",
    ]
    if res.unknown:
        res.notes.append(
            f"**등급을 몰라 중요도를 못 정한 방 {len(res.unknown)}개**: "
            + ", ".join(res.unknown[:6])
            + ". 5(비관리)로 채우면 사무실로 둔갑한다 - 비워 뒀다")
    return res


def to_table(res: ImportanceResult) -> list[dict]:
    return [{"방번호": i.room_no, "중요도": f"LEVEL {i.level}",
             "구분": i.label, "영문": LEVELS[i.level][1], "근거": i.basis}
            for i in res.items]
