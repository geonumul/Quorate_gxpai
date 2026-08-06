# -*- coding: utf-8 -*-
"""OPN-004 - **청정실 문에 관찰창(Sight Glass)이 없다** (minor). 신규 (2026-07-31).

## 근거 - 발주처 F&DS 가 문장으로 적었다

`F&DS(Clean Room)_20211217.docx` (성현이앤씨 -> 코루제약, 문서번호 FDS-CRF-2109-00)
5.1 Clean Panel 절:

    "Clean Room Door 에는 **내부를 확인할 수 있도록 Sight Glass 를 설치한다.**"
    "**탈의실과 갱의실은 Sight Glass 설치를 제외한다.**"
    "Sight Glass 은 먼지가 누적되지 않도록 턱이 없으며 평평한 구조로 한다."
    "창틀과 Sight Glass 사이에 기밀성을 보장한다."
    "Sight Glass 은 열 전달을 최소화하고 방음 조치를 할 수 있게 기밀성이 보장된
     **이중 유리**를 사용한다."
    "Sight Glass 설치 위치 및 규격은 **사용자와 협의하여 결정한다.**"

**예외가 명시돼 있다는 것이 중요하다.** 탈의실·갱의실은 옷을 갈아입는 곳이라
들여다보이면 안 된다. 규칙이 이 예외를 모르면 그 방들을 전부 위반으로 찍는다.

## 두 번째 근거 - 창호산출서가 코드로 갈라 놓았다

`07.창호산출서.xlsx` 의 패널 문 코드가 관찰창 유무로 나뉜다.

    PD01   1000x2200  `*1D/패널/**시창O**`
    PD01A  1000x2200  `*1D/패널/**시창X**`
    PD01B   900x2200  `*1D/패널/시창X_W:900`
    PD01C   900x2200  `*1D/패널/시창O_W:900`

**같은 크기 문인데 코드가 다르다.** 관찰창이 설계 항목이라는 뜻이다.
문장(F&DS)과 물량(창호산출서) 두 군데에서 나왔다.

## 무엇을 판정하나

    청정 등급이 있는 방의 문 + 관찰창 없음 + 탈의/갱의실이 아님   -> 위반
    탈의실·갱의실 문                                          -> 대상 아님
    `has_sight_glass` 가 None(자료 없음)                      -> **판정 안 함**

`None` 과 `False` 를 섞으면 안 된다. **관찰창 자료가 없는 시설**에서
전 문을 위반으로 찍으면 진짜 위반이 묻힌다. [[silent-failure-patterns]]

## severity 가 minor 인 이유

사람이 갇히거나 오염이 퍼지는 문제가 아니다. 안을 못 보면 문을 열어야 해서
불편하고 오염 위험이 조금 는다. 그리고 **F&DS 는 이 발주처 문서**지 법규가 아니다.
다른 발주처는 다르게 정할 수 있다.

## 하지 않는 것

- **규격을 판정하지 않는다.** F&DS 가 "위치 및 규격은 사용자와 협의" 라고 했다.
  이중 유리·평평한 구조도 도면에서 못 본다
- 탈의·갱의 낱말을 코드에 박지 않는다. 프로파일이 덮어쓸 수 있게 한다 -
  회사마다 이름이 다르다(`탈의실` / `Locker Room` / `Changing Room`)
- 패스박스의 Sight Glass 는 여기서 안 본다. F&DS 가 따로 요구한다
  (`내부를 확인할 수 있도록 Sight Glass 를 Door 양쪽에 설치한다`) - 별도 규칙 감이다
"""
from __future__ import annotations

from ._model import OpeningView, RoomView

# 관찰창을 빼는 방. **F&DS 가 명시한 예외**다.
#   회사마다 이름이 달라 프로파일이 덮어쓸 수 있게 한다
NO_GLASS_WORDS = ("탈의", "갱의", "샤워", "화장실", "락커", "로커",
                  "LOCKER", "CHANGING", "GOWN", "SHOWER", "TOILET", "REST ROOM")
# 문으로 볼 것. 패스박스·마우스홀은 여기서 안 본다
DOOR_KINDS = ("door",)


def _no_glass(name: str | None, words) -> bool:
    n = (name or "").replace(" ", "").upper()
    return any(w.replace(" ", "").upper() in n for w in words)


def evaluate(openings: list[OpeningView], rooms: list[RoomView],
             cfg: dict) -> list[dict]:
    if not cfg.get("enabled"):
        return []
    words = tuple(cfg.get("no_glass_words") or NO_GLASS_WORDS)
    view = {r.room_no: r for r in rooms if r.room_no}
    # 청정 등급이 있는 방만 대상이다. 등급 자료가 없으면 판정하지 않는다
    ranks = cfg.get("grade_rank") or {}
    floor = cfg.get("clean_min_rank")

    out: list[dict] = []
    for o in openings:
        if o.kind not in DOOR_KINDS:
            continue
        # **None 은 '없다'가 아니라 '모른다'다.** 자료가 없는 시설을 위반으로 찍지 않는다
        if o.has_sight_glass is not False:
            continue
        sides = [view.get(o.room_a_no), view.get(o.room_b_no)]
        sides = [s for s in sides if s is not None]
        if not sides:
            continue
        # 한쪽이라도 탈의·갱의면 뺀다. **들여다보이면 안 되는 방이다**
        if any(_no_glass(s.name, words) for s in sides):
            continue
        # 청정구역 문만 본다. 등급을 모르면 판정하지 않는다
        gs = [ranks.get(s.grade) for s in sides if s.grade]
        if not gs or all(g is None for g in gs):
            continue
        if floor is not None and max(g for g in gs if g is not None) < floor:
            continue
        out.append({
            "severity": "minor",
            "rooms": [n for n in (o.room_a_no, o.room_b_no) if n],
            "message": (
                f"청정실 문에 관찰창이 없다: {o.room_a_no}-{o.room_b_no}"
                f"({'-'.join(s.name or '?' for s in sides)})"),
            "evidence": {
                "opening": o.raw_label, "kind": o.kind,
                "rooms": [o.room_a_no, o.room_b_no],
                "grades": [s.grade for s in sides],
                "근거": ("발주처 F&DS(Clean Room) 5.1: "
                       "'Clean Room Door 에는 내부를 확인할 수 있도록 "
                       "Sight Glass 를 설치한다. **탈의실과 갱의실은 제외한다.**' "
                       "창호산출서가 `시창O`/`시창X` 로 코드를 갈라 놓은 것도 같은 근거"),
                "제외": f"탈의·갱의 계열 낱말: {', '.join(words[:6])} …",
                "규격": ("판정하지 않는다 - F&DS 가 '위치 및 규격은 사용자와 협의' "
                       "라고 했다. 이중 유리·평평한 구조도 도면에서 못 본다"),
                "판단": ("보류. **이 발주처 문서지 법규가 아니다.** "
                       "다른 발주처는 다르게 정할 수 있다"),
            },
        })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    from ._model import load_openings, load_rooms

    cfg = rule.get("config", {}) or {}
    return evaluate(load_openings(cur, run_id), load_rooms(cur, run_id), cfg)
