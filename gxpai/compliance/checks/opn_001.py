"""OPN-001 - **패스박스, 패스스루에 인터락이 없다** (major). 신규 (2026-07-30).

## 근거가 넷이다

우리는 인터락을 **방**에만 걸었다(`ADJ-005`, `room.interlock_count`).
그런데 도면 범례 넷이 전부 같은 말을 한다 - **패스박스에도 필수**다.

    1116 CD-C6-1F-009 / 1010 3F-009 도어인터락 설치위치도 (영문 원문)
        "Both airlock doors should not be opened simultaneously."
        "**Interlock device should be necessarily installed in pass box.**"
        "A visual and/or audible warning system should be operated to prevent
         the opening of more than one door at a time."

    1068 A07  "Pass Box & Pass Through는 Interlock Device 설치 필수"
    1089 A07  "모든 Pass Box & Pass Through는 Interlock Device 설치 필수"

조문 쪽 근거는 고시 별표1 제4호 파목(연동장치)이다. 다만 조문은 '에어락'을 말하고
'패스박스'를 따로 적지 않는다. **도면 넷이 패스박스를 에어락으로 취급한다.**
그래서 clause 에 조문과 도면을 같이 적는다.

## 판정 불가를 위반으로 만들지 않는다

`has_interlock` 은 세 값이다.

    True   인터락이 있다              -> 통과
    False  인터락 도면에 없다고 적혔다  -> 위반
    None   **인터락 도면 자체가 없다**  -> 판정하지 않는다

셋째를 둘째로 취급하면 인터락 도면을 안 받은 시설에서 패스박스 개수만큼
거짓 위반이 쏟아진다. `ADJ-005` 가 같은 이유로 `interlock_count=None` 을 건너뛴다.

## 경보 방식

같은 주기가 `visual and/or audible` 이라 한다. **둘 중 하나면 된다.**
`alarm_kind` 가 있는데 `none` 이면 확인 요청(minor)으로 내린다.
없으면(`None`) 아무 말도 하지 않는다 - 그건 우리가 못 읽은 것이다.
"""
from __future__ import annotations

from ._model import OpeningView, load_openings

# 인터락이 필수인 개구부. 마우스홀과 장비반입 판넬은 **대상이 아니다** -
#   컨베이어 구멍과 벽 판넬에는 문이 둘 있지 않다.
INTERLOCK_REQUIRED = ("pass_box", "pass_through")


def evaluate(openings: list[OpeningView], cfg: dict) -> list[dict]:
    kinds = tuple(cfg.get("kinds") or INTERLOCK_REQUIRED)
    out: list[dict] = []
    for o in openings:
        if o.kind not in kinds:
            continue
        where = " ↔ ".join(x for x in (o.room_a_no, o.room_b_no) if x) or "(위치 미상)"
        if o.has_interlock is False:
            out.append({
                "severity": "major",
                "rooms": [x for x in (o.room_a_no, o.room_b_no) if x],
                "message": (f"패스박스 인터락 없음: {where} 의 {o.kind}"
                            f"{f'({o.raw_label})' if o.raw_label else ''} 에 "
                            f"연동장치가 없다"),
                "evidence": {
                    "kind": o.kind, "label": o.raw_label,
                    "room_a": o.room_a_no, "room_b": o.room_b_no,
                    "근거": ("도면범례 1116·1010 'Interlock device should be "
                           "necessarily installed in pass box' / "
                           "1068·1089 '모든 Pass Box & Pass Through는 "
                           "Interlock Device 설치 필수'"),
                    "clause": ("식약처고시 제2024-87호 별표1 제4호 파목(연동장치). "
                               "다만 조문은 '에어락'을 말하고 패스박스를 따로 적지 않는다 - "
                               "도면 4건이 패스박스를 에어락으로 취급한다"),
                },
            })
            continue
        if o.has_interlock is None:
            continue                      # 인터락 도면이 없다 -> 판정하지 않는다
        # 인터락은 있는데 경보가 없다고 적힌 경우
        if o.alarm_kind is not None and str(o.alarm_kind).lower() in ("none", ""):
            out.append({
                "severity": "minor",
                "rooms": [x for x in (o.room_a_no, o.room_b_no) if x],
                "message": (f"인터락 경보 미표기(확인 필요): {where} 의 {o.kind} 에 "
                            f"시각 또는 청각 경보가 표기되지 않았다"),
                "evidence": {
                    "kind": o.kind, "alarm_kind": o.alarm_kind,
                    "근거": ("도면범례 1116·1010 'A visual and/or audible warning "
                           "system should be operated to prevent the opening of "
                           "more than one door at a time'"),
                    "판단": "보류. 둘 중 하나만 있으면 된다. 도면 표기 누락일 수 있음",
                },
            })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    return evaluate(load_openings(cur, run_id), cfg)
