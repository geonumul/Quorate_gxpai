"""OPN-003 - **마우스홀(컨베이어 개구부) 차압** (minor). 신규 (2026-07-30).

## 마우스홀은 문도 방도 아니다

컨베이어가 벽을 통과하는 구멍이다. 범례에 따로 그려져 있다.

    Mouse Hole
      Process Room  ->  Process Room
    주기: "Mouse Hole 사이즈는 장비(Conveyor) 사이즈 및 이송하는 반제품 규격에
           적합하게 **정압을 고려하여** 설계한다."   (1077 / 994 / 879 문구 동일)

## 요구 차압이 **프로젝트마다 다르다**

우리가 읽은 세 도면이 서로 다르다.

    1077 의료기기 제조소     ΔP (10~15 Pa)
    994 내용고형제·주사제     **0Pa** (동압)
    879 내용액제동           15Pa -> 0Pa,  ΔP (9~21 Pa)

**그래서 기본값을 두지 않는다.** 프로파일이 범위를 줄 때만 판정한다.
없으면 0건이고, 그 0건은 "위반 없음"이 아니라 **"기준을 못 받았다"** 다.

`criteria-are-per-project` - 기준값은 매번 발주처가 준다. 994 처럼 **0Pa 이 정답인
프로젝트**가 있으므로, 우리가 임의로 `10~15` 를 넣으면 그 시설 전체가 거짓 위반이 된다.

## 무엇을 보나

    개구부 종류가 mouse_hole 이고 `delta_pa` 가 있다  -> 범위 검사
    `delta_pa` 가 None                              -> 판정하지 않는다
    프로파일에 범위가 없다                            -> 판정하지 않는다

`0Pa 허용` 을 따로 받는다(`allow_equal_pressure`). 994 가 그렇게 그린다.
그 경우 0 은 범위 밖이어도 통과다.
"""
from __future__ import annotations

from ._model import OpeningView, load_openings

KIND = "mouse_hole"


def evaluate(openings: list[OpeningView], cfg: dict) -> list[dict]:
    rng = cfg.get("delta_pa")           # 예: [10, 15]
    if not rng or len(rng) != 2:
        return []                       # 기준을 못 받았다 -> 판정하지 않는다
    lo, hi = float(rng[0]), float(rng[1])
    allow_zero = bool(cfg.get("allow_equal_pressure"))

    out: list[dict] = []
    for o in openings:
        if o.kind != KIND or o.delta_pa is None:
            continue
        d = abs(float(o.delta_pa))
        if lo <= d <= hi:
            continue
        if allow_zero and d == 0:
            continue                    # 994 는 마우스홀을 동압으로 그린다
        out.append({
            "severity": cfg.get("severity", "minor"),
            "rooms": [x for x in (o.room_a_no, o.room_b_no) if x],
            "message": (f"마우스홀 차압 범위 밖(확인 필요): Δ{d:g}Pa 인데 "
                        f"기준은 {lo:g}~{hi:g}Pa 다"),
            "evidence": {
                "kind": o.kind, "delta_pa": o.delta_pa,
                "기준": f"{lo:g}~{hi:g}",
                "동압_허용": allow_zero,
                "room_a": o.room_a_no, "room_b": o.room_b_no,
                "raw_label": o.raw_label,
                "근거": ("도면범례 마우스홀 항 - 'Mouse Hole 사이즈는 장비(Conveyor) "
                       "사이즈 및 이송하는 반제품 규격에 적합하게 정압을 고려하여 "
                       "설계한다'(1077·994·879 문구 동일). **요구 차압은 프로젝트마다 "
                       "다르다** - 1077 은 10~15Pa, 994 는 0Pa(동압), "
                       "879 는 9~21Pa"),
                "판단": ("보류. 이 기준은 발주처 프로파일에서 온 값이다. "
                       "우리가 정한 값이 아니다"),
            },
        })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    return evaluate(load_openings(cur, run_id), cfg)
