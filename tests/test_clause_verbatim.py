# -*- coding: utf-8 -*-
"""새 규칙 4종(COR-001, CNT-002, HAZ-001, HVAC-002)의 **조문 인용이 원문 그대로인가.**

## 왜 이 시험이 있나

법규 활용감사 §8 이 `web/src/data/regulations.ts` 를 법제처 원문과 대조해 보니
**28건 중 상당수가 원문이 아니라 우리가 다시 쓴 문장**이었다. 특히 `VENT-RATE` 는
적용 범위를 "유해물질을 취급하는 작업장"으로 넓혀 놨는데 원문은 "**단일 성분의
유기화합물이 발생하는 작업장**"이다 - **없는 의무를 만들어내는 방향의 오류**다.
요약을 원문이라고 보여 주면 발주처가 그대로 인용했을 때 우리 책임이 된다.

그래서 인용을 사람이 다시 안 읽어도 되게 **기계가 대조한다.**

## 두 가지 함정

1. **CDATA 를 먼저 벗겨야 한다.** `<[^>]+>` 를 먼저 돌리면 `<![CDATA[` 부터 본문 안
   첫 `>` 까지를 통째로 태그로 보고 **조문 본문을 지운다.** 그 버그로 인용 27건 중
   20건이 '못 찾음'이 났던 적이 있다.
2. **법을 가려서 찾아야 한다.** 아무 XML 에서나 `제34조(` 를 찾으면 산지관리법이 걸린다.
   그래서 아래 표는 조각마다 **어느 법령 파일에서 찾을지**를 함께 적는다.

## 대조 방법

공백과 표 괘선(U+2500~U+257F)을 지우고 부분문자열로 본다.
법제처 XML 의 표는 **칸 단위로 줄이 나뉘어** 있어서(복도 너비 표가 그렇다)
문장을 통째로 이으면 다른 칸의 글자가 사이에 끼어든다. 그래서 **칸 단위 조각**으로 댄다.
계산식은 뺐다 - 위첨자가 소실돼 `10⁶` 가 `106` 으로 들어오고 표 괘선이 식 중간에 낀다.
대신 식을 이루는 낱말을 따로 확인한다.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
CORPUS = REPO.parent / "10_법규"
RULES = REPO / "rules" / "gmp_osd_v1.yaml"

CDATA = re.compile(r"<!\[CDATA\[(.*?)\]\]>", re.S)
BOX = re.compile(r"[─-╿\s]+")

건축 = "03_소방_건축/법령_건축물의피난방화구조등의기준에관한규칙.xml"
영 = "03_소방_건축/법령_건축법시행령.xml"
위험물규칙 = "03_소방_건축/법령_위험물안전관리법시행규칙.xml"
위험물법 = "03_소방_건축/법률_위험물안전관리법.xml"
산안 = "03_소방_건축/법령_산업안전보건기준에관한규칙.xml"

# (규칙, 법령파일, 원문 조각). 조각은 **원문에서 그대로 잘라 온 것**이다.
QUOTES = [
    # COR-001 - 복도 유효너비
    ("COR-001", 건축, "영 제48조의 규정에 의하여 건축물에 설치하는 복도의 유효너비는"
                     " 다음 표와 같이 하여야 한다"),
    ("COR-001", 건축, "양옆에 거실이 있는 복도"),
    ("COR-001", 건축, "기타의 복도"),
    ("COR-001", 건축, "당해 층 거실의 바닥면적"),          # 표 칸이 줄로 나뉜다
    ("COR-001", 건축, "합계가 200제곱미터 이상인 경우"),
    ("COR-001", 건축, "1.5미터 이상"),
    ("COR-001", 건축, "1.2미터 이상"),
    # COR-001 의 위임 조문. **용도 제한이 없다**는 것이 이 규칙의 근거다
    ("COR-001", 영, "법 제49조제2항 본문에 따라 연면적 200제곱미터를 초과하는 건축물에"
                    " 설치하는 계단 및 복도는 국토교통부령으로 정하는 기준에 적합해야 한다"),
    # CNT-002 - 직통계단 이격
    ("CNT-002", 건축, "영 제34조제2항에 따라 2개소 이상의 직통계단을 설치하는 경우"),
    ("CNT-002", 건축, "가장 멀리 위치한 직통계단 2개소의 출입구 간의 가장 가까운 직선거리"),
    ("CNT-002", 건축, "건축물 평면의 최대 대각선 거리의 2분의 1 이상으로 할 것"),
    ("CNT-002", 건축, "자동식 소화설비를 설치한 경우에는 3분의 1이상으로 한다"),
    ("CNT-002", 건축, "각 직통계단 간에는 각각 거실과 연결된 복도 등 통로를 설치할 것"),
    # 같은 규칙 제8조제1항의 완화 대상 '공장'은 반도체·디스플레이·이차전지다.
    #   제약공장이 여기 든다고 오독하면 계단 규칙이 통째로 헐거워진다
    ("CNT-002", 건축, "반도체, 디스플레이 패널 및 이차전지를 제조하는 공장"),
    # HAZ-001 - 위험물 옥내저장소
    ("HAZ-001", 위험물법, "지정수량 이상의 위험물을 저장소가 아닌 장소에서 저장하거나"
                         " 제조소등이 아닌 장소에서 취급하여서는 아니된다"),
    ("HAZ-001", 위험물규칙, "저장창고는 위험물의 저장을 전용으로 하는 독립된 건축물로"
                           " 하여야 한다"),
    ("HAZ-001", 위험물규칙, "단층건물로 하고 그 바닥을 지반면보다 높게 하여야 한다"),
    ("HAZ-001", 위험물규칙, "다음의 위험물을 저장하는 창고 : 1,000㎡"),
    ("HAZ-001", 위험물규칙, "제4류 위험물 중 특수인화물, 제1석유류 및 알코올류"),
    ("HAZ-001", 위험물규칙, "가목의 위험물 외의 위험물을 저장하는 창고 : 2,000㎡"),
    # 다층 특례의 단서. 이걸 못 보면 '단층 아님 = 위반'으로 잘못 단정한다
    ("HAZ-001", 위험물규칙, "인화점이 70℃ 미만인 것은 제외한다"),
    # HVAC-002 - 필요환기량
    ("HVAC-002", 산안, "사업주는 단일 성분의 유기화합물이 발생하는 작업장에 전체환기장치를"
                      " 설치하려는 경우에 다음 계산식에 따라 계산한 환기량"),
    ("HVAC-002", 산안, "이상으로 설치하여야 한다"),
    ("HVAC-002", 산안, "유기화합물의 발생이 혼합물질인 경우에는 각각의 환기량을 모두 합한"
                      " 값을 필요환기량으로 적용한다"),
    ("HVAC-002", 산안, "상가작용(相加作用)이 없을 경우에는 필요환기량이 가장 큰 물질의 값을"
                      " 적용한다"),
    ("HVAC-002", 산안, "K=3: 작업장 내의 공기 혼합이 불완전한 경우"),
    ("HVAC-002", 산안, "별표 12 제1호에 따른 물질을 말한다"),
    ("HVAC-002", 산안, "이소프로필 알코올(Isopropyl alcohol; 67-63-0)"),
]

# 계산식은 표 괘선과 위첨자 소실 때문에 통째로 못 댄다. 낱말로 확인한다
FORMULA_TOKENS = ["작업시간 1시간당 필요환기량", "24.1", "비중", "분자량", "노출기준"]


def _required() -> bool:
    return os.environ.get("GXPAI_REQUIRE_LAW_CORPUS") == "1"


def _norm(s: str) -> str:
    return BOX.sub("", s)


def _law_text(rel: str) -> str:
    """법제처 XML -> 정규화 본문. **CDATA 를 먼저 벗긴다.**"""
    p = CORPUS / rel
    if not p.exists():
        why = f"법규 코퍼스가 없다: {p}"
        if _required():
            pytest.fail(f"조문 대조 시험이 돌지 못했다 "
                        f"(GXPAI_REQUIRE_LAW_CORPUS=1): {why}")
        pytest.skip(why)
    s = p.read_text(encoding="utf-8")
    s = CDATA.sub(lambda m: m.group(1), s)      # ① 껍데기 먼저
    s = re.sub(r"<[^>]+>", "\n", s)             # ② 그 다음 태그
    return _norm(s)


@pytest.mark.parametrize("rule_id,rel,quote", QUOTES,
                         ids=[f"{r}:{q[:18]}" for r, _f, q in QUOTES])
def test_인용이_원문_그대로다(rule_id, rel, quote):
    assert _norm(quote) in _law_text(rel), (
        f"{rule_id}: 이 문장이 {rel} 원문에 없다. **우리가 다시 쓴 문장이다** -> {quote}")


def test_계산식_낱말이_원문에_있다():
    body = _law_text(산안)
    for t in FORMULA_TOKENS:
        assert _norm(t) in body, t


def test_에틸알코올은_별표12_제1호에_없다():
    """HVAC-002 의 적용 범위를 가르는 사실. **목록에 없으면 제430조가 안 걸린다.**

    에탄올이 산안규칙 [별표 1] 위험물질에는 품명으로 명시돼 있어서 헷갈리기 쉽다.
    그건 제17조(비상구) 축이다. 두 별표는 목적도 목록도 다르다.
    """
    from gxpai.compliance.checks.hvac_002 import _ANNEX12_CHECKED

    body = _law_text(산안)
    start = body.index(_norm("1. 유기화합물(123종)"))
    end = body.index(_norm("2. 금속류"), start)
    조문 = body[start:end]
    assert _norm("이소프로필 알코올") in 조문
    assert _norm("에틸알코올") not in 조문
    # 코드가 그 사실을 그대로 들고 있는가
    assert _ANNEX12_CHECKED["에틸알코올"] is False
    assert _ANNEX12_CHECKED["이소프로필알코올"] is True


def test_공장이_빠지는_조문은_규칙으로_만들지_않았다():
    """**모르고 만들면 없는 의무를 만들어내는 판정이 된다.**

    반자높이 2.1m 는 위임 조문(영 제50조)이 '공장 … 외의 용도'라 하고,
    채광ㆍ환기 창문은 영 제51조제1항이 주택ㆍ학교ㆍ의료ㆍ숙박으로 용도를 열거한다.
    확인했으니 **안 만드는 것이 정답**이고, 그 판단을 시험으로 굳혀 둔다.
    """
    rules = yaml.safe_load(RULES.read_text(encoding="utf-8"))["rules"]
    # 낱말만으로 막으면 다른 법의 제50조까지 걸린다. **그 조문을 특정해서** 막는다
    금지 = (re.compile(r"반자"), re.compile(r"채광"),
           re.compile(r"(건축법\s*)?시행령\s*제5[01]조"), re.compile(r"영\s*제5[01]조"))
    for r in rules:
        blob = " ".join(str(r.get(k) or "") for k in ("title", "desc", "clause"))
        blob += " " + " ".join(str(v) for v in (r.get("rase") or {}).values())
        for pat in 금지:
            assert not pat.search(blob), (
                f"{r['id']}: 공장이 명시적으로 빠지는 조문({pat.pattern})을 근거로 쓰고 있다")


def test_공장_제외_조문의_원문이_실제로_그렇다():
    """위 시험이 근거로 삼는 사실 자체를 원문에서 확인한다."""
    body = _law_text(영)
    assert _norm("공장, 창고시설, 위험물저장 및 처리시설, 동물 및 식물 관련 시설,"
                 " 자원순환 관련 시설 또는 묘지 관련시설 외의 용도로 쓰는 건축물 거실의"
                 " 반자") in body
    assert _norm("단독주택 및 공동주택의 거실, 교육연구시설 중 학교의 교실, 의료시설의"
                 " 병실 및 숙박시설의 객실") in body


def test_새_규칙은_전부_잠겨_있고_미검수다():
    """컨설턴트ㆍ발주처 확인 전에는 못 켠다. 우리 해석이 들어간 규칙이다."""
    rules = {r["id"]: r for r in yaml.safe_load(RULES.read_text(encoding="utf-8"))["rules"]}
    for rid in ("COR-001", "CNT-002", "HAZ-001", "HVAC-002"):
        r = rules[rid]
        assert r["review"] == "unreviewed", rid
        assert r["config"]["enabled"] is False, rid
        assert set(r["rase"]) == {"requirement", "applicability", "selection", "exception"}


def test_잠긴_규칙은_run_이_아무것도_안_낸다():
    """엔진 게이트와 **이중으로** 막는다. 모듈이 스스로도 확인해야 한다."""
    from gxpai.compliance.checks import cnt_002, cor_001, haz_001, hvac_002

    rules = {r["id"]: r for r in yaml.safe_load(RULES.read_text(encoding="utf-8"))["rules"]}
    for rid, mod in (("COR-001", cor_001), ("CNT-002", cnt_002),
                     ("HAZ-001", haz_001), ("HVAC-002", hvac_002)):
        assert mod.run(None, "run", "fac", rules[rid]) == [], rid
