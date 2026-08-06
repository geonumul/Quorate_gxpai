"""ITL-001 - **인터락에 비상 해제 장치가 없다** (major). 신규 (2026-07-30).

## 도면 다섯 장이 같은 요구를 적는다

    1089 A17 비상탈출동선 / 1068 A17
      "화재 등의 비상발생 시에는 **모든 Door Interlock 이 자동으로 해지** 되어야 함
       (또한, 모든 Door Interlock 설치 구역에 **수동으로 해지할 수 있는 장치**가
        있어야 함)"

    864 도어인터락 설치위치도  "3. 모든 Door Interlock **소방신호 연동 시 해제**"
    920 도어인터락 설치위치도  "2. 모든 Door Interlock 소방신호 연동 시 해제"

    1068 A07 / 1089 A07 / 864 / 920
      "1) Door Interlock Device / Alarm
        (**비상 시 수동해지가 해당 현장에서 가능하여야 함** / 재실확인등(경광등))"

    화장품 M02(BAK)  "문 잠금장치 + **비상해제스위치**"
                     "※ **Power Out - Door Unlock**"(정전 시 잠금 해제)

**근거가 다섯이다.** 그리고 조문 쪽 뒷받침도 있다 - 인터락은 사람을 가두는 장치이므로
피난이 우선한다(건축법시행령 제34조, 우리 `EGR-001` 과 같은 축).

## 왜 시설 단위인가

우리는 인터락을 방·개구부에 붙일 수 있지만 **해제 장치는 도면에 심볼로 그려지지
않는다.** 주기에 문장으로 적힌다. 그래서 "이 문에 해제 장치가 없다"를 말할 수 없다.
말할 수 있는 것은 **"인터락이 있는 시설인데 해제 요구가 도면에 적혀 있지 않다"** 다.

    인터락이 있고 + 해제 표기가 0     -> 확인 요청
    인터락이 있고 + 해제 표기가 있다   -> 통과
    인터락이 없다                    -> 대상 아님
    인터락 자료가 없다(None)          -> 판정 불가

## 하지 않는 것

- **정전 해제와 소방 연동 해제를 같은 것으로 세지 않는다.** 화장품 도면은
  `Power Out - Door Unlock`(정전), 864·920 은 `소방신호 연동`, 1089 는 `수동 해지`다.
  셋이 서로를 대신하지 못한다(정전이 아닌 화재도 있고, 신호가 죽는 경우도 있다).
  그래서 종류별로 세고 **하나라도 없으면 그 종류를 적어 알린다.**
- severity 기본은 major 다. 사람이 갇히는 문제라 확인요청보다 무겁다.
  다만 개념설계 단계에서 주기에 안 적혔을 수 있어 `판단` 에 보류를 적는다.
"""
from __future__ import annotations

# 도면에서 실제로 본 표기. 종류를 섞지 않는다.
RELEASE_KINDS: dict[str, tuple[str, ...]] = {
    "manual": ("수동해지", "수동 해지", "수동해제", "비상해제스위치", "수동으로 해지"),
    "fire": ("소방신호", "소방 신호", "화재", "비상발생"),
    "power": ("Power Out", "정전", "Door Unlock"),
}


def evaluate(cfg: dict, interlock_count: int | None,
             release_counts: dict[str, int] | None = None) -> list[dict]:
    """인터락 수와 해제 장치 표기 수를 견준다. **시설 단위 판정**이다.

    `interlock_count` None  -> 인터락 자료가 없다. 판정하지 않는다
    `release_counts` None   -> 해제 표기를 찾아본 적이 없다. 판정하지 않는다
                               (`{}` 는 '찾았는데 없다'로 0 과 같다)
    """
    if interlock_count is None:
        return []
    if not interlock_count:
        return []                       # 인터락이 없다 -> 대상 아님
    if release_counts is None:
        return [{
            "severity": "minor",
            "rooms": [],
            "message": (f"인터락 해제 장치 판정 불가: 인터락 {interlock_count}개가 "
                        f"있으나 해제 표기 자료가 없다"),
            "evidence": {
                "interlock_count": interlock_count,
                "찾는_표기": {k: list(v) for k, v in RELEASE_KINDS.items()},
                "근거": ("도면범례 1089 A17 / 1068 A17 / 864 / 920 / 화장품 M02"),
                "판단": "보류. 도어인터락 설치위치도 또는 비상탈출동선 주기가 필요하다",
            },
        }]

    want = tuple(cfg.get("required_kinds") or ("manual", "fire"))
    missing = [k for k in want if not release_counts.get(k)]
    if not missing:
        return []
    ko = {"manual": "수동 해지 장치", "fire": "소방신호 연동 해제",
          "power": "정전 시 해제"}
    return [{
        "severity": cfg.get("severity", "major"),
        "rooms": [],
        "message": (f"인터락 {interlock_count}개가 있는데 "
                    + ", ".join(ko.get(k, k) for k in missing)
                    + " 표기가 도면에 없다"),
        "evidence": {
            "interlock_count": interlock_count,
            "요구": [ko.get(k, k) for k in want],
            "없는_것": [ko.get(k, k) for k in missing],
            "찾은_수": dict(release_counts),
            "근거": ("1089 A17 / 1068 A17 - '화재 등의 비상발생 시에는 모든 Door "
                   "Interlock 이 자동으로 해지 되어야 함(또한, 모든 Door Interlock "
                   "설치 구역에 수동으로 해지할 수 있는 장치가 있어야 함)' / "
                   "864·920 도어인터락 설치위치도 - '모든 Door Interlock 소방신호 "
                   "연동 시 해제' / 화장품 M02 - '문 잠금장치 + 비상해제스위치', "
                   "'Power Out - Door Unlock'. **근거 다섯 장.** "
                   "인터락은 사람을 가두는 장치이므로 피난이 우선한다"),
            "판단": ("보류. 개념설계 단계에서 주기에 안 적혔을 수 있다. "
                   "**정전 해제와 소방 연동 해제는 서로를 대신하지 못한다** - "
                   "정전이 아닌 화재도 있고 신호가 죽는 경우도 있다"),
        },
    }]


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    # 적재 경로가 아직 없다. 프로파일이 주면 쓴다. 없으면 None -> 판정 불가.
    itl = cfg.get("interlock_count")
    rel = cfg.get("release_counts")
    return evaluate(cfg, None if itl is None else int(itl), rel)
