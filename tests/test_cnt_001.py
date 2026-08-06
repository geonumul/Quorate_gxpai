"""CNT-001 직통계단 개수. **우리 규칙에 개수를 세는 것이 하나도 없었다.**"""
from __future__ import annotations

from dataclasses import dataclass

from gxpai.compliance.checks.cnt_001 import evaluate


@dataclass
class R:
    room_no: str
    name: str
    floor: str | None = None
    area_m2: float | None = None


def _rooms(floor, area_each, n=4, stairs=0):
    out = [R(f"{floor}{i}", f"작업실{i}", floor, area_each) for i in range(n)]
    out += [R(f"ST{floor}{i}", f"피난계단{i}", floor, 12.0) for i in range(stairs)]
    return out


def test_3층_400제곱미터_이상은_계단_2개소():
    v = evaluate(_rooms("3F", 150.0, 4, stairs=1), {})
    assert [x for x in v if x.get("severity") == "critical"]
    assert "2개소 이상" in v[0]["message"]
    assert "제34조 2항" in v[0]["clause"]


def test_계단이_둘이면_통과():
    assert evaluate(_rooms("3F", 150.0, 4, stairs=2), {}) == []


def test_문턱_아래면_의무가_없다():
    """400㎡ 미만이면 계단 하나여도 조문 대상이 아니다."""
    assert evaluate(_rooms("3F", 50.0, 4, stairs=1), {}) == []


def test_지하층은_200제곱미터다():
    """조문 5호. 지상보다 문턱이 낮다."""
    assert evaluate(_rooms("B1", 60.0, 4, stairs=1), {})     # 240㎡ > 200
    assert evaluate(_rooms("B1", 40.0, 4, stairs=1), {}) == []  # 160㎡ < 200


def test_1층과_2층은_대상이_아니다():
    """조문이 **피난층 외의 층**, 그리고 4호는 **3층 이상**이라고 못박았다."""
    assert evaluate(_rooms("1F", 500.0, 4, stairs=0), {}) == []
    assert evaluate(_rooms("2F", 500.0, 4, stairs=0), {}) == []


def test_복도와_기계실은_거실이_아니다():
    """면적 합계에 넣으면 문턱을 잘못 넘긴다."""
    rooms = [R("A", "복도", "3F", 500.0), R("B", "기계실", "3F", 500.0),
             R("C", "작업실", "3F", 50.0), R("ST", "피난계단", "3F", 12.0)]
    assert evaluate(rooms, {}) == []          # 거실은 50㎡ 뿐이다


def test_층을_모르면_판정하지_않는다():
    """**0건은 통과처럼 보인다.** 못 했다고 말해야 한다."""
    v = evaluate([R("A", "작업실", None, 500.0)], {})
    assert v[0]["판정"] == "못 함"
    assert "통과한 것이 아니다" in v[0]["이유"]


def test_면적을_모르면_판정하지_않는다():
    v = evaluate([R("A", "작업실", "3F", None), R("ST", "피난계단", "3F", 12.0)], {})
    assert v[0]["판정"] == "못 함"
    assert "면적을 모른다" in v[0]["이유"]


def test_층을_모르는_방이_섞이면_적어준다():
    """면적 합계가 실제보다 작게 나오므로 **문턱을 넘는데 안 넘은 것으로 볼 수 있다.**"""
    rooms = _rooms("3F", 150.0, 4, stairs=2) + [R("X", "작업실X", None, 100.0)]
    v = evaluate(rooms, {})
    assert any(x.get("severity") == "info" and "작게 나온다" in x["이유"] for x in v)


def test_계단_이름을_여러_표기로_잡는다():
    for nm in ("피난계단1", "특별피난계단", "STAIR-1", "계단실"):
        rooms = [R("A", "작업실", "3F", 500.0), R("S1", nm, "3F", 12.0),
                 R("S2", "피난계단2", "3F", 12.0)]
        assert evaluate(rooms, {}) == [], nm
