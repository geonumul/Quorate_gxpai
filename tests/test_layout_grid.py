"""격자 배치 시험 - CSP 앞의 첫 배치기.

이 배치기는 **동선도 등급 순서도 고려하지 않는다.** 자기검증이 위반을 내는 것이
정상이고, 그 위반 목록이 곧 CSP 가 풀어야 할 제약 목록이다.
그래서 시험은 "잘 배치했나"가 아니라 **"약속한 대로 계산했나"** 를 본다.
"""
from __future__ import annotations

from gxpai.generate.layout_grid import ASPECT, area_for, layout
from gxpai.ingest.questionnaire import SpecRoom


def R(name, process="", grade="D", needed=True, **attrs):
    return SpecRoom(name=name, process=process, grade=grade, needed=needed,
                    section="가공정", attrs=attrs)


def test_공정으로_기본면적을_고른다():
    a, src = area_for(R("타정실 1", "타정"))
    assert a == 30.0
    assert "타정" in src


def test_공정을_모르면_기본값을_쓴다():
    a, src = area_for(R("이상한방", "알수없음"))
    assert a == 20.0
    assert src == "기본값"


def test_인원수가_있으면_더한다():
    """갱의실은 사람 수가 규모를 정한다."""
    a, src = area_for(R("갱의실(여)", "갱의", capacity_persons=20))
    assert a == 14.0 + 0.6 * 20
    assert src.endswith("+인원수")


def test_장비수량이_2_이상이면_곱한다():
    a, src = area_for(R("타정실", "타정", equipment_count=2))
    assert a == 60.0
    assert src.endswith("+장비수량")


def test_장비수량_1은_곱하지_않는다():
    """1 을 곱해도 같지만, 근거 문자열이 달라지면 사람이 오해한다."""
    a, src = area_for(R("타정실", "타정", equipment_count=1))
    assert a == 30.0
    assert not src.endswith("+장비수량")


def test_보관량이_있으면_더한다():
    a, src = area_for(R("반제품 보관실", "보관", storage_count=50))
    assert a == 30.0 + 1.5 * 50
    assert src.endswith("+보관량")


def test_방_이름으로도_공정을_찾는다():
    """`공정` 칸이 비어 있는 행이 있다(질의서에 `-` 로 된 것)."""
    a, src = area_for(R("포장사무실", ""))
    assert a == BASE_SAMPLE
    assert "사무" in src or "포장" in src


BASE_SAMPLE = area_for(R("포장사무실", ""))[0]     # 위 시험이 쓰는 기준값


def test_필요하지_않은_방은_그리지_않는다():
    rooms = [R("쓰는방"), R("안쓰는방", needed=False)]
    got = layout(rooms)
    assert [s.name for s in got] == ["쓰는방"]
    # 켜면 그린다
    assert len(layout(rooms, include_unneeded=True)) == 2


def test_방이_겹치지_않는다():
    """격자라도 겹치면 도면이 아니다."""
    rooms = [R(f"방{i}", "타정") for i in range(8)]
    got = layout(rooms, band_width_mm=30_000.0)

    def box(s):
        xs = [p[0] for p in s.polygon]
        ys = [p[1] for p in s.polygon]
        return min(xs), min(ys), max(xs), max(ys)

    for i in range(len(got)):
        for j in range(i + 1, len(got)):
            ax0, ay0, ax1, ay1 = box(got[i])
            bx0, by0, bx1, by1 = box(got[j])
            overlap = (min(ax1, bx1) - max(ax0, bx0) > 1.0
                       and min(ay1, by1) - max(ay0, by0) > 1.0)
            assert not overlap, f"{got[i].name} 과 {got[j].name} 이 겹친다"


def test_띠_너비를_넘으면_줄을_바꾼다():
    rooms = [R(f"방{i}", "타정") for i in range(6)]
    got = layout(rooms, band_width_mm=15_000.0)
    ys = {round(min(p[1] for p in s.polygon)) for s in got}
    assert len(ys) > 1          # 여러 줄로 나뉘었다


def test_구역이_다르면_띠를_나눈다():
    rooms = [SpecRoom(name="가방", process="타정", grade="D", needed=True,
                      section="가공정"),
             SpecRoom(name="나방", process="타정", grade="D", needed=True,
                      section="나공정")]
    got = layout(rooms)
    y0 = min(p[1] for p in got[0].polygon)
    y1 = min(p[1] for p in got[1].polygon)
    assert y1 > y0 + 1000.0     # 구역 사이가 벌어져 있다


def test_가로세로_비를_지킨다():
    got = layout([R("방", "타정")])[0]
    xs = [p[0] for p in got.polygon]
    ys = [p[1] for p in got.polygon]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    assert abs(w / h - ASPECT) < 1e-6


def test_면적_근거를_들고_다닌다():
    """추정이라는 것을 잃지 않는다."""
    got = layout([R("갱의실", "갱의", capacity_persons=10)])[0]
    assert getattr(got, "area_source", "").endswith("+인원수")
    assert getattr(got, "area_m2_est", 0) == 20.0     # 14 + 0.6*10


def test_등급이_없는_방도_배치한다():
    """샤워실은 청정도가 `-` 다. 배치는 하고 채움만 안 한다."""
    got = layout([SpecRoom(name="샤워실", process="샤워", grade=None,
                           needed=True, section="가공정")])
    assert len(got) == 1
    assert got[0].grade is None
