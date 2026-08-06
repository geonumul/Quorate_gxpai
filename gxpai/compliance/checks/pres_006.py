"""PRES-006 - 방 용도가 요구하는 **압력 부호**. 신규 구현 (2026-07-30).

## 어디서 왔나

개념설계 실간차압도의 `실간차압 설정기준` 주기에 적혀 있다. 세 프로젝트가 같은 말을 한다.

    979 병원 첨단세포치료제 차압표시도 (2023-03-10)
      "세척실과 같이 용수 다량 사용 작업실, 분진 발생 위험이 높은
       작업실 : 10~15 Pascal(**작업실을 음압으로 설정**)"

    1068 병원 첨단바이오의약품 실간차압도 (2024-03-11)
    1089 혁신항암치료연구센터 실간차압도 (2024-06-21)
      같은 취지의 음압 지정

    1077 의료기기 제조소 실간차압도 (2024-07-05)
      "**기구보관실 : 원칙적으로 동압 또는 기구보관실이 양압**"

## 무엇을 보나

**절대 압력이 아니라 이웃과의 부호**를 본다. 세척실이 20Pa 이어도, 옆 복도가 32.5Pa 이면
음압이다. 979 도면이 실제로 그렇게 그려져 있다(0Pa 이 아니라 **상대적으로 낮은 값**).

    negative : 이 방이 이웃보다 낮아야 한다   (세척실, 분진 발생실)
    non_neg  : 이 방이 이웃보다 낮으면 안 된다 (기구보관실)

## 왜 _regime.py 로 안 하나

`_regime.CONTAIN`(봉쇄)은 이미 "분진 공정실은 저압"을 담고 있다. 그런데 **용수**는
거기 없다. 세척실은 분진이 아니라 습기, 미생물 때문에 음압이다. 그리고 `기구보관실` 은
`NEUTRAL_WORDS` 의 `보관` 에 걸려 **압력 관리 대상에서 아예 빠진다.**
도면은 그 방에 명시적으로 기준을 준다. 그래서 별도 규칙이 필요하다.

## 하지 않는 것

- **이웃 압력을 모르면 판정하지 않는다.** 0 으로 채우지 않는다.
- 낱말 목록은 프로파일로 덮어쓸 수 있다. 회사마다 이름이 다르다
  (`세척실` `세정실` `기구세척실` `Washing Room`).
- 이 규칙이 내는 것은 **위반이 아니라 확인 요청(minor)** 이다. 도면 주기가
  "원칙적으로"라고 말한다. 예외를 설계자가 정당화할 수 있다.
"""
from __future__ import annotations

from ._model import AdjPair, RoomView, load_adjacency, load_rooms
from ._regime import head_form, is_airlock

# 용수를 많이 쓰는 방 -> 음압. 979 주기가 "세척실과 같이" 라고 예시를 든다.
#
#   `수세실` `탈의실` 은 **일부러 뺐다.** 손을 씻는 방이지 용수를 다량 쓰는 방이 아니다.
#   1077 평면에 `수세실(남)/(여)` 이 갱의 체인 안에 있는데 음압으로 그려져 있지 않다.
#   필요한 시설은 프로파일 `negative_words` 로 켤 수 있다.
#
#   **머리말로 비교하므로 `실` 까지 붙여 적는다.** `세척` 만 넣으면 `세척실` 이 안 걸린다
#   (head_form 은 숫자와 괄호만 털지 `실` 은 남긴다). 한 번 이걸로 0건이 나왔다.
#   접미로 비교하니 `기구세척실` `종합포장 세척실` 도 함께 걸린다.
WATER_WORDS = ("세척실", "세정실", "세미실", "WASHING ROOM", "WASH ROOM")

# 음압이면 안 되는 방 -> 동압 또는 양압. 1077 주기.
POSITIVE_WORDS = ("기구보관실", "기구 보관실", "청소도구 보관실", "기구실")

NEGATIVE = "negative"
NON_NEGATIVE = "non_negative"


def required_sign(name: str | None, cfg: dict | None = None) -> str | None:
    """이 방 이름이 요구하는 압력 부호. 모르면 None.

    프로파일로 낱말을 넓힐 수 있다:

        pres_006:
          negative_words: [습식과립, 코팅액조제]
          non_negative_words: [멸균기구보관실]
    """
    cfg = cfg or {}
    h = head_form(name)
    if not h:
        return None
    # 전실, 에어락은 이 규칙 대상이 아니다. 에어락 유형은 _airlock 이 따로 본다.
    if is_airlock(name):
        return None

    neg = tuple(WATER_WORDS) + tuple(cfg.get("negative_words") or ())
    pos = tuple(POSITIVE_WORDS) + tuple(cfg.get("non_negative_words") or ())

    # 양압 쪽을 **먼저** 본다. `기구세척실` 은 세척실이지 기구보관실이 아니므로
    #   낱말만 보면 둘 다 걸린다. 그런데 머리말이 `세척실` 이라 음압이 맞다.
    #   -> 머리말로 끝나는 쪽을 이긴 것으로 친다.
    for w in pos:
        if h.endswith(w.replace(" ", "").upper()):
            return NON_NEGATIVE
    for w in neg:
        if h.endswith(w.replace(" ", "").upper()):
            return NEGATIVE
    return None


def evaluate(adj: list[AdjPair], rooms: list[RoomView],
             cfg: dict) -> list[dict]:
    """이웃과의 압력 부호가 방 용도와 어긋나는 곳을 확인 요청으로 반환."""
    view = {r.room_no: r for r in rooms if r.room_no}
    nbr: dict[str, set[str]] = {}
    for p in adj:
        if p.a in view and p.b in view:
            nbr.setdefault(p.a, set()).add(p.b)
            nbr.setdefault(p.b, set()).add(p.a)

    out: list[dict] = []
    for no, r in view.items():
        want = required_sign(r.name, cfg)
        if want is None or r.pressure_pa is None:
            continue
        # 압력을 아는 이웃만 본다. 하나도 없으면 **판정하지 않는다.**
        pals = [(n, view[n]) for n in sorted(nbr.get(no, ()))
                if view[n].pressure_pa is not None]
        if not pals:
            continue

        highest = max(p.pressure_pa for _, p in pals)
        lowest = min(p.pressure_pa for _, p in pals)

        if want == NEGATIVE and r.pressure_pa >= highest:
            out.append({
                "severity": "minor",
                "rooms": [no],
                "message": (
                    f"음압이어야 할 방이 음압이 아니다(확인 필요): "
                    f"{no} {r.name or ''} {r.pressure_pa:g}Pa 인데 "
                    f"인접실 최고가 {highest:g}Pa 다"),
                "evidence": {
                    "room": no, "name": r.name, "pa": r.pressure_pa,
                    "인접_최고_pa": highest,
                    "인접": [n for n, _ in pals],
                    "근거": ("도면범례 979 병원 첨단세포치료제 차압표시도 "
                             "'세척실과 같이 용수 다량 사용 작업실, 분진 발생 위험이 "
                             "높은 작업실 : 작업실을 음압으로 설정'"),
                    "판단": "보류. '원칙적으로'라 예외가 있을 수 있음. 발주처 확인 필요",
                },
            })
        elif want == NON_NEGATIVE and r.pressure_pa < lowest:
            out.append({
                "severity": "minor",
                "rooms": [no],
                "message": (
                    f"음압이면 안 되는 방이 음압이다(확인 필요): "
                    f"{no} {r.name or ''} {r.pressure_pa:g}Pa 인데 "
                    f"인접실 최저가 {lowest:g}Pa 다"),
                "evidence": {
                    "room": no, "name": r.name, "pa": r.pressure_pa,
                    "인접_최저_pa": lowest,
                    "인접": [n for n, _ in pals],
                    "근거": ("도면범례 1077 의료기기 제조소 실간차압도 "
                             "'기구보관실 : 원칙적으로 동압 또는 기구보관실이 양압'"),
                    "판단": "보류. 발주처 확인 필요",
                },
            })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    return evaluate(load_adjacency(cur, run_id), load_rooms(cur, run_id), cfg)
