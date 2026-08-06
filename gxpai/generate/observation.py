"""**관찰설비 - 견시창과 CCTV.** 신규 (2026-07-31).

## 도면이 스스로 "여기까지"라고 적어 놓았다

1089 `혁신항암치료연구센터` A01 주기 원문.

    **Remote Camera(CCTV)의 설치 위치는 기본설계에서 결정한다.**
      1) GMP요구사항(아래 내용 참조)
      2) 작업자 안전측면(특히, LN2 취급 장소 등)

**그래서 우리는 CCTV 자리를 안 정한다.** 개념설계 단계에서 정하면 도면이
스스로 "나중에 정한다"고 적어 놓은 것을 우리가 앞질러 지어내는 것이 된다.
`utility.py` 의 "수량과 세부 설치 위치는 상세설계에서 사용자 협의 후" 와 같다.

낼 수 있는 것은 **어느 방에 관찰이 필요한가**와 **왜 필요한가**다.
근거 둘도 도면이 적어 놓았다 - GMP 요구사항, 작업자 안전.

## 견시창은 다르다 - 벽에 뚫는 개구부다

견시창(View Panel)은 벽체에 들어가는 물리적 개구부라 **어느 벽인지**까지
말할 수 있다. 1116·1010 등에서 45건을 봤다. 다만 크기와 높이는 벽체 사양이
정하므로 **우리가 안 정한다.**

## 왜 필요한가 - 두 축이 다르다

    GMP 요구       무균 조작을 **밖에서 볼 수 있어야** 한다. 사람이 덜 들어갈수록 좋다
    작업자 안전    LN2·유해물질 취급 장소는 **안에 사람이 있는지** 밖에서 봐야 한다

두 축은 대상 방이 다르다. 무균실은 앞엣것, 위험물·극저온은 뒤엣것이다.
한 목록으로 뭉치면 왜 필요한지가 사라진다.

## 하지 않는 것

- **CCTV 자리를 정하지 않는다.** 도면이 기본설계에서 정한다고 적었다
- 견시창 크기·설치 높이를 정하지 않는다. 벽체 사양이 정한다
- "관찰설비가 없다"고 말하지 않는다. 우리가 못 정한 것이지 없는 것이 아니다
"""
from __future__ import annotations

from dataclasses import dataclass, field

# GMP 요구로 관찰이 필요한 방. **무균 조작을 밖에서 볼 수 있어야 한다**
GMP_WORDS = (
    "무균", "충전", "조제", "여과", "밀봉", "동결건조", "아이솔레이터",
    "isolator", "LAF", "RABS", "멸균",
)
# 작업자 안전으로 관찰이 필요한 방. 1089 주기가 `특히, LN2 취급 장소 등` 이라 적었다
SAFETY_WORDS = (
    "LN2", "액화질소", "질소", "냉동", "초저온", "동결", "용제", "인화",
    "위험물", "가스", "고압", "훈증", "VHP", "EO",
)
# 관찰 대상이 아닌 방. 사람이 상주하거나 볼 것이 없다
NOT_OBSERVED = ("사무", "회의", "휴게", "탕비", "화장실", "복도", "계단",
                "창고", "기계실", "전기실")

# 견시창을 벽에 낼 수 있는 청정도 경계. 이보다 낮으면 굳이 안 낸다
VIEW_MIN_GRADE = "C"


@dataclass
class Observed:
    room_no: str
    room_name: str
    reason: str            # gmp | safety | both
    devices: list = field(default_factory=list)   # 견시창 | CCTV
    basis: str = ""


@dataclass
class ObservationResult:
    items: list = field(default_factory=list)
    notes: list = field(default_factory=list)


def _has(name: str, words) -> bool:
    n = (name or "").replace(" ", "").upper()
    return bool(n) and any(w.replace(" ", "").upper() in n for w in words)


def build(shapes, rank: dict | None = None, profile=None,
          view_min: str = VIEW_MIN_GRADE) -> ObservationResult:
    """관찰이 필요한 방과 그 이유. **자리는 안 정한다.**"""
    from ..core.words import words_of
    from .csp import RANK

    rk = rank or RANK
    vmin = rk.get(view_min.upper())
    gmp_w = words_of(profile, "observe_gmp", GMP_WORDS)
    safe_w = words_of(profile, "observe_safety", SAFETY_WORDS)
    skip_w = words_of(profile, "not_observed", NOT_OBSERVED)
    res = ObservationResult()
    for s in shapes:
        if getattr(s, "kind", "room") not in ("room", "gowning"):
            continue
        nm = s.name or ""
        if _has(nm, skip_w):
            continue
        gmp = _has(nm, gmp_w)
        safe = _has(nm, safe_w)
        if not (gmp or safe):
            continue
        why = "both" if (gmp and safe) else ("gmp" if gmp else "safety")

        dev = ["CCTV"]
        r = rk.get((getattr(s, "grade", None) or "").strip().upper())
        # 견시창은 **벽에 뚫는 개구부**라 청정도 경계가 있어야 뜻이 있다
        if vmin is not None and r is not None and r >= vmin:
            dev.insert(0, "견시창")

        basis = {
            "gmp": ("무균 조작을 밖에서 볼 수 있어야 한다. 1089 A01 주기 "
                    "'GMP요구사항'"),
            "safety": ("작업자 안전. 1089 A01 주기 '작업자 안전측면"
                       "(특히, LN2 취급 장소 등)'"),
            "both": ("GMP 요구와 작업자 안전 둘 다. 1089 A01 주기"),
        }[why]
        res.items.append(Observed(room_no=s.room_no, room_name=nm,
                                  reason=why, devices=dev, basis=basis))

    res.notes = [
        "**CCTV 설치 위치를 정하지 않았다.** 1089 A01 주기 원문 - "
        "'Remote Camera(CCTV)의 설치 위치는 **기본설계에서 결정한다**'. "
        "도면이 스스로 나중에 정한다고 적어 놓은 것을 앞질러 지어내지 않는다",
        "견시창 크기와 설치 높이도 안 정했다. **벽체 사양이 정한다**",
        "필요 근거는 **두 축**이다 - GMP 요구(무균 조작을 밖에서 본다)와 "
        "작업자 안전(LN2 취급 장소 등). 대상 방이 다르므로 한 목록으로 "
        "뭉치지 않고 방마다 이유를 적었다",
        "**'관찰설비가 없다'는 뜻이 아니다.** 우리가 자리를 못 정한 것이다",
    ]
    if not res.items:
        res.notes.append(
            "관찰이 필요한 방을 못 찾았다. 무균·위험물 공정이 없는 시설이거나 "
            "**방 이름으로 못 알아본 것**이다 - 후자면 낱말표를 늘려야 한다")
    return res


def to_table(res: ObservationResult) -> list[dict]:
    kr = {"gmp": "GMP 요구", "safety": "작업자 안전", "both": "둘 다"}
    return [{"방번호": o.room_no, "방": o.room_name,
             "필요 이유": kr[o.reason], "설비": o.devices,
             "설치 위치": None,          # **기본설계에서 정한다**
             "근거": o.basis}
            for o in res.items]
