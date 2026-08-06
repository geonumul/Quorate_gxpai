# -*- coding: utf-8 -*-
"""SEP-001 - **범주로 판단하면 36건이 거짓 위반이 된다.**

식약처 목록 원본이 직접 경고한다.

> "★범주로 판단하지 말 것: 타목시펜·아나스트로졸 등 호르몬 관련 항암제가 '비대상'이다."

그리고 또 하나.

> "목록에 없는 성분 = '분리 불필요'가 아니라 **미검토**."
"""
from __future__ import annotations

from gxpai.compliance import separation
from gxpai.compliance.checks import sep_001

ON = {"enabled": True}


def test_분리대상은_잡는다():
    v = sep_001.evaluate({**ON, "components": ["독소루비신"]})
    assert len(v) == 1 and v[0]["severity"] == "critical"
    assert "시행규칙 제2조" in v[0]["evidence"]["근거조문"]


def test_항암제라고_다_분리대상이_아니다():
    """**이 시험이 규칙의 존재 이유다.** 비대상 36건이 거의 다 항암제다."""
    for c in ("타목시펜", "아나스트로졸", "이매티닙메실산염", "게피티니브",
              "레트로졸", "엔잘루타마이드"):
        assert separation.classify(c)[0] == separation.NOT_NEEDED, c
        assert sep_001.evaluate({**ON, "components": [c]}) == []


def test_목록에_없으면_판정_못_함이지_통과가_아니다():
    """`unknown` 을 `not_needed` 로 다루면 분리해야 하는 시설을 놓친다."""
    assert separation.classify("아세트아미노펜")[0] == separation.UNKNOWN
    v = sep_001.evaluate({**ON, "components": ["아세트아미노펜"]})
    assert len(v) == 1
    assert v[0]["severity"] == "blocked"        # 위반이 아니라 판정 못 함
    assert "미검토" in v[0]["message"]
    assert v[0]["evidence"]["판정"] == "못 함"


def test_분리를_선언하면_위반이_아니다():
    cfg = {**ON, "components": ["독소루비신"], "separated_workshop": True}
    assert sep_001.evaluate(cfg) == []


def test_영문_이름도_맞춘다():
    assert separation.classify("Doxorubicin")[0] == separation.REQUIRED
    assert separation.classify("Tamoxifen")[0] == separation.NOT_NEEDED
    # 대소문자·공백·하이픈은 무시한다
    assert separation.classify("  mitomycin  c ")[0] == separation.REQUIRED


def test_염_이름을_떼지_않는다():
    """`이리노테칸염산염` 에서 염산염을 떼면 목록의 다른 항목과 헷갈린다."""
    assert separation.classify("이리노테칸염산염")[0] == separation.REQUIRED
    # 염을 뗀 이름은 목록에 없으므로 **미검토**여야 한다. 임의로 맞추지 않는다
    assert separation.classify("이리노테칸")[0] == separation.UNKNOWN


def test_성분을_모르면_판정하지_않는다():
    assert sep_001.evaluate(ON) == []
    assert sep_001.evaluate({**ON, "components": []}) == []
    assert sep_001.evaluate({"components": ["독소루비신"]}) == []   # 꺼져 있다


def test_목록_크기가_바뀌면_잡는다():
    """식약처가 목록을 갱신하면 이 수가 바뀐다. **모르고 지나가면 안 된다.**"""
    got = separation.screen(["독소루비신", "타목시펜", "아세트아미노펜"])
    assert len(got[separation.REQUIRED]) == 1
    assert len(got[separation.NOT_NEEDED]) == 1
    assert len(got[separation.UNKNOWN]) == 1
    m = separation.meta()
    assert "2021-05-24" in m["출처"]
    assert any("범주로 판단하지 말 것" in s for s in m["주의"])
