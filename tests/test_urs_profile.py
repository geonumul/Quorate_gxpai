"""발주처 URS 에서 읽은 값. **우리 제안값이 아니다.**

`0728 추가분/2. URS/사용자 요구 규격서(시공사 전달)_20210504.docx` 를
우리 docx 파서로 읽어 만든 프로파일. **자료가 이미 우리 손에 있었다** -
발주처에 물어야 한다고 적어 뒀던 값들이다.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from gxpai.compliance.checks.pres_002 import evaluate
from gxpai.core.profile import load

ROOT = Path(__file__).resolve().parent.parent / "profiles"
RANK = {"A": 5, "B": 4, "C": 3, "D": 2, "CNC": 1, "NC": 0}


@dataclass
class _A:
    a: str = "X"
    b: str = "Y"
    via_door: bool = True


@dataclass
class _V:
    room_no: str
    name: str = ""
    grade: str = "D"
    pressure_pa: float = 0.0
    regime: str | None = None
    regime_source: str | None = None
    grade_source: str | None = None


def test_URS_프로파일이_읽힌다():
    p = load(ROOT / "koru_urs_v1.json")
    assert p.missing() == [], p.missing()
    assert "요구규격서" in p.note and "제안값이 아니다" in p.note


def test_환기횟수가_우리_제안값과_다르다():
    """우리 C=35, D=22. **URS 는 C=30, D=20 이다.**"""
    from gxpai.generate.assign import DESIGN_ACH

    p = load(ROOT / "koru_urs_v1.json")
    assert p.design_ach["C"] == 30.0 != DESIGN_ACH["C"]
    assert p.design_ach["D"] == 20.0 != DESIGN_ACH["D"]


def test_온습도가_등급마다_다르다():
    """우리는 무균/일반 둘로만 나눴다. **URS 는 등급별이다.**"""
    p = load(ROOT / "koru_urs_v1.json")
    assert p.conditions["C"]["온도"] == "15~25℃"
    assert p.conditions["CNC"]["온도"] == "1~30℃"
    assert p.conditions["CNC"]["습도"] is None      # 표3 에 `N/A`


def test_동일_등급_동압을_기본은_통과시킨다():
    """1068·1089 도면 주기 근거 - `동일 청정도 내 구획은 동압 설정 가능`."""
    rooms = [_V("X", "칭량실", "D", 15.0), _V("Y", "혼합실", "D", 15.0)]
    cfg = {"grade_rank": RANK, "diff_grade_pa": [10, 15],
           "same_grade_equal_ok": True, "grade_floor": "D"}
    assert evaluate([_A()], rooms, cfg) == []


def test_URS_는_동압을_위반으로_잡는다():
    """**표4 - 동일 청정도 6 Pa 이상.** 우리 기본이 이 발주처에선 거짓 통과다."""
    p = load(ROOT / "koru_urs_v1.json")
    rooms = [_V("X", "칭량실", "D", 15.0), _V("Y", "혼합실", "D", 15.0)]
    cfg = {**p.to_rule_cfg()["PRES-002"], "grade_floor": "D"}
    v = evaluate([_A()], rooms, cfg)
    assert len(v) == 1
    assert "동일 등급" in v[0]["message"]


def test_하한을_주면_동압_면제가_무효다():
    """**숫자가 이긴다.** 발주처가 하한을 준 쪽이 더 구체적이다."""
    rooms = [_V("X", "칭량실", "D", 15.0), _V("Y", "혼합실", "D", 15.0)]
    cfg = {"grade_rank": RANK, "same_grade_min_pa": 6,
           "same_grade_equal_ok": True,          # 둘 다 줘도
           "grade_floor": "D"}
    assert evaluate([_A()], rooms, cfg)          # 하한이 이긴다


def test_하한을_넘으면_통과():
    rooms = [_V("X", "칭량실", "D", 21.0), _V("Y", "혼합실", "D", 15.0)]
    cfg = {"grade_rank": RANK, "same_grade_min_pa": 6, "grade_floor": "D"}
    assert evaluate([_A()], rooms, cfg) == []


def test_UC_등급이_있다():
    """표3 에 `UC` 가 있다. 우리 등급표엔 없던 것이다."""
    p = load(ROOT / "koru_urs_v1.json")
    assert "UC" in p.grade_rank
