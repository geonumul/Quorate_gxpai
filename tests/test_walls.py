# -*- coding: utf-8 -*-
"""벽체 타입 일람 - **빈칸을 채우지 않는 것**이 이 모듈의 요점이다.

발주처 특기시방서 두 장에서 값을 옮겨 왔다. 그런데 **그라스울 두께가 없다** -
시방서가 "판넬두께는 참조용 - 도면참조" 라고 적었다.
없는 값을 채우면 일람표는 예뻐지지만 시공사가 그 숫자로 발주한다.
"""
from __future__ import annotations

from dataclasses import dataclass

from gxpai.generate import walls


@dataclass(frozen=True)
class R:
    room_no: str
    name: str = ""
    grade: str | None = None


def test_청정과_비청정을_가른다():
    s = walls.build([R("101", "충전실", "C"), R("102", "복도", "D"),
                     R("103", "기계실", "NC"), R("104", "창고", "UC")])
    codes = {t.code: t for t in s.types}
    assert set(codes) == {"W1", "W2"}
    assert set(codes["W1"].rooms) == {"101", "102"}
    assert set(codes["W2"].rooms) == {"103", "104"}


def test_그라스울_두께는_비어_있다():
    """시방서가 '도면참조'라 했다. **짐작으로 채우면 안 된다.**"""
    s = walls.build([R("103", "기계실", "NC")])
    w2 = next(t for t in s.types if t.code == "W2")
    assert w2.thickness_mm is None
    assert any("도면참조" in w for w in s.warnings)


def test_빈칸이_있으면_완성이_아니다():
    """`complete` 가 True 면 '일람표 냈다'고 말할 수 있다. 두께가 비면 아니다."""
    s = walls.build([R("103", "기계실", "NC")])
    assert not s.complete
    # 청정구역만 있으면 두께 50 이 다 차서 완성이다
    s2 = walls.build([R("101", "충전실", "C")])
    assert s2.complete


def test_등급을_모르는_방을_비청정으로_밀어넣지_않는다():
    """**조용히 W2 로 넣으면 청정구역에 값싼 판넬이 들어간다.**"""
    s = walls.build([R("101", "충전실", "C"), R("999", "미상실", None)])
    assert s.unassigned == ["999"]
    for t in s.types:
        assert "999" not in t.rooms
    assert not s.complete


def test_프로파일이_주면_그것이_이긴다():
    cfg = {"wall_types": [{"code": "WT-01", "두께_mm": 150.0,
                           "심재": "64K 그라스울", "rooms": ["101"]}]}
    s = walls.build([R("101", "충전실", "C")], cfg)
    assert len(s.types) == 1
    t = s.types[0]
    assert t.code == "WT-01" and t.basis == "client" and t.thickness_mm == 150.0


def test_시방서_값이_그대로_실려_있다():
    """숫자가 바뀌면 시험이 잡는다. 출처 없는 숫자를 못 넣게 한다."""
    assert walls.CLEAN_PANEL["두께_mm"] == 50.0
    assert walls.CLEAN_PANEL["강판두께_mm"] == 0.6
    assert walls.CLEAN_PANEL["문짝두께_mm"] == 40.0
    assert "50R" in walls.CLEAN_PANEL["코너"]
    assert walls.FIRE_PANEL["심재밀도_kgm3"] == 48.0
    assert walls.FIRE_PANEL["강판두께_mm"] == 0.5
    assert walls.FIRE_PANEL["난연등급"] == "불연(난연 1급)"
    for d in (walls.CLEAN_PANEL, walls.FIRE_PANEL):
        assert "특기시방서" in d["출처"]


def test_방이_없으면_빈_일람표다():
    s = walls.build([])
    assert s.types == [] and s.unassigned == [] and s.complete


# ─────────────────────────────────────────────────────────────────────
# 2026-07-31. **단면도 13장이 시방서를 뒷받침한다.**
#
# 청정 내벽 t50 은 시설 5곳(03·08·10·11·15)에서 나왔다. 시방서와 같다.
# 외벽은 100~260 으로 흩어진다 - 그래서 비워 둔 것이 옳았다.
# ─────────────────────────────────────────────────────────────────────

def test_외벽_두께를_채우면_안_된다():
    """단면도에서 100·125·150·200·250·260 이 나왔다. **하나를 고를 수 없다.**

    시방서도 "판넬두께는 참조용 - 도면참조" 라고 적었다.
    누군가 `FIRE_PANEL["두께_mm"]` 에 숫자를 넣으면 이 시험이 잡는다.
    """
    assert walls.FIRE_PANEL["두께_mm"] is None


def test_청정벽_50은_근거가_둘이다():
    """시방서(제 02 장) + 단면도 5개 시설. 바뀌면 잡는다."""
    assert walls.CLEAN_PANEL["두께_mm"] == 50.0


def test_외벽만_있는_일람표는_완성이_아니다():
    """W2 두께가 비어 있으니 `complete` 가 False 여야 한다.

    빈칸을 숨기고 '일람표 냈다'고 하면 시공사가 그 숫자로 발주한다.
    """
    s = walls.build([R("901", "기계실", "NC"), R("902", "창고", "UC")])
    assert not s.complete
    assert all(t.thickness_mm is None for t in s.types if t.code == "W2")
