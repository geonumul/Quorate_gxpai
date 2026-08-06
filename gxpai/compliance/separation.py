# -*- coding: utf-8 -*-
"""**작업소를 분리해야 하는 성분인가.** 신규 (2026-07-31).

## 근거

    「의약품 등의 제조업 및 수입자의 시설기준령 시행규칙」 제2조제1항제1호 (작업소 분리)
    식약처 「작업소 분리대상 성분제제 정보공개」 (2021-05-24)

목록: `gxpai/data/separation_components.json` (분리대상 38 / 분리비대상 36).
**식약처가 공개한 법규 해석 자료**라 저장소 안에 둔다(고객 도면이 아니다).

## [중요] **범주로 판단하면 틀린다**

목록 원본이 직접 경고한다.

> "★범주로 판단하지 말 것: 타목시펜·아나스트로졸 등 호르몬 관련 항암제가 '비대상'이다."

실제로 **비대상 36건이 거의 다 항암제**다.

    분리대상    독소루비신, 시스플라틴, 메토트렉세이트 …  (세포독성 항암제제)
    분리비대상  타목시펜, 아나스트로졸, 이매티닙, 게피티니브 … (표적·호르몬 항암제)

"항암제면 분리" 라는 규칙을 만들면 **36건을 거짓 위반으로 찍는다.**
그래서 이 모듈은 **낱말 추론을 하지 않는다.** 목록에 있는 이름만 본다.

## [중요] **목록에 없다 = 분리 불필요가 아니다**

목록 원본이 또 경고한다.

> "이 목록은 '12.2월~현재까지 식약처가 검토한 결과이며 전체 성분제제를 망라하지 않는다."
> "목록에 없는 성분 = '분리 불필요'가 아니라 '**미검토**'.
>  식약처 의약품품질과(gmptalk@korea.kr) 질의 필요(30일)."

그래서 판정이 **세 가지**다. 두 가지로 줄이면 안 된다.

    required   분리대상 목록에 있다        -> 작업소를 분리해야 한다
    not_needed 분리비대상 목록에 있다      -> 분리 안 해도 된다(식약처가 검토했다)
    **unknown**  둘 다 아니다             -> **미검토. 식약처 질의가 필요하다**

`unknown` 을 `not_needed` 로 다루면 **분리해야 하는 시설을 통과시킨다.**

## [함정] 성분 이름 표기가 제각각이다

    메토트렉세이트 / Methotrexate / MTX / 메토트렉세이트나트륨
    이리노테칸염산염 / Irinotecan hydrochloride

한글·영문·염 표기가 섞인다. **염 이름을 떼지 않는다** - 원본이 `이리노테칸염산염`
으로 적었으면 그 자체가 목록 항목이다. 대신 **양쪽으로 맞춰 본다**
(한글 목록과 영문 목록 둘 다). 그래도 못 맞추면 `unknown` 이다.

## 하지 않는 것

- **성분을 우리가 추론하지 않는다.** 제형 이름(`항암주사제`)에서 성분을 만들지 않는다
- 목록을 우리가 늘리지 않는다. 식약처가 공개한 것만이 근거다
- `unknown` 을 조용히 넘기지 않는다. **그것이 발주처에 물을 것이다**
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "separation_components.json"

REQUIRED = "required"
NOT_NEEDED = "not_needed"
UNKNOWN = "unknown"


def _key(s: str) -> str:
    """비교용 열쇠. 공백·괄호·하이픈만 없애고 **염 이름은 그대로 둔다.**

    `이리노테칸염산염` 에서 `염산염` 을 떼면 목록의 다른 항목과 헷갈린다.
    원본이 그 이름으로 적었으면 그것이 항목이다.
    """
    return re.sub(r"[\s()\-.,·]", "", (s or "")).upper()


@lru_cache(maxsize=1)
def _tables() -> tuple[dict, dict, dict]:
    d = json.loads(DATA.read_text(encoding="utf-8"))
    req, no = {}, {}
    for row, tbl in ((r, req) for r in d["분리대상"]):
        for k in ("성분명_한글", "성분명_영문"):
            v = _key(row.get(k, ""))
            if v:
                tbl[v] = row
    for row in d["분리비대상"]:
        for k in ("성분명_한글", "성분명_영문"):
            v = _key(row.get(k, ""))
            if v:
                no[v] = row
    return req, no, d


def meta() -> dict:
    """출처·근거조문·주의 문구. 근거(evidence)에 그대로 실어 보낸다."""
    return {k: v for k, v in _tables()[2].items()
            if k in ("출처", "근거조문", "주의")}


def classify(component: str) -> tuple[str, dict | None]:
    """성분 이름 -> `(판정, 목록행)`.

    판정이 셋이다: `required` / `not_needed` / **`unknown`**.
    `unknown` 은 "분리 불필요" 가 아니라 "식약처가 아직 검토 안 했다" 이다.
    """
    req, no, _d = _tables()
    k = _key(component)
    if not k:
        return UNKNOWN, None
    if k in req:
        return REQUIRED, req[k]
    if k in no:
        return NOT_NEEDED, no[k]
    return UNKNOWN, None


def screen(components) -> dict:
    """성분 목록을 한 번에. 세 갈래로 나눠 돌려준다."""
    out: dict = {REQUIRED: [], NOT_NEEDED: [], UNKNOWN: []}
    for c in components or ():
        verdict, row = classify(c)
        out[verdict].append({"성분": c, "목록행": row})
    return out
