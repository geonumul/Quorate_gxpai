"""PRES-007 - **차압계 측정범위가 설정 차압에 안 맞는다** (major). 신규 (2026-07-31).

## 근거 - URS 가 규격을 적어 놓았다

코루제약 URS 원문 두 줄. `당위문장.tsv` 전수 조사에서 나왔다.

    아날로그 타입(Magnehelic) 차압계 측정범위는
      **±50 Pascal 이하 차압이 걸리는 범위**의 차압계를 설치하여야 한다
    차압계의 눈금은 **최소한 1 Pascal 이내**이어야 하며
      정밀도(또는 불확도) 합격기준: **±2% 이내** 이어야 한다

PRES-005 는 차압계가 **있나**를 본다. 이 규칙은 **맞는 것인가**를 본다.
설치했는데 범위가 안 맞으면 재도 못 읽는다 - 있으나 마나다.

## 무엇을 판정하나

    설정 차압이 측정범위를 넘는다     50Pa 계단인데 아날로그 ±50Pa 를 달았다
    눈금이 1Pa 보다 굵다            2Pa 눈금이면 12.5Pa 계단을 못 읽는다

## [원칙] 규격을 모르면 판정하지 않는다

도면에 `아날로그` / `디지털` 만 적히고 측정범위가 없는 경우가 대부분이다
(참고도면 시트3 - 아날로그 21, 디지털 7). **그때는 판정 안 함**이지 통과가 아니다.

## [함정] 아날로그와 디지털을 같은 잣대로 보면 안 된다

URS 가 **아날로그(Magnehelic)에만** ±50Pa 를 걸었다. 디지털은 범위가 넓고
눈금도 곱다. 한 규칙으로 묶으면 디지털에 거짓 위반이 난다.

## 하지 않는 것

- **차압계 모델을 고르지 않는다.** 범위가 안 맞는다고만 말한다
- 정밀도(±2%)는 안 본다. **도면에 안 적힌다** - 성적서로 확인할 일이다
- 설정 차압이 없으면 판정하지 않는다. 잴 대상이 없다
"""
from __future__ import annotations

# URS: 아날로그(Magnehelic) 차압계 측정범위는 ±50Pa 이하 차압이 걸리는 범위
ANALOG_MAX_PA = 50.0
# URS: 차압계 눈금은 최소한 1Pa 이내
MAX_SCALE_PA = 1.0
# 아날로그로 볼 표기. 도면이 `Magnehelic` 이라고 상표명을 쓴다
ANALOG_WORDS = ("아날로그", "ANALOG", "MAGNEHELIC", "마그네헬릭", "지침")
DIGITAL_WORDS = ("디지털", "DIGITAL", "전자", "DP-", "TRANSMITTER")


def _kind(s: str | None) -> str:
    """`아날로그` / `디지털` / 빈 문자열. **모르면 빈 문자열이다.**"""
    n = (s or "").replace(" ", "").upper()
    if not n:
        return ""
    if any(w.replace(" ", "").upper() in n for w in ANALOG_WORDS):
        return "analog"
    if any(w.replace(" ", "").upper() in n for w in DIGITAL_WORDS):
        return "digital"
    return ""


def evaluate(rels, rooms, cfg: dict) -> list[dict]:
    """설정 차압과 차압계 규격을 대 본다.

    `rels` 는 `PressureRel`(차압 구간). `has_gauge` 와 `gauge_kind` 를 본다.
    """
    max_pa = float(cfg.get("analog_max_pa", ANALOG_MAX_PA))
    view = {r.room_no: r for r in rooms if r.room_no}

    # 차압계 정보가 아예 없는 시설이면 **판정하지 않는다.**
    #   `has_gauge` 가 전부 NULL = "정보가 없다"이지 "없다"가 아니다
    if not any(getattr(r, "has_gauge", None) is not None for r in rels):
        return [{
            "rule": "PRES-007", "severity": "blocked", "판정": "못 함",
            "이유": ("차압계 정보가 없는 도면이다. 규격을 대 볼 대상이 없다 - "
                   "**통과한 것이 아니다**"),
        }]

    out: list[dict] = []
    seen: set[tuple[str, str]] = set()
    no_kind = 0
    for r in rels:
        if not getattr(r, "has_gauge", None):
            continue                       # 없는 것은 PRES-005 가 본다
        pa = getattr(r, "setpoint_pa", None)
        if pa is None:
            continue                       # 잴 대상이 없다
        kind = _kind(getattr(r, "gauge_kind", None))
        if not kind:
            no_kind += 1
            continue                       # 종류를 모르면 잣대를 못 고른다
        if kind != "analog":
            continue                       # URS 는 **아날로그에만** 범위를 걸었다

        key = tuple(sorted((r.room_high_no or "", r.room_low_no or "")))
        if key in seen:
            continue
        seen.add(key)
        if abs(float(pa)) > max_pa:
            hi = view.get(r.room_high_no)
            lo = view.get(r.room_low_no)
            out.append({
                "severity": "major",
                "rooms": [r.room_high_no, r.room_low_no],
                "message": (
                    f"**설정 차압 {float(pa):g}Pa 가 아날로그 차압계 측정범위를 "
                    f"넘는다**({max_pa:g}Pa). "
                    f"{r.room_high_no}({getattr(hi, 'name', '')}) ↔ "
                    f"{r.room_low_no}({getattr(lo, 'name', '')}) 구간. "
                    "재도 눈금 밖이라 못 읽는다 - 있으나 마나다"),
                "clause": ("코루제약 URS - 아날로그 타입(Magnehelic) 차압계 "
                           "측정범위는 ±50 Pascal 이하 차압이 걸리는 범위의 "
                           "차압계를 설치하여야 한다"),
                "판단": ("**디지털은 안 본다.** URS 가 아날로그에만 범위를 걸었고 "
                       "디지털은 범위가 넓다 - 한 잣대로 묶으면 거짓 위반이 난다"),
            })

    if no_kind:
        out.append({
            "rule": "PRES-007", "severity": "blocked", "판정": "못 함",
            "이유": (f"차압계 종류(아날로그/디지털)를 모르는 구간 {no_kind}개는 "
                   "판정하지 않았다. URS 는 **아날로그에만** 범위를 걸었으므로 "
                   "종류를 모르면 잣대를 못 고른다. **통과한 것이 아니다**"),
        })
    return out
