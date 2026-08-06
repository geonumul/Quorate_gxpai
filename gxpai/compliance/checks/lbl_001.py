# -*- coding: utf-8 -*-
"""LBL-001 - 방번호-이름 라벨 불일치 (평면도 vs 차압도).

같은 방번호인데 평면도 이름과 차압도 이름이 다르면 위반. 정규화(공백/괄호/N/하이픈 제거)
후 비교하여 표기 차이만 있는 경우는 제외 (v0.1 로직 승계).

구조: evaluate() 는 순수 함수(DB 무관, 합성 시험 대상), run() 은 얇은 DB 어댑터.
"""
from __future__ import annotations

import re

from ._model import RoomView, load_rooms

# `[\s()N\-]` 이었다 - **문자열 어디의 대문자 N 이든 지웠다.**
#   `(N)` 접두어(신설 표시)를 지우려던 것인데:
#     평면도 `GRANULATION` vs 차압도 `Granulation`
#       → `GRAULATIO` vs `Granulation` → **이름 불일치 거짓 위반**
#     `N실` vs `실` → 같다고 판정 → **놓침**
#   소문자 `n` 은 안 지우고, 대소문자 폴딩도 안 했다.
#   → `(N)`, `（N）` **접두어만** 지우고, 나머지는 공백, 괄호, 하이픈만 정리한 뒤 대문자로 통일.
# `(N)` = 신설 표시. **앞이든 뒤든** 붙는다(`(N)제조실`, `제 조 실(N)`).
# **괄호로 감싼 N 만** 지운다 - 맨 N(`N동`)은 이름의 일부다.
_MARKER = re.compile(r"[（(]\s*[NnＮ]\s*[）)]")
_NORM = re.compile(r"[\s()（）\-_]")

# 도면 단계 표기. 방 이름이 아니다.
#
# 평면도(TXT 레이어)는 증축 도면이라 방마다 '(기존)' 또는 '(증축)' 을 달아 뒀다.
# 차압도는 안 단다. 그대로 비교하면 **전부 이름 불일치**가 된다.
#
# DB 에는 남긴다. 기존동과 증축동이 같은 방번호를 쓰고 있어서(3102, 3104) 구분에 필요하다.
# 여기서는 **비교할 때만** 떼어낸다.
_PHASE = re.compile(r"[（(]\s*(기존|증축)\s*[）)]")

# 천장고. 추출기가 이미 떼어내지만, 옛 run 의 데이터에도 대비한다.
_CEIL = re.compile(r"[（(]?\s*\d+(?:\.\d+)?\s*[mM]\s*[）)]?\s*$")


def _norm(s: str | None) -> str:
    """이름 비교용 정규형.

    떼어내는 것: `(N)` 신설 표기, `(기존)`/`(증축)` 도면 단계, 끝의 천장고,
                공백, 괄호, 하이픈. 그리고 대문자로 통일한다.

    떼어내지 **않는** 것: `(남)`, `(여)`, `(예비실)`.
        이건 진짜 이름의 일부다. '샤워실(남)A' 와 '샤워실(여)A' 는 다른 방이다.

    ★부기를 안 떼면 LBL-001 이 **103건 폭발한다.** 전부 거짓 위반이다.
      평면도 '(N)타정4실 (예비실) (4.5m)' vs 차압도 '(N)타정4실' 같은 식이다.
    """
    if not s:
        return ""
    t = _MARKER.sub("", s.strip())
    t = _PHASE.sub("", t)
    t = _CEIL.sub("", t)
    return _NORM.sub("", t).upper()



def evaluate(rooms: list[RoomView]) -> list[dict]:
    """평면도 이름과 차압도 이름이 정규화 후에도 다른 방을 위반으로 반환."""
    out = []
    for r in rooms:
        if not r.room_no or r.name is None or r.pressure_name is None:
            continue
        if _norm(r.name) != _norm(r.pressure_name):
            out.append({
                "severity": "minor",
                "rooms": [r.room_no],
                "message": f"방번호 {r.room_no}: 평면도 '{r.name}' vs 차압도 '{r.pressure_name}' 이름 불일치",
                "evidence": {"floorplan": r.name, "pressure_plan": r.pressure_name},
            })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    return evaluate(load_rooms(cur, run_id))
