# -*- coding: utf-8 -*-
"""한 파일에 평면도가 여러 벌 들어 있는 경우. 신규 (2026-07-24).

## 왜 이걸 잡아야 하나

기준 시설(내용고형제) 평면도는 파일 하나에 도면 한 벌이었다. 그래서 몰랐다.

    04_주사제필러    A-201~204 평면도   방번호 271종이 1,390번   5벌
    06_의료기기필러_A A-201~206 평면도   방번호 222종이 1,332번   6벌
    04_주사제필러    M2-01~12 청정도                            2벌

처음엔 "79장 중 22장이 겹쳤다"고 셌다. **틀렸다.**
모든 레이어를 훑는 바람에 치수 문자('1200', '3000')가 방번호로 끌려 왔다.
방 라벨 레이어로 제한하고 다시 재니 **5장**이다. 겁주는 숫자일수록 더 의심해야 한다.

그대로 넣으면 방 개수와 면적 합계가 그 배수만큼 부풀려진다.
**예외도 안 나고 0건도 아니다. 숫자가 커질 뿐이다.**
"방이 많네, 큰 시설인가 보다" 하고 넘어가기 딱 좋다. 임시 레이어와 같은 종류의 실패다.

## 시행착오 (주석으로 남길 값어치가 있다)

1차, 빈 공간 30m 넘으면 자른다      -> 실제 간격이 25.6m 라 세 벌이 뭉쳤다
2차, 간격을 도면에서 읽어 절반을 쓴다 -> 평면도 폭도 25m 라 **여백이 아예 없었다**
3차, 자를 생각을 버리고 방번호 중복 개수만 센다 -> 이게 맞다

경계를 정확히 그리는 건 여전히 어렵다. 그래서 **못 그리면 못 그린다고 말한다.**
추측한 상자를 내놓지 않는다. 틀린 상자는 없는 것보다 나쁘다.
"""
from __future__ import annotations

import ezdxf

from gxpai.ingest import sheet_split

PROFILE = {
    "floorplan": {"room_no_regex": r"^\(?(\d{3,4})\)?$"},
    "label_entity_types": ["TEXT", "MTEXT"],
}
RX = PROFILE["floorplan"]["room_no_regex"]


def _doc(points):
    """(문자열, x, y) 목록으로 최소 DXF 를 만든다."""
    doc = ezdxf.new()
    doc.layers.add("RM")
    msp = doc.modelspace()
    for s, x, y in points:
        msp.add_text(s, dxfattribs={"layer": "RM", "insert": (x, y)})
    return doc


def _tiled(rooms, offsets):
    """방 목록을 offsets 만큼 평행이동해 여러 벌 만든다."""
    return [(no, x + dx, y + dy) for dx, dy in offsets for no, x, y in rooms]


ROOMS = [("2001", 0, 0), ("2002", 5_000, 0), ("2003", 0, 5_000),
         ("2004", 5_000, 5_000), ("2005", 10_000, 0)]


def test_한벌이면_경고하지_않는다():
    assert sheet_split.audit(_doc(_tiled(ROOMS, [(0, 0)])), PROFILE) == []


def test_세벌이면_세벌이라고_말한다():
    doc = _doc(_tiled(ROOMS, [(0, 0), (25_600, 0), (51_200, 0)]))
    assert sheet_split.copy_count(
        sheet_split.collect_room_points(doc, RX)) == 3
    warn = sheet_split.audit(doc, PROFILE)
    assert warn and "3벌" in warn[0]


def test_여백이_없어도_잡는다():
    """2차 시도가 여기서 죽었다.

    평면도 폭이 10,000 인데 간격도 10,000 이면 벌이 **맞붙는다.**
    x 로 투영하면 빈 공간이 하나도 없어서 어떤 gap 을 줘도 못 자른다.
    중복 개수를 세는 방식은 여백과 무관하다.
    """
    doc = _doc(_tiled(ROOMS, [(0, 0), (10_000, 0), (20_000, 0)]))
    warn = sheet_split.audit(doc, PROFILE)
    assert warn and "3벌" in warn[0]


def test_층이_다르면_사본이_아니다():
    """3층과 4층을 한 파일에 담은 것은 정상이다. 방번호가 다르니 중복이 아니다.

    이걸 사본으로 오해하면 멀쩡한 층을 통째로 버린다.
    """
    f3 = [("3001", 0, 0), ("3002", 5_000, 0), ("3003", 0, 5_000)]
    f4 = [("4001", 25_600, 0), ("4002", 30_600, 0), ("4003", 25_600, 5_000)]
    assert sheet_split.audit(_doc([(n, x, y) for n, x, y in f3 + f4]), PROFILE) == []


def test_상자_밖에_남는_방을_반드시_말한다():
    """벌마다 있고 없고가 다른 방은 어느 벌인지 못 가려 상자에서 빠진다.

    그 상자를 그대로 쓰면 그 방들이 **소리 없이 사라진다.**
    임시 레이어 때 방 17개를 놓친 것과 같은 일이다. 그때도 아무 신호가 없었다.
    """
    pts = _tiled(ROOMS, [(0, 0), (25_600, 0)])
    pts += [("29" + str(i).zfill(2), 12_000 + i * 400, 2_000) for i in range(20)]
    body = " ".join(sheet_split.audit(_doc(pts), PROFILE))
    assert "2벌" in body
    assert "안 드는 방번호가 20종" in body
    assert "소리 없이 빠진다" in body


def test_우연한_번호_재사용에는_경고하지_않는다():
    """기준 시설에 기존동, 증축동 사이 번호 재사용이 4건 있다. 그건 사본이 아니다.

    사본이면 여러 방이 **똑같은 이동 벡터**를 공유한다. 재사용은 제각각이다.
    이 구분이 없으면 멀쩡한 도면마다 거짓 경고가 뜨고, 그러면 아무도 안 읽는다.
    """
    pts = [(f"2{i:03d}", i * 3_000, 0) for i in range(40)]
    # 번호 4개가 엉뚱한 자리에서 다시 쓰였다. 이동 거리가 다 다르다
    pts += [("2001", 200_000, 0), ("2002", 137_000, 40_000),
            ("2003", 88_000, 91_000), ("2004", 310_000, 17_000)]
    assert sheet_split.audit(_doc(pts), PROFILE) == []


def test_깨끗한_격자면_상자를_내놓는다():
    doc = _doc(_tiled(ROOMS, [(0, 0), (25_600, 0)]))
    warn = sheet_split.audit(doc, PROFILE)
    body = " ".join(warn)
    assert "sheet.bbox" in body and "벌 0" in body and "벌 1" in body


def test_bbox_거르개():
    prof = dict(PROFILE, sheet={"bbox": [0, 0, 10_000, 10_000]})
    keep = sheet_split.in_bbox(prof)
    assert keep(5_000, 5_000)
    assert not keep(25_600, 0)
    # bbox 가 없으면 전부 통과. 기존 시설이 안 깨져야 한다
    assert sheet_split.in_bbox(PROFILE)(999_999, -999_999)
