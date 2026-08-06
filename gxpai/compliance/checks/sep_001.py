# -*- coding: utf-8 -*-
"""SEP-001 - **작업소를 분리해야 하는 성분인데 분리가 안 돼 있다** (critical). 신규 (2026-07-31).

## 자료는 있었는데 규칙이 없었다

`10_법규/06_안내서/작업소_분리대상_성분제제.json` 에 식약처 공개 목록이
그대로 정리돼 있었다(분리대상 38 / 분리비대상 36, 근거조문·주의까지).
그런데 저장소 전체에서 `분리대상` 문자열 검색이 **0건**이었다.
**읽을 수 있는데 안 쓰고 있었다.**

## 근거

    「의약품 등의 제조업 및 수입자의 시설기준령 시행규칙」 제2조제1항제1호
    식약처 「작업소 분리대상 성분제제 정보공개」 (2021-05-24)

`compliance/separation.py` 가 목록을 읽는다. **낱말 추론을 하지 않는다** -
`타목시펜`, `아나스트로졸` 같은 호르몬 관련 항암제가 **비대상**이라
"항암제면 분리" 규칙은 36건을 거짓 위반으로 찍는다.

## 판정이 셋이다

    required    분리대상이다      -> 시설이 `분리` 라고 선언했나 본다
    not_needed  식약처가 검토했고 분리 불필요
    **unknown**   목록에 없다      -> **미검토다. 분리 불필요가 아니다**

`unknown` 을 조용히 통과시키면 **분리해야 하는 시설을 놓친다.**
그래서 severity 를 낮춰(`blocked`) 확인 요청으로 올린다.

## 무엇을 보고 "분리됐다"고 하나

우리 도면 데이터로는 **건물 분리를 직접 못 본다.** 그래서 프로파일이 선언하게 한다.

    separated_workshop: true      # 이 성분 작업소를 물리적으로 분리했다
    components: ["독소루비신"]     # 이 시설이 다루는 성분

**둘 다 없으면 판정하지 않는다.** 성분을 모르는 시설에 분리 의무를 물을 수 없다.

## [주의] 안내서는 법이 아니다

목록 원본이 스스로 적었다 - "안내서는 법적 구속력이 없다. 판정 근거는
시행규칙 제2조이며 이 목록은 식약처의 해석이다."
그래서 `근거` 에 조문과 해석을 나눠 적는다.

## 하지 않는 것

- 제형 이름에서 성분을 만들지 않는다(`항암주사제` -> `독소루비신` 같은 추론 금지)
- 목록을 우리가 늘리지 않는다
- `unknown` 을 `not_needed` 로 다루지 않는다. **그것이 이 규칙의 요점이다**
"""
from __future__ import annotations

from .. import separation


def evaluate(cfg: dict) -> list[dict]:
    if not cfg.get("enabled"):
        return []
    comps = cfg.get("components") or []
    if not comps:
        return []                    # 성분을 모른다 -> 판정하지 않는다
    got = separation.screen(comps)
    meta = separation.meta()
    out: list[dict] = []

    req = got[separation.REQUIRED]
    if req and not cfg.get("separated_workshop"):
        names = ", ".join(r["성분"] for r in req)
        out.append({
            "severity": "critical",
            "rooms": [],
            "message": (f"작업소 분리 대상 성분인데 분리 선언이 없다: {names}"),
            "evidence": {
                "성분": [r["성분"] for r in req],
                "비고": [(r["목록행"] or {}).get("비고", "") for r in req],
                "근거조문": meta.get("근거조문"),
                "출처": meta.get("출처"),
                "해석": ("**안내서는 법적 구속력이 없다.** 판정 근거는 시행규칙 "
                       "제2조제1항제1호이고 이 목록은 식약처의 해석이다"),
                "필요": "profile.SEP-001.separated_workshop: true (물리적 분리 확인 후)",
                "판단": "보류. 분리 여부는 도면이 아니라 시설 구성으로 확인해야 한다",
            },
        })

    unk = got[separation.UNKNOWN]
    if unk:
        names = ", ".join(r["성분"] for r in unk)
        out.append({
            # **위반이 아니라 판정 못 함이다.** 목록에 없다고 통과시키면 안 된다
            "severity": "blocked",
            "rooms": [],
            "message": (f"식약처 분리대상 목록에 없는 성분이다 - "
                        f"**미검토지 분리 불필요가 아니다**: {names}"),
            "evidence": {
                "성분": [r["성분"] for r in unk],
                "판정": "못 함",
                "주의": meta.get("주의"),
                "할 일": ("식약처 의약품품질과(gmptalk@korea.kr) 질의. "
                        "회신에 30일이 걸린다고 목록이 적었다"),
                "근거조문": meta.get("근거조문"),
                "판단": ("보류. 목록은 2012년 2월부터 식약처가 검토한 결과이고 "
                       "전체 성분제제를 망라하지 않는다"),
            },
        })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    return evaluate(rule.get("config", {}) or {})
