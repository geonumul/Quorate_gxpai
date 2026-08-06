# -*- coding: utf-8 -*-
"""FD-001 - 작업장이 식품 제조 외의 용도 시설과 붙어 있다 (minor). 신규 (2026-07-24).

## 조문

    「식품위생법 시행규칙」 별표14 업종별시설기준
      1. 식품제조ㆍ가공업의 시설기준
        가. 작업장
          1) 작업장은 독립된 건물이거나 **식품제조ㆍ가공 외의 용도로 사용되는
             시설과 분리**되어야 한다.
          2) 작업장은 원료처리실ㆍ제조가공실ㆍ포장실 등 식품의 제조ㆍ가공에 필요한
             작업실을 말하며, **각각의 시설은 분리 또는 구획**(칸막이ㆍ커튼 등에
             의하여 구별되는 경우를 말한다)되어야 한다.

'분리'의 정의는 식품 쪽에도 대놓고 적혀 있다.

    「식품 및 축산물 안전관리인증기준」 고시
      "분리(**벽ㆍ층 등에 의하여 별도의 방 또는 공간으로 구별되는 경우**를 말한다)"

## 무엇을 판정하고 무엇을 판정하지 않나

**판정한다.** 작업실이 식품 제조와 무관한 용도의 방(사무실, 주거, 기계실, 주차)과
문으로 바로 이어져 있는 경우. 이건 도면에서 보인다.

**판정하지 않는다.**
  - 2) 의 '분리 **또는 구획**'. 칸막이나 커튼은 도면 벽 레이어에 안 그려진다.
    한쪽만 보고 위반이라 하면 **없는 의무를 만든다.**
  - '독립된 건물'인 경우. 도면 한 장으로는 건물 경계를 모른다.

## 문이 있으면 위반인가. 아니다

HF-001 을 만들 때 "문으로 이어졌으니 별도의 방이 아니다"라고 썼다가 고쳤다.
고시가 분리를 **벽 기준**으로 정의하므로 **문이 달려도 별도의 방은 별도의 방이다.**

그래서 이 규칙도 **위반이라 단정하지 않는다.** severity 를 minor 로 두고
"확인 필요"로 올린다. 조문의 취지(식품 취급 구역을 다른 용도와 섞지 말라)에 걸어
질문을 만드는 것이지, 우리가 법을 판정하는 게 아니다.

## HF-001 과 무엇이 다른가

    HF-001  청정구역 <-> 일반구역        건기식 별표1 나목 3
    FD-001  작업실   <-> 식품 외 용도 시설  식품위생법 별표14 가목 1

건기식은 '청정, 일반' 두 구역 체계이고, 식품은 '작업장 안, 밖' 구분이다.
표현이 비슷하다고 같은 규칙을 돌리면 안 된다. 근거 조문이 다르면 다른 규칙이다.
"""
from __future__ import annotations

from ._model import AdjPair, RoomView

# 작업실. 별표14 가목 2) 가 예시한 것 + 도면에 흔한 표기
WORKROOM_WORDS = (
    "원료처리", "제조가공", "제조실", "가공실", "포장실", "내포장", "충전", "충진",
    "배합", "혼합", "살균", "멸균", "성형", "건조", "선별", "세척실", "탈피",
    "숙성", "발효", "냉각", "계량", "칭량", "작업실", "작업장",
)

# 식품 제조ㆍ가공 **외**의 용도. 여기와 직결되면 조문 취지에 어긋난다.
NON_FOOD_WORDS = (
    "사무", "office", "숙직", "기숙", "주거", "주택", "식당", "휴게", "매점",
    "기계실", "전기실", "보일러", "발전기", "주차", "차고", "정비",
    "쓰레기", "폐기물", "오물", "세탁", "창고",   # 창고는 원부자재 창고면 작업장이다(아래 참고)
)

# 원부자재 창고는 식품 취급 시설이다. '창고'만 보고 외부 용도로 몰면 거짓 위반이 된다.
FOOD_STORE_WORDS = ("원료창고", "자재창고", "제품창고", "완제품", "냉장", "냉동",
                    "보관실", "원부자재")

# 통로. 어느 쪽도 아니다.
NEUTRAL_WORDS = ("복도", "통로", "홀", "계단", "엘리베이터", "전실", "에어락", "탈의", "갱의")


def _has(name: str | None, words) -> bool:
    if not name:
        return False
    n = name.replace(" ", "").upper()
    return any(w.replace(" ", "").upper() in n for w in words)


def side_of(name: str | None) -> str | None:
    """작업실인가, 식품 제조 외 용도인가. 모르면 None(판정하지 않는다).

    순서가 중요하다. HF-001 에서 '일반복도'가 '복도'로 걸려 판정을 놓친 적이 있다.

      1) 식품 취급 창고를 **먼저** 본다. 안 그러면 '원료창고'가 NON_FOOD 의
         '창고'에 걸려 외부 용도로 몰린다. 거짓 위반이 된다.
      2) 그다음 작업실.
      3) 그다음 식품 외 용도.
      4) 통로는 마지막. 이름에 용도가 안 붙은 순수 통로만 남는다.
    """
    if not name:
        return None
    if _has(name, FOOD_STORE_WORDS):
        return "작업장"
    if _has(name, WORKROOM_WORDS):
        return "작업장"
    if _has(name, NON_FOOD_WORDS):
        return "식품외"
    if _has(name, NEUTRAL_WORDS):
        return None
    return None


def evaluate(adj: list[AdjPair], rooms: list[RoomView], cfg: dict) -> list[dict]:
    view = {r.room_no: r for r in rooms if r.room_no}

    # 문 데이터가 없으면 판정하지 않는다.
    # via_door 가 전부 None 은 '문 정보가 없다'이지 '문이 없다'가 아니다.
    doors = [p for p in adj if p.via_door]
    if not doors:
        return []

    out: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for p in doors:
        a, b = view.get(p.a), view.get(p.b)
        if not a or not b:
            continue
        sa, sb = side_of(a.name), side_of(b.name)
        if sa is None or sb is None or sa == sb:
            continue

        work, other = (a, b) if sa == "작업장" else (b, a)
        key = tuple(sorted((work.room_no, other.room_no)))
        if key in seen:
            continue
        seen.add(key)

        out.append({
            "severity": "minor",
            "rooms": list(key),
            "message": (
                f"작업실이 식품 제조 외의 용도 시설과 문으로 바로 이어져 있다: "
                f"{work.room_no}({work.name}, 작업장) <-> "
                f"{other.room_no}({other.name}, 식품 외 용도). "
                f"문이 있다는 것만으로 분리 위반이라고 단정하지는 않는다 - "
                f"확인이 필요하다는 뜻이다"),
            "evidence": {
                "작업실": {"room": work.room_no, "name": work.name},
                "식품외_용도": {"room": other.room_no, "name": other.name},
                "clause": "식품위생법 시행규칙 별표14 1.가.1)",
                "원문": ("작업장은 독립된 건물이거나 식품제조ㆍ가공 외의 용도로 "
                       "사용되는 시설과 분리되어야 한다"),
                "분리의_정의": ("벽ㆍ층 등에 의하여 별도의 방 또는 공간으로 구별되는 경우 "
                          "(식품 및 축산물 안전관리인증기준 고시)"),
                "판정방법": ("문으로 직결된 짝만 찾는다. **문이 있어도 별도의 방은 "
                         "별도의 방이므로 조문상 분리 위반은 아니다.** 조문 취지에 걸어 "
                         "확인 대상으로 올리는 것이다"),
                "우리가_확인할_수_없는_것": ("'독립된 건물'인지는 도면 한 장으로 모른다. "
                                 "가목 2)의 '구획'(칸막이, 커튼)도 도면에 안 그려진다"),
                "판단": ("보류. 발주처 확인 필요 - 방 용도를 이름으로만 짐작했다. "
                       "특히 '창고'는 원부자재 창고면 작업장에 속한다"),
            },
        })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    from ._model import load_adjacency, load_rooms
    return evaluate(load_adjacency(cur, run_id), load_rooms(cur, run_id), cfg)
