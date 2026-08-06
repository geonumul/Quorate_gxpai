"""CNT-001 - **직통계단이 2개소 미만이다** (critical). 신규 (2026-07-31).

## 왜 지금 만드나

논문(Zhang et al., arXiv 2509.17283)이 `facility enumeration` 을 별도 과제로 세웠다.
시설 **종류별 개수**가 법정 요구를 만족하는지 보는 것이다. 우리 규칙 31종에
**개수를 세는 규칙이 하나도 없었다.** EGR-001 은 거리를 재지 개수를 안 센다.

논문이 든 위험이 우리에게 그대로 적용된다.

> 출구 문 하나가 빠지면 설계가 무효가 되고 승인이 지연된다.
> 반대로 비상구를 **과다 산정**해도 대피 계획이 잘못되는 위험이 생긴다.

우리는 방 목록을 갖고 있으니 문 검출도 LLM 도 필요 없다. **세기만 하면 된다.**

## 조문 (원문을 직접 읽었다)

    건축법 시행령 제34조 2항
      "피난층 외의 층이 다음 각 호의 어느 하나에 해당하는 용도 및 규모의
       건축물에는 (…) 피난층 또는 지상으로 통하는 직통계단을
       **2개소 이상 설치하여야 한다**"

      4호  제1호부터 제3호까지의 용도로 쓰지 아니하는 **3층 이상의 층**으로서
           그 층 거실의 바닥면적의 합계가 **400제곱미터 이상**인 것
      5호  **지하층**으로서 그 층 거실의 바닥면적의 합계가 **200제곱미터 이상**인 것

**공장은 1~3호에 없다.** 1호는 공연장·종교시설·위락시설, 2호는 주택·판매·의료·
교육 등, 3호는 공동주택·오피스텔이다. 그러니 **4호가 적용된다.**
설계개요 63장 판독으로 우리 시설 주용도가 전부 공장임을 확인했다.

## 무엇을 세나

    층마다 거실 바닥면적 합계        400㎡(지하 200㎡) 넘는가
    그 층에 닿는 직통계단 개수       2개 이상인가

## 하지 않는 것

- **피난층은 안 본다.** 조문이 "피난층 외의 층"이라고 못박았다. 1층은 직접
  바깥으로 나가므로 대상이 아니다
- **층을 모르면 판정하지 않는다.** `1층`으로 채워 넣으면 전부 피난층이 되어
  이 규칙이 영구히 0건이 된다 - 0건은 '통과'처럼 보인다
- **계단 형식을 안 본다.** 직통계단인지 특별피난계단인지는 다른 조문이다
- **과다도 위반이라고 하지 않는다.** 논문은 과다 산정도 위험이라 했지만
  조문은 하한만 정한다. 과다는 **주의로만** 적는다
"""
from __future__ import annotations

# 거실 바닥면적 문턱(제곱미터). 조문 4호·5호
AREA_ABOVE_M2 = 400.0        # 3층 이상
AREA_BASEMENT_M2 = 200.0     # 지하층
MIN_STAIRS = 2
# 3층 이상. 조문 4호가 `3층 이상의 층` 이라고 적었다
FLOOR_FROM = 3
# 계단으로 볼 이름
STAIR_WORDS = ("계단", "STAIR", "ST-", "피난계단", "특별피난")


def _is_stair(name: str | None) -> bool:
    n = (name or "").replace(" ", "").upper()
    return bool(n) and any(w.replace(" ", "").upper() in n for w in STAIR_WORDS)


def _floor_kind(floor: str | None) -> tuple[str, float] | None:
    """층 표기 -> (종류, 면적 문턱). **모르면 None** - 1층으로 채우지 않는다.

    `1F` 는 피난층이라 대상이 아니다(조문: "피난층 외의 층").
    """
    if not floor:
        return None
    f = str(floor).strip().upper()
    if f.startswith("B"):
        try:
            int(f[1:])
        except ValueError:
            return None
        return ("지하층", AREA_BASEMENT_M2)
    if f.endswith("F"):
        try:
            n = int(f[:-1])
        except ValueError:
            return None
        if n < FLOOR_FROM:
            return None          # 1·2층은 4호 대상이 아니다(피난층 포함)
        return (f"{n}층", AREA_ABOVE_M2)
    return None


def evaluate(rooms, cfg: dict) -> list[dict]:
    """층별로 거실 면적을 더하고 계단 수를 센다.

    `rooms` 는 `room_no`, `name`, `floor`, `area_m2` 를 가진 것이면 된다
    (`RoomView` 도 생성 쪽 `RoomShape` 도).
    """
    from .egr_001 import NOT_HABITABLE, _has

    by_floor: dict[str, dict] = {}
    no_floor = 0
    for r in rooms:
        fl = getattr(r, "floor", None)
        if not fl:
            no_floor += 1
            continue
        d = by_floor.setdefault(str(fl).strip().upper(),
                                {"area": 0.0, "stairs": set(), "rooms": 0,
                                 "no_area": 0})
        if _is_stair(getattr(r, "name", "")):
            d["stairs"].add(getattr(r, "room_no", "") or getattr(r, "name", ""))
            continue
        if _has(getattr(r, "name", ""), NOT_HABITABLE):
            continue                       # 복도·기계실은 거실이 아니다
        d["rooms"] += 1
        a = getattr(r, "area_m2", None)
        if a is None:
            d["no_area"] += 1
        else:
            d["area"] += float(a)

    out: list[dict] = []
    if not by_floor:
        # **층을 모르면 판정 안 함이지 통과가 아니다**
        return [{
            "rule": "CNT-001", "severity": "blocked", "판정": "못 함",
            "이유": (f"층을 아는 방이 하나도 없다(방 {no_floor}개). "
                   "직통계단 2개소 규정은 **피난층 외의 층**에만 적용되므로 "
                   "층을 모르면 대상 여부부터 못 정한다. **통과한 것이 아니다**"),
        }]

    for fl, d in sorted(by_floor.items()):
        kind = _floor_kind(fl)
        if kind is None:
            continue                       # 1·2층, 피난층. 대상 아님
        label, limit = kind
        n = len(d["stairs"])
        if d["no_area"]:
            out.append({
                "rule": "CNT-001", "severity": "blocked", "판정": "못 함",
                "floor": fl,
                "이유": (f"{label} 거실 {d['no_area']}개의 면적을 모른다. "
                       f"바닥면적 합계 {limit:g}㎡ 문턱을 못 넘겼는지 판정할 수 없다. "
                       "**통과한 것이 아니다**"),
            })
            continue
        if d["area"] < limit:
            continue                       # 문턱 아래. 2개소 의무 없음
        if n >= MIN_STAIRS:
            continue
        out.append({
            "rule": "CNT-001", "severity": "critical",
            "floor": fl, "rooms": sorted(d["stairs"]),
            "message": (
                f"**{label}에 직통계단이 {n}개소다.** 그 층 거실 바닥면적 합계가 "
                f"{d['area']:.0f}㎡ 로 {limit:g}㎡ 이상이라 **2개소 이상**이어야 한다"),
            "clause": ("건축법 시행령 제34조 2항 "
                       + ("5호(지하층, 거실 바닥면적 합계 200㎡ 이상)"
                          if label == "지하층"
                          else "4호(3층 이상의 층, 거실 바닥면적 합계 400㎡ 이상)")),
            "판단": ("공장은 같은 항 1~3호(공연장·주택·판매·의료·공동주택 등)에 "
                   "없으므로 4호가 적용된다. 설계개요 63장 판독으로 주용도가 "
                   "전부 공장임을 확인했다"),
        })

    if no_floor:
        out.append({
            "rule": "CNT-001", "severity": "info",
            "이유": (f"층을 모르는 방 {no_floor}개는 세지 않았다. "
                   "**면적 합계가 실제보다 작게 나온다** - 문턱을 넘는데도 "
                   "안 넘은 것으로 볼 수 있다"),
        })
    return out
