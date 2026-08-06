# -*- coding: utf-8 -*-
"""레이어를 잘못 고르지 않았는지 검사한다. 신규 (2026-07-14).

## 이 시험이 지키는 것

우리는 기준 시설의 방 라벨을 **임시 레이어에서 읽고 있었다.**

    프로파일:  room_layers: [TEX, TMP_TXT, "11"]

    TXT       방번호 111 + 방이름 173.   <- 진짜 방 라벨 레이어
    TMP_TXT   방번호  94 + 이름 101.     TMP = temporary. 도면 수정 중 남은 임시본.
    TEX       '기존', 'A-402'.            도면 참조 표기. 방 라벨이 아니다.
    11        '0.4/0.75kW 2P'.           모터 사양. 방 라벨이 아니다.

아무 신호도 없었다. 예외도 안 나고 0건도 아니었다. 방이 94개 나왔으니 그럴듯했다.

그 임시 레이어에는 낡은 번호가 남아 있어서 4507 인 방을 4504 로 읽었고,
그걸 보고 "도면에 방번호 중복이 있다"고 **발주처에 물으려 했다.** 도면은 멀쩡했다.

대가:
    - 방 17개(기계실, 계단실, 휴게실)를 통째로 놓쳤다
    - 좌표가 없으니 경계도 못 구한다 -> 문 그래프에서 빠진다 -> ADJ 규칙이 검사조차 못 한다
    - 없는 도면 결함을 발주처에 물을 뻔했다

이런 일이 다시 나면 **소리를 내야 한다.**
"""
from __future__ import annotations

import pytest

ezdxf = pytest.importorskip("ezdxf")

from gxpai.ingest.layer_audit import audit, count_room_numbers, looks_temporary  # noqa: E402

PROFILE = {
    "label_entity_types": ["TEXT", "MTEXT"],
    "floorplan": {
        "room_layers": ["TMP_TXT"],
        "room_no_regex": r"^\((\d{4})\)$",
        "bare_no_regex": r"^\d{4}$",
    },
}


def _doc():
    """진짜 레이어(TXT)에 방번호 5개, 임시 레이어(TMP_TXT)에 2개인 도면."""
    d = ezdxf.new("R2010")
    for lay in ("TXT", "TMP_TXT", "TEX"):
        d.layers.add(lay)
    msp = d.modelspace()
    for i, no in enumerate(["3101", "3102", "3103", "3104", "3105"]):
        msp.add_text(no, dxfattribs={"layer": "TXT"}).set_placement((i * 100, 0))
    for i, no in enumerate(["(3101)", "(3102)"]):
        msp.add_text(no, dxfattribs={"layer": "TMP_TXT"}).set_placement((i * 100, 500))
    msp.add_text("기존", dxfattribs={"layer": "TEX"}).set_placement((0, 900))
    return d


# ── 임시 레이어 이름 판정 ────────────────────────────────────────
@pytest.mark.parametrize("layer,want", [
    ("TMP_TXT", True), ("TEMP_ROOM", True), ("OLD_RM", True),
    ("ROOM-BAK", True), ("임시_방번호", True), ("TEST_LAYER", True),
    ("TXT", False), ("RM", False), ("하니컴패널", False), ("ROOMNUMBER", False),
])
def test_임시_레이어_이름을_알아본다(layer, want):
    assert looks_temporary(layer) is want


# ── 감사 ─────────────────────────────────────────────────────────
def test_더_나은_레이어가_있으면_경고한다():
    """이게 핵심이다.

    우리가 고른 레이어(2개)보다 방번호가 많은 레이어(5개)가 있으면
    레이어를 잘못 골랐을 가능성이 크다. 조용히 넘어가면 안 된다.
    """
    w = audit(_doc(), PROFILE)
    assert any("TXT" in x and "잘못 고른" in x for x in w), \
        "더 많은 방번호를 가진 레이어가 있는데 경고하지 않았다"


def test_임시_레이어를_읽으면_경고한다():
    w = audit(_doc(), PROFILE)
    assert any("임시 레이어처럼 보인다" in x for x in w)


def test_아무것도_없는_레이어를_경고한다():
    """오타이거나 이 도면에 없는 레이어다. 조용히 무시되면 모른다."""
    prof = {**PROFILE, "floorplan": {**PROFILE["floorplan"],
                                     "room_layers": ["TMP_TXT", "없는레이어"]}}
    w = audit(_doc(), prof)
    assert any("방번호도 이름도 없다" in x for x in w)


def test_이름만_담는_레이어를_죽었다고_하지_않는다():
    """★거짓 경고를 냈던 자리다.

    참고도면 프로파일은 `room_layers: [ROOMNUMBER, RoomName]` 인데,
    RoomName 에는 이름만 있고 방번호가 0개다. 그게 정상이다.
    방번호 개수만 보고 "죽은 레이어"라고 경고했다.

    **거짓 경고를 내면 아무도 안 본다.** 방번호도 없고 이름도 없을 때만 죽은 것이다.
    """
    d = ezdxf.new("R2010")
    for lay in ("NUMS", "NAMES"):
        d.layers.add(lay)
    msp = d.modelspace()
    for i, no in enumerate(["3101", "3102"]):
        msp.add_text(no, dxfattribs={"layer": "NUMS"}).set_placement((i * 100, 0))
    for i, nm in enumerate(["타정실", "포장실"]):
        msp.add_text(nm, dxfattribs={"layer": "NAMES"}).set_placement((i * 100, -600))

    prof = {**PROFILE, "floorplan": {**PROFILE["floorplan"],
                                     "room_layers": ["NUMS", "NAMES"]}}
    assert audit(d, prof) == [], "이름만 담는 레이어를 죽었다고 하면 안 된다"


def test_제대로_고르면_조용하다():
    """거짓 경고를 내면 아무도 안 본다."""
    prof = {**PROFILE, "floorplan": {**PROFILE["floorplan"], "room_layers": ["TXT"]}}
    assert audit(_doc(), prof) == []


def test_레이어별로_방번호를_센다():
    n = count_room_numbers(_doc(), r"^\((\d{4})\)$", r"^\d{4}$")
    assert n["TXT"] == 5
    assert n["TMP_TXT"] == 2
    assert "TEX" not in n              # '기존' 은 방번호가 아니다


def test_실도면에서_옛_프로파일의_실수를_잡는다():
    """기준 시설 평면도로 실제 검증. 이 시험이 통과해야 감사가 쓸모 있다."""
    import pathlib

    import yaml
    root = pathlib.Path(__file__).resolve().parents[1]
    dxf = root / "raw/f_1ae3a266/A-201~207 평면도(증축후).dxf"
    prof_path = root / "profiles/osd_hs_2025.yaml"
    if not dxf.exists() or not prof_path.exists():
        pytest.skip("기준 시설 도면이 없다")

    prof = yaml.safe_load(prof_path.read_text(encoding="utf-8"))
    doc = ezdxf.readfile(str(dxf))

    # 지금 프로파일(고친 것)은 조용해야 한다
    assert audit(doc, prof) == [], "고친 프로파일이 경고를 낸다"

    # 옛 프로파일(틀린 것)은 반드시 경고해야 한다
    bad = {**prof, "floorplan": {**prof["floorplan"],
                                 "room_layers": ["TEX", "TMP_TXT", "11"]}}
    w = audit(doc, bad)
    assert len(w) >= 2, f"옛 프로파일의 실수를 못 잡았다: {w}"
    assert any("TXT" in x for x in w)
