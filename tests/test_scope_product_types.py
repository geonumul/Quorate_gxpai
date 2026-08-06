# -*- coding: utf-8 -*-
"""제형 판정 - 법이 다른 것을 섞지 않는다. 신규 (2026-07-24).

발주처가 준 도면 15세트가 의약품만이 아니었다.
의료기기 3, 화장품 1, 건기식 1, HACCP 1, 관공서 1.

**법이 통째로 다르다.** 별표17(완제의약품)을 의료기기에 들이대면
**없는 의무를 만들어낸다.** 우리가 가장 경계하는 잘못이다.

각 법의 원문을 직접 읽고 정리했다: `법규/조문근거_색인.md` I절

| 제형 | 근거 | 도면 판정 |
|---|---|---|
| 무균 | 고시 별표1 | 가장 상세(등급, 차압, 인터락) |
| 완제 | 고시 별표17 | 상세하다 |
| 건강기능식품 | 시행규칙 별표1 | **가능하다** |
| 식품, HACCP | 식품위생법 시행규칙 별표14 | **가능하다** |
| 화장품 | CGMP 고시 | 제한적. **자율 인증이지 강제가 아니다** |
| 의료기기 | 시행규칙 별표2 | **거의 없다** (시설기준이 4줄뿐) |
| 관공서 | - | GMP 대상 아님 |
"""
from __future__ import annotations

import pytest

from gxpai.compliance.checks._scope import (ANY, API, COSMETIC, FINISHED, FOOD,
                                            HEALTH_FOOD, MEDICAL_DEVICE,
                                            NO_RULES, NON_GMP, STERILE,
                                            applies, product_scope, why_not)


@pytest.mark.parametrize("text,want", [
    # 의약품 - 무균
    ("주사제", STERILE), ("주사제,필러", STERILE), ("무균주사제", STERILE),
    ("수액제", STERILE), ("점안제", STERILE),
    # 의약품 - 완제
    ("내용고형제", FINISHED), ("정제", FINISHED), ("캡슐", FINISHED),
    ("액제", FINISHED), ("연고", FINISHED), ("크림", FINISHED),
    # 의약품 - 원료
    ("원료의약품", API),
    # 의약품이 아닌 것
    ("건강기능식품", HEALTH_FOOD), ("건기능", HEALTH_FOOD),
    ("HACCP", FOOD), ("식품", FOOD),
    ("화장품", COSMETIC),
    ("의료기기", MEDICAL_DEVICE), ("의료기기,필러", MEDICAL_DEVICE),
    ("관공서", NON_GMP),
    # 모르는 것
    ("", None), (None, None), ("듣도보도못한제형", None),
])
def test_제형을_알아본다(text, want):
    assert product_scope(text) is want


def test_주사제필러는_무균이지_의료기기가_아니다():
    """'주사제,필러' 와 '의료기기,필러' 는 둘 다 '필러' 를 담고 있다.

    앞에서부터 부분일치로 찾으므로 **더 구체적인 것이 앞에** 있어야 한다.
    순서가 뒤집히면 주사제 시설에 의료기기 법을 들이대게 된다.
    """
    assert product_scope("주사제,필러도면") == STERILE
    assert product_scope("의료기기,필러도면") == MEDICAL_DEVICE


def test_판정할_조문이_없는_제형을_따로_표시한다():
    """의료기기 시행규칙 별표2 의 시설기준은 **4줄뿐**이다.
    청정등급도 차압도 통과동선 금지도 없다.
    억지로 규칙을 만들면 근거 없는 관행을 법인 것처럼 판정하게 된다.
    """
    assert MEDICAL_DEVICE in NO_RULES
    assert NON_GMP in NO_RULES
    for s in (STERILE, FINISHED, API, HEALTH_FOOD, FOOD, COSMETIC):
        assert s not in NO_RULES, f"{s} 는 판정 가능한 조문이 있다"


# ── 게이트 ───────────────────────────────────────────────────────
def test_다른_제형의_규칙은_적용하지_않는다():
    """별표1(무균) 규칙을 완제 시설에 들이대면 안 된다."""
    sterile_rule = {"applies_to": [STERILE]}
    assert applies(sterile_rule, STERILE)
    assert not applies(sterile_rule, FINISHED)
    assert not applies(sterile_rule, MEDICAL_DEVICE)
    assert not applies(sterile_rule, COSMETIC)


def test_제형을_모르면_적용하지_않는다():
    """모르는데 무균 조문을 들이대면 안 된다. 안전한 기본값이다."""
    assert not applies({"applies_to": [STERILE]}, None)


def test_제형_무관_규칙은_언제나_적용한다():
    """LBL 같은 내부 정합성 규칙은 법 해석이 아니라 도면 자체의 모순이다."""
    assert applies({}, None)                        # applies_to 가 없다
    assert applies({"applies_to": [ANY]}, None)
    assert applies({"applies_to": [ANY]}, MEDICAL_DEVICE)


def test_왜_적용하지_않는지_사람이_읽을_수_있게_말한다():
    """'0건' 과 '적용 대상 아님' 은 완전히 다르다.
    구분하지 않으면 리포트를 읽는 사람이 '검사했는데 깨끗하다'로 오해한다."""
    msg = why_not({"applies_to": [STERILE]}, FINISHED, "내용고형제")
    assert "무균" in msg and "완제" in msg
