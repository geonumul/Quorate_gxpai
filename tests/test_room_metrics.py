"""발주처 자료에서 방별 면적·천장고를 읽는 모듈 시험.

**발주처 CSV 를 저장소에 넣지 않는다.** 여기 쓰는 표는 전부 이 시험이
그 자리에서 만든 것이다. 실제 자료는 `90_임시작업` 아래 경로로만 읽는다.
"""
from __future__ import annotations

import pytest

from gxpai.ingest import room_metrics as rm

# 실제 부하계산서와 **열 이름이 같은** 작은 표. 값은 우리가 지은 것이다
LOAD_CSV = """출처,AHU구역,층,방번호,방이름,면적_m2,천정고_m,체적_m3
x.xls,,FL.,RM.NO.,RM. NAME,,,
x.xls,AHU-1,0,103,탈의실(남),8.0,2.7,21.6
x.xls,AHU-1,0,205,과립실,55.0,3.5,192.5
x.xls,AHU-1,0,180,창고,210.0,12.4,2604.0
x.xls,AHU-3,0,202,탈의실(남),6.0,2.7,16.2
"""


def _w(tmp_path, text, name="부하.csv"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8-sig")
    return str(p)


def test_면적_천장고_체적을_읽는다(tmp_path):
    m = rm.load(_w(tmp_path, LOAD_CSV), facility="강릉 내용고형제")
    got = m.get("과립실")
    assert (got.area_m2, got.ceiling_h_m, got.volume_m3) == (55.0, 3.5, 192.5)
    assert m.as_dict()["창고"]["천장고_m"] == 12.4


def test_같은_이름이_둘이면_묶지_않고_알린다(tmp_path):
    """앞서 `갱의실` 이 두 시설에 있어 이름으로 묶었다가 등급이 바뀌었다.

    **묶으면 하나가 조용히 이긴다.** 그것이 도면에 실린다.
    """
    m = rm.load(_w(tmp_path, LOAD_CSV), facility="강릉 내용고형제")
    assert m.get("탈의실(남)") is None          # 8.0 도 6.0 도 안 쓴다
    assert "탈의실(남)" in m.ambiguous
    assert len(m.ambiguous["탈의실(남)"]) == 2
    assert "묶지 않고 뺐다" in " ".join(m.warnings)
    assert "묶지 않았다" in m.why_not("탈의실(남)")


def test_없는_이름은_이유를_말한다(tmp_path):
    """**조용히 None 을 내면 왜 못 붙였는지 아무도 모른다.**"""
    m = rm.load(_w(tmp_path, LOAD_CSV), facility="강릉 내용고형제")
    assert m.get("있지도 않은 방") is None
    assert m.why_not("있지도 않은 방") == "자료에 그 이름이 없다"
    assert m.why_not("과립실") == ""


def test_비슷한_이름을_우리가_같다고_정하지_않는다(tmp_path):
    """`갱의실(남)` 과 `남자갱의실` 을 같다고 하는 순간 지어낸 값이 된다.

    공백만 지운다. 그 이상은 안 한다.
    """
    m = rm.load(_w(tmp_path, LOAD_CSV), facility="강릉 내용고형제")
    assert m.get("과 립 실") is not None       # 공백만 다른 것은 같은 이름
    assert m.get("과립실1") is None
    assert m.get("제1과립실") is None


def test_다른_시설_값이라는_것을_출처에_적는다(tmp_path):
    """부하계산서는 강릉이고 IOQ 는 K사다. **지엘라파 값이 아니다.**"""
    m = rm.load(_w(tmp_path, LOAD_CSV), facility="강릉 내용고형제",
                project="지엘라파")
    assert m.foreign is True
    src = m.get("과립실").source
    assert "강릉 내용고형제" in src and "다른 시설 값이다" in src
    assert any("다른 시설" in w or "그대로 쓰면 안 된다" in w
               for w in m.warnings)


def test_프로젝트를_안_주면_모른다고_한다(tmp_path):
    """**기본값으로 '우리 값이다'를 두지 않는다.** 그것도 지어내는 것이다."""
    m = rm.load(_w(tmp_path, LOAD_CSV), facility="강릉 내용고형제")
    assert m.foreign is None
    assert "확인 안 됐다" in m.get("과립실").source


def test_시설을_안_주면_터진다(tmp_path):
    """어느 시설 값인지 모르는 채로 면적이 도면에 실리면 안 된다."""
    with pytest.raises(ValueError):
        rm.load(_w(tmp_path, LOAD_CSV), facility="")


def test_체적_검산이_어긋나면_잡는다(tmp_path):
    """`체적 = 면적 x 천정고`. 실제 자료는 36줄 전부 맞았다 - 안 맞으면 말한다."""
    bad = LOAD_CSV.replace("55.0,3.5,192.5", "55.0,3.5,999.0")
    m = rm.load(_w(tmp_path, bad), facility="강릉 내용고형제")
    assert m.volume_checked == 4
    assert len(m.volume_mismatch) == 1
    assert "과립실" in m.volume_mismatch[0]


def test_부동소수_꼬리를_어긋남으로_세지_않는다(tmp_path):
    """`11.0 x 2.7 = 29.700000000000003`. 이것을 어긋남으로 세면 거짓 경보다."""
    csv = ("방이름,면적_m2,천정고_m,체적_m3\n"
           "전실,11.0,2.7,29.700000000000003\n")
    m = rm.load(_w(tmp_path, csv), facility="X")
    assert m.volume_checked == 1
    assert m.volume_mismatch == []


def test_볼_것이_없었던_것과_0건을_가른다(tmp_path):
    """IOQ 표에는 체적 칸이 아예 없다. 그 0건은 '다 맞았다'가 아니다."""
    csv = "AHU,방번호,방이름,면적_m2\nA1,P107,갱의실,11.6\n"
    m = rm.load(_w(tmp_path, csv), facility="K사")
    assert m.volume_checked == 0          # **잰 적이 없다**
    assert m.volume_mismatch == []
    assert m.get("갱의실").ceiling_h_m is None   # 없는 것을 지어내지 않는다


def test_머리글_줄을_방으로_세지_않고_센다(tmp_path):
    """표 안에 `RM. NAME` 같은 줄이 섞여 있다. 버리되 **몇 줄 버렸는지 적는다.**"""
    m = rm.load(_w(tmp_path, LOAD_CSV), facility="X")
    assert m.skipped == 1
    assert len(m.rows) == 4


def test_이름_열이_없으면_한_방도_못_읽었다고_말한다(tmp_path):
    csv = "AHU,면적_m2\nA1,10.0\n"
    m = rm.load(_w(tmp_path, csv), facility="X")
    assert m.rows == []
    assert any("한 방도 못 읽었다" in w for w in m.warnings)


def test_CP949_로_와도_읽는다(tmp_path):
    """발주처 자료는 CP949 로 오는 일이 잦다.

    **틀린 인코딩으로 읽으면 이름이 깨진 채로 조용히 안 맞는다** -
    예외도 0건도 아닌 경우다.
    """
    p = tmp_path / "cp949.csv"
    p.write_bytes(LOAD_CSV.encode("cp949"))
    m = rm.load(str(p), facility="X")
    assert m.encoding == "cp949"
    assert m.get("과립실").area_m2 == 55.0


def test_빈_칸과_0을_가른다(tmp_path):
    csv = "방이름,면적_m2,천정고_m\n영실,0,2.7\n빈실,,2.7\n"
    m = rm.load(_w(tmp_path, csv), facility="X")
    assert m.get("영실").area_m2 == 0.0        # 0 은 값이다
    assert m.get("빈실").area_m2 is None       # 빈 칸은 모른다
