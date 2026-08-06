"""OPN-002 - **패스박스 등급이 인접 청정실 중 상위와 다르다** (major). 신규 (2026-07-30).

## 근거 넷이 같은 말을 한다

    1068 A02 청정도구분도  "Pass Box(P/B)의 설계는 **인접한 청정실의 높은 청정도 등급**을 따른다"
                          "해당 청정도의 설계는 높은 청정도 등급을 따른다"
    580 의료기기 청정도 범례 "전실(Air Lock or Anteroom)로써 At Rest 의 상위 청정도 등급을 따름"
    고시 별표1 제4호 타목    "에어락 최종단계는 비작업시 인접 청정실과 동일 등급"
    새GMP QnA 문16         "전실 및 패스박스는 **청정도가 높은 지역의 청정도**로 관리"

전실 규칙(`_airlock.grade_of_anteroom`)과 **같은 규칙**이다. 대상만 다르다.
그래서 그 함수를 그대로 쓴다. 규칙이 둘로 갈라져 서로 다른 방향으로 흐르면 안 된다.

## HEPA 도 같이 본다

    1068 A02  "청정구역(Grade B, C & D)에 설치되는 Pass Box에는
               **HEPA Filter 설치 및 환기횟수를 보증**하여야 함"

환기횟수는 우리가 패스박스 부피와 급기를 모르므로 판정하지 않는다.
HEPA 는 도면에 `P/B HEPA` 로 적히므로 볼 수 있다.

## 판정 불가

- 개구부에 등급이 안 적혀 있으면(`grade=None`) 판정하지 않는다.
  **인접 상위로 채워 넣지 않는다** - 그러면 항상 통과가 된다.
- 인접 방 등급을 하나도 모르면 판정하지 않는다.
- `grade_rank` 는 프로파일이 준다. 전역 사전을 쓰지 않는다
  (CNC 문자 대응이 프로젝트마다 다르다: 580 F=시험실, 1116 F=보관소).
"""
from __future__ import annotations

from ._airlock import grade_of_anteroom
from ._model import OpeningView, RoomView, load_openings, load_rooms

PASS_KINDS = ("pass_box", "pass_through")


def evaluate(openings: list[OpeningView], rooms: list[RoomView],
             cfg: dict) -> list[dict]:
    rank = cfg.get("grade_rank") or {}
    if not rank:
        return []                         # 서열을 모르면 판정하지 않는다
    kinds = tuple(cfg.get("kinds") or PASS_KINDS)
    # HEPA 를 요구하는 등급들. 1068 은 B, C, D 라 한다.
    hepa_grades = set(cfg.get("hepa_required_grades") or ())

    view = {r.room_no: r for r in rooms if r.room_no}
    out: list[dict] = []
    for o in openings:
        if o.kind not in kinds:
            continue
        nbr = [view[n].grade for n in (o.room_a_no, o.room_b_no)
               if n and n in view]
        want = grade_of_anteroom(nbr, rank)
        if want is None:
            continue                      # 이웃 등급을 모른다
        where = " ↔ ".join(x for x in (o.room_a_no, o.room_b_no) if x) or "(위치 미상)"

        if o.grade and o.grade != want:
            out.append({
                "severity": "major",
                "rooms": [x for x in (o.room_a_no, o.room_b_no) if x],
                "message": (f"패스박스 등급 불일치: {where} 의 {o.kind} 는 "
                            f"{o.grade} 인데, 인접 청정실 중 상위는 {want} 다"),
                "evidence": {
                    "kind": o.kind, "label": o.raw_label,
                    "opening_grade": o.grade, "required_grade": want,
                    "인접_등급": nbr,
                    "근거": ("도면범례 1068 청정도구분도 'Pass Box(P/B)의 설계는 "
                           "인접한 청정실의 높은 청정도 등급을 따른다' / "
                           "새GMP QnA 문16 / 고시 별표1 제4호 타목 / 580 범례"),
                },
            })

        # HEPA - 등급을 아는데 필터가 없다고 적혔을 때만 본다
        if hepa_grades and want in hepa_grades and o.has_hepa is False:
            out.append({
                "severity": "major",
                "rooms": [x for x in (o.room_a_no, o.room_b_no) if x],
                "message": (f"패스박스 HEPA 없음: {where} 의 {o.kind} 는 "
                            f"{want} 구역인데 HEPA 필터가 없다"),
                "evidence": {
                    "kind": o.kind, "required_grade": want,
                    "근거": ("도면범례 1068 청정도구분도 '청정구역(Grade B, C & D)에 "
                           "설치되는 Pass Box에는 HEPA Filter 설치 및 "
                           "환기횟수를 보증하여야 함'"),
                    "환기횟수": ("같은 문장이 환기횟수 보증도 요구한다. 우리는 패스박스 "
                              "부피와 급기를 모르므로 **판정하지 않는다**"),
                },
            })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    return evaluate(load_openings(cur, run_id), load_rooms(cur, run_id), cfg)
