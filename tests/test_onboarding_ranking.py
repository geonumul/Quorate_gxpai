# -*- coding: utf-8 -*-
"""온보딩 도구가 **정답을 위로 올리는지** 확인한다. 신규 (2026-07-14).

## 왜 이 시험이 있나

우리는 기준 시설 프로파일을 **손으로 썼고, 틀렸다.**
방 라벨을 임시 레이어(TMP_TXT)에서 읽고 있었다.

그런데 온보딩 도구를 그 도면에 돌려 보니:

    방번호 1순위 = TXT              <- 처음부터 맞는 레이어를 골랐다
    임시레이어 주의 = ['TMP_TXT']    <- 우리가 빠진 함정을 짚어냈다

**이 도구가 있었으면 그 실수를 안 했다.**
그러니 이 도구의 정확도는 지켜야 할 성질이다. 시험으로 못 박는다.

## 지키는 것

정답을 아는 도면 두 장(기준 시설, 참고도면)에서 온보딩이 **정답을 상위에 올리는가.**
1순위를 강요하지는 않는다 - 도구는 후보를 보여주고 사람이 고르는 물건이다.
다만 **정답이 목록에 없거나 한참 아래면** 도구가 쓸모없다.
"""
from __future__ import annotations

import pathlib

import pytest

ezdxf = pytest.importorskip("ezdxf")

from gxpai.ingest.office_profile import _is_system_layer, analyze  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]

CASES = [
    pytest.param(
        "raw/f_1ae3a266/A-201~207 평면도(증축후).dxf",
        {"wall": {"하니컴패널", "B-WAL"},
         "door": {"DOR", "DOOR", "DOOR-HID"},
         "num": {"TXT"}},
        id="기준시설",
    ),
    pytest.param(
        "raw/f_c783b865/평면도.dxf",
        {"wall": {"ARCH-기존", "ARCH-변경", "008_P__Wall 50T"},
         "door": {"DOOR"},
         "num": {"ROOMNUMBER"}},
        id="참고도면",
    ),
]


def _rank(cands: list[str], want: set[str]) -> int | None:
    for i, c in enumerate(cands):
        if c in want:
            return i + 1
    return None


@pytest.mark.parametrize("path,truth", CASES)
def test_온보딩이_정답을_상위에_올린다(path, truth):
    f = ROOT / path
    if not f.exists():
        pytest.skip(f"도면이 없다: {path}")
    a = analyze(ezdxf.readfile(str(f)))

    walls = [t[0] for t in a["벽"][:6]]
    doors = [t[0] for t in a["문"][:6]]
    nums = [l for l, _ in a["방번호"]["layers"][:4]]

    rw, rd, rn = _rank(walls, truth["wall"]), _rank(doors, truth["door"]), _rank(nums, truth["num"])

    assert rn == 1, f"방번호 정답이 1순위가 아니다 (순위 {rn}). 후보: {nums}"
    assert rd is not None and rd <= 2, f"문 정답이 상위 2위 밖이다 (순위 {rd}). 후보: {doors}"
    assert rw is not None and rw <= 3, f"벽 정답이 상위 3위 밖이다 (순위 {rw}). 후보: {walls}"


def test_기준시설의_임시레이어를_짚어낸다():
    """우리가 실제로 빠진 함정이다. 도구가 이걸 못 짚으면 만든 의미가 없다."""
    f = ROOT / "raw/f_1ae3a266/A-201~207 평면도(증축후).dxf"
    if not f.exists():
        pytest.skip("도면이 없다")
    a = analyze(ezdxf.readfile(str(f)))
    assert "TMP_TXT" in (a.get("임시레이어_주의") or []), \
        "임시 레이어(TMP_TXT)를 짚어내지 못했다. 이걸 놓쳐서 방 17개와 천장고를 잃었다"


def test_참고도면에는_거짓_경고를_내지_않는다():
    """거짓 경고를 내면 아무도 안 본다."""
    f = ROOT / "raw/f_c783b865/평면도.dxf"
    if not f.exists():
        pytest.skip("도면이 없다")
    a = analyze(ezdxf.readfile(str(f)))
    assert not a.get("임시레이어_주의")


@pytest.mark.parametrize("layer,want", [
    ("Defpoints", True), ("DEFPOINTS", True), ("ASHADE", True),
    ("X_PLAN$0$equipment", True),
    ("하니컴패널", False), ("ARCH-기존", False), ("B-WAL", False), ("DOOR", False),
])
def test_CAD_시스템_레이어를_알아본다(layer, want):
    """★Defpoints 가 벽 후보 **1순위**로 올라왔다(진짜 벽 하니컴패널은 4위).

    AutoCAD 가 치수 보조점을 넣는 레이어다. 출력도 안 된다. 절대 벽이 아니다.
    길고 축에 나란한 선분이 많으니 기하 점수만 높게 나온다. 기하만 보면 속는다.
    """
    assert _is_system_layer(layer) is want
