"""인터락 추출기의 **호(ARC)** 처리 회귀 시험. (2026-07-30)

## 왜 호를 쓰나

레이어 전수 조사에서 인터락 레이어의 엔티티 구성이 다섯 도면에서 같은 비를 보였다.

    07_의료기기필러_B  M1-11~16 장비 배치도   CIRCLE:156, ARC:80
    08_C            M2-01~18 청정도        CIRCLE:158, ARC:81
    신규_지엘라파      Layout-R16(OSD)       CIRCLE: 92, ARC:46
    신규_지엘라파      Layout-R7(시험실)      CIRCLE: 14, ARC: 7

**CIRCLE = ARC x 2.** 원 두 개(문 두 짝)를 호 하나가 잇는다.
그러니 인터락 개수는 호 개수이고, `circle_cluster_mm`(거리 짐작)은 필요 없다.

깨뜨리면 안 되는 것
  참고도면의 `u-interlock` 2점 선 24개는 그대로 24건이어야 한다(기준값 불변).
"""
from __future__ import annotations

import math

import ezdxf

from gxpai.ingest.extractors.interlock import InterlockExtractor

PROFILE = {"interlock": {"layers": ["인터락"]}}


def _doc_with_arcs(n: int, cluster_gap: float = 5000.0):
    """호 n 개 + 그 양 끝의 원 2n 개를 만든다. 실제 도면 구성을 흉내낸다."""
    doc = ezdxf.new()
    doc.layers.add("인터락")
    msp = doc.modelspace()
    for i in range(n):
        cx, cy, r = i * cluster_gap, 0.0, 500.0
        msp.add_arc(center=(cx, cy), radius=r, start_angle=0, end_angle=180,
                    dxfattribs={"layer": "인터락"})
        for ang in (0, 180):
            px = cx + r * math.cos(math.radians(ang))
            py = cy + r * math.sin(math.radians(ang))
            msp.add_circle((px, py), 50, dxfattribs={"layer": "인터락"})
    return doc


def test_호_개수가_인터락_개수다():
    got = InterlockExtractor().extract(_doc_with_arcs(7), PROFILE)
    assert len(got) == 7
    assert all(r.payload["symbol"] == "arc" for r in got)
    assert all(r.payload["n_doors"] == 2 for r in got)


def test_호가_있으면_원을_다시_세지_않는다():
    """원은 그 호가 잇는 문이다. 둘 다 세면 인터락이 두 배가 된다.

    `circle_cluster_mm` 을 줘도 호가 이겨야 한다.
    """
    prof = {"interlock": {"layers": ["인터락"], "circle_cluster_mm": 3000}}
    got = InterlockExtractor().extract(_doc_with_arcs(7), prof)
    assert len(got) == 7            # 7 + 클러스터 7 = 14 가 아니다


def test_귀속_좌표는_양_끝점의_중점이다():
    """참고도면의 2점 선이 중점을 쓴다. 방 귀속이 일관되어야 한다.

    호의 중심(center)이 아니다 - 반원이면 중심과 중점이 같지만
    작은 호에서는 크게 다르다.
    """
    doc = ezdxf.new()
    doc.layers.add("인터락")
    # 0~90도 호. 끝점 (1000,0) 과 (0,1000). 중점은 (500,500).
    doc.modelspace().add_arc(center=(0, 0), radius=1000,
                             start_angle=0, end_angle=90,
                             dxfattribs={"layer": "인터락"})
    got = InterlockExtractor().extract(doc, PROFILE)
    assert len(got) == 1
    p = got[0].payload
    assert (round(p["x"]), round(p["y"])) == (500, 500)
    assert p["door_a"] == [1000.0, 0.0]
    assert p["door_b"] == [0.0, 1000.0]


def test_두_문의_위치를_남긴다():
    got = InterlockExtractor().extract(_doc_with_arcs(3), PROFILE)
    for r in got:
        a, b = r.payload["door_a"], r.payload["door_b"]
        assert math.dist(a, b) > 0        # 두 문이 서로 다른 자리다


def test_블록_안의_호도_읽는다():
    """인터락 기호가 블록 안에 있는 도면이 있다(화장품에서 당했다)."""
    doc = ezdxf.new()
    doc.layers.add("인터락")
    blk = doc.blocks.new("ITL")
    blk.add_arc(center=(0, 0), radius=500, start_angle=0, end_angle=180,
                dxfattribs={"layer": "인터락"})
    doc.modelspace().add_blockref("ITL", (10_000, 20_000),
                                  dxfattribs={"layer": "인터락"})
    got = InterlockExtractor().extract(doc, PROFILE)
    arcs = [r for r in got if r.payload.get("symbol") == "arc"]
    assert len(arcs) == 1
    # 블록 삽입점이 반영돼야 한다
    assert (round(arcs[0].payload["x"]), round(arcs[0].payload["y"])) == (10_000, 20_000)


def test_호가_없으면_원_클러스터링으로_폴백():
    """화장품·참고도면처럼 호가 없는 도면이 있다."""
    doc = ezdxf.new()
    doc.layers.add("인터락")
    msp = doc.modelspace()
    for p in [(0, 0), (400, 0), (20_000, 0), (20_400, 0)]:
        msp.add_circle(p, 50, dxfattribs={"layer": "인터락"})
    prof = {"interlock": {"layers": ["인터락"], "circle_cluster_mm": 1000}}
    got = InterlockExtractor().extract(doc, prof)
    assert len(got) == 2                  # 두 무리
    assert all(r.payload.get("symbol") != "arc" for r in got)


def test_클러스터_설정이_없으면_원은_버린다():
    """짐작 없이 원만 있으면 판정 재료가 아니다. 조용히 개수를 부풀리지 않는다."""
    doc = ezdxf.new()
    doc.layers.add("인터락")
    for p in [(0, 0), (400, 0)]:
        doc.modelspace().add_circle(p, 50, dxfattribs={"layer": "인터락"})
    assert InterlockExtractor().extract(doc, PROFILE) == []


def test_2점_선은_예전대로_한_건이다():
    """참고도면 방식. 기준값 24건이 흔들리면 안 된다."""
    doc = ezdxf.new()
    doc.layers.add("u-interlock")
    msp = doc.modelspace()
    for i in range(24):
        msp.add_lwpolyline([(i * 1000, 0), (i * 1000 + 800, 0)],
                           dxfattribs={"layer": "u-interlock"})
    got = InterlockExtractor().extract(
        doc, {"interlock": {"layers": ["u-interlock"]}})
    assert len(got) == 24
    assert all(r.payload.get("symbol") != "arc" for r in got)
