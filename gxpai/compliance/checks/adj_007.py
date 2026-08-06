"""ADJ-007 - **Grade D 구역과 NC 구역이 완충 없이 맞닿는다** (major). 신규 (2026-07-30).

## 도면이 CNC 의 역할을 알려준다

`6. 내용고형제_건축도면.pdf` p26 청정도 범례 (회전 버그를 고치고 나서야 읽었다)

    Grade "E"  CNC Area / 작업소(구조조건: Pre-Filter 이상, 온도관리, 환기, 갱의, 수세,
                                       원자재의 외부청소반입)
               **NC구역과 접한 Grade D구역의 완충구역**
    Grade "F"  CNC Area / 보관소(구조조건: 위와 같음 + Pest Control)
               **NC구역과 접한 Grade D구역의 완충구역**

그동안 우리는 `CNC(Grade E)` `CNC(Grade F)` 를 "작업소냐 보관소냐"의 구분으로만 알았다.
도면은 **역할**을 적어 뒀다. E/F 는 D 와 NC 사이의 **완충구역**이다.

-> 따라서 **Grade D 와 NC 가 직접 맞닿으면 완충구역이 빠진 것**이다.

## ADJ-001 과 무엇이 다른가

`ADJ-001` 은 등급 서열의 **점프 폭**을 본다(`max_jump`). rank 가
`{D: 2, CNC: 1, NC: 0}` 이면 D↔NC 는 점프 2 라 ADJ-001 도 잡는다.

그런데 **ADJ-001 은 무균(별표1) 한정**이다(`applies_to: [sterile]`).
별표1 3.3-라는 "가급적"이라 의무가 아니고, 등급 체계(A/B/C/D)가 별표1 것이기 때문이다.
반면 이 규칙의 근거는 **비무균 내용고형제 건축도면**이다. 제형 게이트가 다르다.

그리고 ADJ-001 은 전실을 경유하면 예외로 둔다. 여기서 요구하는 것은 전실이 아니라
**등급이 부여된 완충 구역(CNC)** 이다. 전실이 있어도 그 전실이 NC 면 완충이 아니다.

## 하지 않는 것

- **등급을 모르면 판정하지 않는다.** NULL 을 NC 로 보지 않는다.
- 완충 낱말을 코드에 박지 않는다. `buffer_grades` 를 프로파일이 준다 -
  CNC 문자 대응이 프로젝트마다 다르다(580 은 E~H 4종, 1116 은 E/F 2종, 1089 는 이름 직접).
- 위반이 아니라 **확인 요청(minor)** 으로 낼 수도 있게 severity 를 설정으로 받는다.
  근거가 조문이 아니라 한 설계사의 도면 범례 하나이기 때문이다.
"""
from __future__ import annotations

from ._model import AdjPair, RoomView, load_adjacency, load_rooms
from ._regime import is_airlock


def evaluate(adj: list[AdjPair], rooms: list[RoomView], cfg: dict) -> list[dict]:
    """완충 없이 맞닿은 (청정 구역, 비관리 구역) 쌍을 반환."""
    clean = set(cfg.get("clean_grades") or ())      # 예: ["D"]
    outside = set(cfg.get("outside_grades") or ())  # 예: ["NC"]
    if not clean or not outside:
        return []                                   # 어느 등급이 무엇인지 모른다
    sev = cfg.get("severity", "major")

    view = {r.room_no: r for r in rooms if r.room_no}
    out: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for p in adj:
        a, b = p.a, p.b
        if a not in view or b not in view:
            continue
        key = tuple(sorted((a, b)))
        if key in seen:
            continue
        ra, rb = view[a], view[b]
        if not ra.grade or not rb.grade:
            continue                                # 등급을 모른다 -> 판정하지 않는다
        pair = {ra.grade, rb.grade}
        if not (pair & clean and pair & outside):
            continue
        seen.add(key)
        # 한쪽이 에어락이면 완충으로 볼 여지가 있다. 다만 **그 에어락의 등급이
        #   비관리 구역이면 완충이 아니다** - 여기 오는 쌍은 이미 그런 경우다.
        #   그래서 에어락 여부는 근거에만 적고 판정을 바꾸지 않는다.
        hint = [n for n in (a, b) if is_airlock(view[n].name)]
        out.append({
            "severity": sev,
            "rooms": [a, b],
            "message": (
                f"완충구역 없음: {a}({ra.name or ''}, {ra.grade}) ↔ "
                f"{b}({rb.name or ''}, {rb.grade}) 가 직접 맞닿는다. "
                f"CNC 완충구역을 두어야 한다"),
            "evidence": {
                "room_a": a, "grade_a": ra.grade,
                "room_b": b, "grade_b": rb.grade,
                "에어락_표기": hint or "없음",
                "근거": ("도면범례 '6. 내용고형제_건축도면' 청정도 표 - "
                       "Grade E(작업소) / Grade F(보관소) 둘 다 "
                       "'NC구역과 접한 Grade D구역의 **완충구역**' 이라고 정의한다"),
                "판단": ("보류. 근거가 조문이 아니라 한 설계사의 도면 범례다. "
                       "발주처가 완충구역을 요구하는지 확인 필요"),
            },
        })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    return evaluate(load_adjacency(cur, run_id), load_rooms(cur, run_id), cfg)
