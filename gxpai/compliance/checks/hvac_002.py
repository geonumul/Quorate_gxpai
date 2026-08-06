"""HVAC-002 - **유해물질 목적 필요환기량 미달** (major). 신규 (2026-08-01).

## HVAC-001 과 목적이 다르다. 절대 섞으면 안 된다

    HVAC-001   **청정도** 목적 환기횟수(ACH). 법령ㆍ고시에 수치가 없다.
               발주처 자사 기준서로 판정한다. "환기 부족"을 청정도 근거로
               지적하면 법적 근거가 없다
    HVAC-002   **유해물질** 목적 필요환기량. **법정 최소치가 있다.**
               산업안전보건기준에 관한 규칙 제430조. 미달이면 법 위반이다

근거가 다르고 대상 방이 다르고 단위가 다르다(회/hr vs ㎥/hr).
한 규칙에 묶으면 둘 중 하나는 반드시 틀린 근거로 판정하게 된다.
`10_법규/조문근거_색인.md` F-1 / F-2 절이 이미 이 구분을 세워 뒀는데 규칙이 없었다.

## 조문 (법제처 XML 원문을 직접 읽었다)

`10_법규/03_소방_건축/법령_산업안전보건기준에관한규칙.xml`
(고용노동부령, 시행 2025-09-01)

    제430조(전체환기장치의 성능 등)
      ①사업주는 **단일 성분의 유기화합물이 발생하는 작업장**에 전체환기장치를
        설치하려는 경우에 다음 계산식에 따라 계산한 환기량(이하 이 조에서
        "필요환기량"이라 한다) **이상으로 설치하여야 한다.**

          작업시간 1시간당 필요환기량 = 24.1 x 비중 x 유해물질의시간당 사용량 x K
                                       / (분자량 x 유해물질의 노출기준) x 10^6

          주) 1. 시간당 필요환기량 단위: ㎥/hr
             2. 유해물질의 시간당 사용량 단위: L/hr
             3. K: 안전계수로서
               가. K=1: 작업장 내의 공기 혼합이 원활한 경우
               나. K=2: 작업장 내의 공기 혼합이 보통인 경우
               다. K=3: 작업장 내의 공기 혼합이 불완전한 경우

      ② 제1항에도 불구하고 유기화합물의 발생이 **혼합물질인 경우에는 각각의 환기량을
         모두 합한 값**을 필요환기량으로 적용한다. 다만, **상가작용(相加作用)이 없을
         경우에는 필요환기량이 가장 큰 물질의 값**을 적용한다.

**`web/src/data/regulations.ts` 의 `VENT-RATE` 는 이 조문을 잘못 옮겼다.**
조문 제목을 `국소배기장치`라 적었는데 원문은 **전체환기장치**이고, 적용 범위를
"유해물질을 취급하는 작업장"으로 넓혀 놨는데 원문은 **"단일 성분의 유기화합물이
발생하는 작업장"** 이다. 없는 의무를 만들어내는 방향의 오류다.
그 파일은 다른 사람 몫이라 여기서는 **XML 원문만 보고 썼다.**

## 적용 대상 - '유기화합물'은 아무 용제나가 아니다. 별표12 목록이다

    제420조(정의) 이 장에서 사용하는 용어의 뜻은 다음과 같다.
      2. "유기화합물"이란 상온ㆍ상압에서 휘발성이 있는 액체로서 다른 물질을 녹이는
         성질이 있는 유기용제를 포함한 탄화수소계화합물 중 **별표 12 제1호에 따른
         물질**을 말한다.

제430조는 같은 장(제3편 제1장 관리대상 유해물질) 안에 있으므로 이 정의를 따른다.
그래서 **별표12 제1호(유기화합물 123종)에 있는지**를 먼저 물어야 한다.
XML 의 별표12 를 직접 훑어 두 가지를 확인했다.

    **이소프로필 알코올(IPA)**  제1호 95) 이소프로필 알코올(Isopropyl alcohol; 67-63-0)
                                -> **있다.** 제430조 대상이다
    **에틸알코올(에탄올)**      제1호 전수 확인 - **없다**
                                (`에틸`이 들어간 항목은 디에틸에테르ㆍ에틸벤젠ㆍ
                                 에틸아세테이트 등이고 에틸알코올은 없다)
                                -> 에탄올만 쓰는 방에 제430조를 들이대면
                                   **없는 의무를 만들어내는 판정**이다

에탄올이 산안규칙 [별표1] 위험물질(인화성 액체)에는 **품명으로 명시**돼 있다는 것과
헷갈리면 안 된다. 그건 제17조(비상구) 축이고 이건 제430조(환기) 축이다.
**두 별표는 목적도 목록도 다르다.**

## 노출기준의 단위 - 우리 읽기다. 확인 대상으로 남긴다

조문은 노출기준의 단위를 밝히지 않는다. 24.1(25℃ㆍ1기압에서 기체 1몰의 부피 24.1L)과
10^6 배수로 보아 **ppm 으로 읽었다.** 수치 자체는 고용노동부 고시
「화학물질 및 물리적 인자의 노출기준」에 있는데 **우리 코퍼스에 그 고시가 없다.**
그래서 비중ㆍ분자량ㆍ노출기준을 **코드가 갖지 않는다.** 발주처ㆍ안전보건 담당이 준다.

## 재료가 없으면 판정하지 않는다

계수를 짐작해 채우면 **우리가 만든 값을 우리가 검사하게 된다.** 반드시 통과한다.
그래서 빠진 칸의 이름을 하나하나 세어서 `blocked` 로 낸다.
"""
from __future__ import annotations

# 조문의 상수. 24.1 = 25℃ㆍ1기압에서 기체 1몰의 부피(L)
MOLAR_VOLUME = 24.1
PPM = 1_000_000
# 조문이 정한 안전계수. 이 셋 말고는 없다
K_VALUES = (1, 2, 3)
# 별표12 제1호(유기화합물 123종)에 대해 **우리가 XML 에서 눈으로 확인한 것만** 싣는다.
#   목록 전체를 손으로 옮기면 오타 하나가 곧 오판정이다. 확인 안 한 물질은 `모른다`다.
_ANNEX12_CHECKED = {
    "이소프로필알코올": True,      # 별표12 제1호 95) Isopropyl alcohol; 67-63-0
    "이소프로판올": True,
    "IPA": True,
    "ISOPROPYLALCOHOL": True,
    "에틸알코올": False,           # 별표12 제1호 전수 확인 - 없다
    "에탄올": False,
    "ETHANOL": False,
    "ETHYLALCOHOL": False,
}


def _blocked(why: str, **extra) -> dict:
    d = {"rule": "HVAC-002", "severity": "blocked", "판정": "못 함", "이유": why,
         "message": f"필요환기량 판정 못 함: {why}"}
    d.update(extra)
    return d


def annex12_organic(sub: dict) -> bool | None:
    """별표12 제1호 유기화합물인가. **모르면 None** - 짐작하지 않는다."""
    v = sub.get("annex12")
    if isinstance(v, bool):
        return v                   # 발주처ㆍ안전보건 담당이 직접 밝힌 값이 이긴다
    key = str(sub.get("name") or "").replace(" ", "").replace("-", "").upper()
    if not key:
        return None
    return _ANNEX12_CHECKED.get(key)


def required_cmh(sub: dict) -> float:
    """제430조제1항 계산식. 단위 ㎥/hr."""
    return (MOLAR_VOLUME * float(sub["specific_gravity"])
            * float(sub["usage_l_per_hr"]) * float(sub["k"])
            / (float(sub["molecular_weight"]) * float(sub["exposure_limit_ppm"]))
            * PPM)


def _missing(sub: dict) -> list[str]:
    """계산식에 필요한데 빠진 칸의 **이름**. 값을 채우지 않는다."""
    need = {"specific_gravity": "비중", "molecular_weight": "분자량",
            "exposure_limit_ppm": "노출기준(ppm)",
            "usage_l_per_hr": "시간당 사용량(L/hr)", "k": "안전계수 K"}
    out = []
    for k, ko in need.items():
        v = sub.get(k)
        if v is None:
            out.append(ko)
            continue
        try:
            f = float(v)
        except (TypeError, ValueError):
            out.append(f"{ko}(숫자가 아님: {v!r})")
            continue
        if f <= 0:
            out.append(f"{ko}(0 이하: {v!r})")
    if sub.get("k") is not None:
        try:
            if int(sub["k"]) not in K_VALUES:
                out.append(f"안전계수 K 가 {sub['k']!r} 다 - 조문은 1ㆍ2ㆍ3 뿐이다")
        except (TypeError, ValueError):
            pass
    return out


def evaluate(rooms, cfg: dict) -> list[dict]:
    """발주처가 물질 정보를 준 방만 본다. 안 준 방은 **대상이 아니다.**"""
    cfg = cfg or {}
    by_room = cfg.get("substances_by_room") or {}
    if not by_room:
        return [{
            "rule": "HVAC-002", "severity": "info",
            "message": ("유기화합물 정보(물질명ㆍ비중ㆍ분자량ㆍ노출기준ㆍ시간당 "
                        "사용량ㆍK)를 받은 방이 없다. 제430조는 **단일 성분의 "
                        "유기화합물이 발생하는 작업장**에 걸리는 조문이라 "
                        "물질을 모르면 대상 여부부터 정할 수 없다. "
                        "**검사해서 통과한 것이 아니다**"),
            "이유": "발주처 자료 없음",
        }]

    view = {getattr(r, "room_no", None): r for r in rooms
            if getattr(r, "room_no", None)}
    additive = cfg.get("additive_effect")
    out: list[dict] = []

    for no, subs in sorted(by_room.items()):
        room = view.get(no)
        if room is None:
            out.append(_blocked(f"{no}: 그런 방이 도면에 없다", rooms=[no]))
            continue
        name = getattr(room, "name", "") or ""
        subs = [s for s in (subs or []) if isinstance(s, dict)]
        if not subs:
            out.append(_blocked(f"{no}({name}): 물질 목록이 비었다", rooms=[no]))
            continue

        # ── 적용 대상 게이트: 별표12 제1호 유기화합물인가
        unknown = [s.get("name") for s in subs if annex12_organic(s) is None]
        if unknown:
            out.append(_blocked(
                f"{no}({name}): {unknown} 이(가) 산업안전보건기준에 관한 규칙 "
                "[별표 12] 제1호(유기화합물 123종)에 드는지 모른다. "
                "제420조제2호가 '유기화합물'을 그 목록으로 한정하므로, "
                "목록에 없으면 제430조 자체가 걸리지 않는다. "
                "`annex12: true|false` 로 밝혀야 판정한다", rooms=[no]))
            continue
        targets = [s for s in subs if annex12_organic(s)]
        if not targets:
            out.append({
                "rule": "HVAC-002", "severity": "info", "rooms": [no],
                "message": (f"{no}({name}): 취급 물질이 별표12 제1호 유기화합물이 "
                            f"아니다({[s.get('name') for s in subs]}). "
                            "제430조 적용 대상이 아니다 - **없는 의무를 만들지 않는다**"),
                "이유": "별표12 제1호 비해당",
            })
            continue

        gaps = {s.get("name"): _missing(s) for s in targets}
        gaps = {k: v for k, v in gaps.items() if v}
        if gaps:
            out.append(_blocked(
                f"{no}({name}): 계산식에 넣을 값이 빠졌다 - {gaps}. "
                "짐작해 채우면 **우리가 만든 값을 우리가 검사하게 된다**",
                rooms=[no]))
            continue

        each = [(s.get("name"), required_cmh(s)) for s in targets]
        if len(each) == 1:
            need = each[0][1]
            basis = "제430조제1항(단일 성분)"
        elif additive is False:
            need = max(v for _, v in each)
            basis = "제430조제2항 단서(상가작용 없음 -> 최댓값)"
        else:
            need = sum(v for _, v in each)
            basis = ("제430조제2항 본문(혼합물질 -> 합)"
                     + ("" if additive is True else
                        " ※상가작용 유무를 안 밝혀 **본문(합)** 을 적용했다. "
                        "단서(최댓값)는 '상가작용이 없을 경우'라는 사실이 있어야 쓴다"))

        # 풍량은 발주처 설계값이 우선한다. 우리가 급기구를 합한 값과 섞지 않는다
        design = getattr(room, "design_airflow_cmh", None)
        ours = getattr(room, "airflow_cmh", None)
        have, src = (design, "발주처 설계풍량") if design is not None else (ours, "도면 급기구 합산")
        if have is None:
            out.append(_blocked(
                f"{no}({name}): 이 방의 급기 풍량을 모른다(설계풍량ㆍ도면 급기구 둘 다 없음). "
                f"필요환기량은 {need:,.0f} ㎥/hr 로 계산됐다", rooms=[no],
                필요환기량_cmh=round(need, 1)))
            continue
        if float(have) >= need:
            continue

        out.append({
            "rule": "HVAC-002", "severity": "major", "rooms": [no],
            "message": (f"유해물질 필요환기량 미달: {no}({name}) 의 풍량이 "
                        f"{float(have):,.0f} ㎥/hr 인데 법정 필요환기량은 "
                        f"{need:,.0f} ㎥/hr 이상이다"),
            "clause": ("산업안전보건기준에 관한 규칙 제430조(전체환기장치의 성능 등) "
                       "제1항 - '사업주는 단일 성분의 유기화합물이 발생하는 작업장에 "
                       "전체환기장치를 설치하려는 경우에 다음 계산식에 따라 계산한 "
                       "환기량(이하 이 조에서 \"필요환기량\"이라 한다) 이상으로 "
                       "설치하여야 한다. 작업시간 1시간당 필요환기량 = 24.1 x 비중 x "
                       "유해물질의시간당 사용량 x K / (분자량 x 유해물질의 노출기준) x "
                       "10^6' / 제2항 - '유기화합물의 발생이 혼합물질인 경우에는 각각의 "
                       "환기량을 모두 합한 값을 필요환기량으로 적용한다. 다만, "
                       "상가작용(相加作用)이 없을 경우에는 필요환기량이 가장 큰 물질의 "
                       "값을 적용한다'"),
            "evidence": {
                "room": no, "name": name,
                "풍량_cmh": float(have), "풍량_출처": src,
                "필요환기량_cmh": round(need, 1), "합산_근거": basis,
                "물질별_필요환기량_cmh": {k: round(v, 1) for k, v in each},
                "적용_대상": ("별표12 제1호 유기화합물만 셌다. 제420조제2호가 "
                          "'유기화합물'을 그 목록으로 한정한다. "
                          "이소프로필 알코올은 제1호 95) 로 목록에 있고, "
                          "**에틸알코올은 목록에 없다**(XML 전수 확인)"),
                "노출기준_단위": ("조문이 단위를 안 밝힌다. 24.1(25℃ㆍ1기압 몰부피)과 "
                            "10^6 배수로 보아 **ppm 으로 읽었다.** 우리 읽기다 - "
                            "보류, 안전보건 담당 확인 필요"),
                "판단": ("보류. 이 규칙은 **청정도 환기횟수(HVAC-001)와 목적이 다르다.** "
                       "여기서 미달이라고 해서 청정도가 모자라다는 뜻이 아니고, "
                       "그 반대도 아니다"),
            },
        })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    from ._model import load_rooms
    return evaluate(load_rooms(cur, run_id), cfg)
