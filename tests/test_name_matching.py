# -*- coding: utf-8 -*-
"""방 이름 매칭 - 세 가지 실수를 고정한다. 신규 (2026-07-14).

진짜 방 라벨 레이어(TXT)를 읽기 시작하자 이름이 줄줄이 틀어졌다. 원인 셋:

1. **이름이 번호 아래에 온다.** 우리는 위에 온다고 가정했다.
   4602 가 자기 이름(코팅액 조제1실, 600mm 아래 -> 벌점 1500 -> 2100)을 버리고
   위에 있는 남의 이름(코팅액 조제2실, 1281mm -> 벌점 0)을 가져갔다.

2. **샤프트를 잡음이라고 빼 뒀다.** PD/AV, EPS, TPS 는 방번호가 붙은 엄연한 방이다.
   빼 놓으니 3117 이 가까운 제 이름(PD/AV, 600mm)을 못 찾고
   5,495mm 떨어진 옆방 이름(전실A)을 훔쳤다.

3. **이름에 천장고와 도면 단계가 붙어 있다.** '(N)타정4실 (예비실) (4.5m)'.
   차압도는 '(N)타정4실' 이라고만 쓴다. 그냥 비교하면 LBL-001 이 103건 폭발한다.

이름이 틀리면 그 방의 압력 유형, 에어락, 복도 판정이 전부 틀어진다.
우리 규칙 상당수가 이름을 본다. 이름은 조용히 틀리기 좋은 데이터다.
"""
from __future__ import annotations

from gxpai.compliance.checks.lbl_001 import _norm
from gxpai.ingest.extractors._common import (match_name_to_anchor,
                                             split_ceiling_height, strip_phase)


# ── 1. 이름이 번호의 어느 쪽에 붙는가 ────────────────────────────
def test_이름이_번호_아래에_오는_도면을_처리한다():
    """기준 시설의 실제 배치를 그대로 옮긴 것.

    번호 4602 위 1281mm 에 '조제2실'(남의 이름), 아래 600mm 에 '조제1실'(제 이름).
    """
    names = [
        (0.0, 1281.0, "(N)코팅액 조제2실"),      # 위 - 남의 이름
        (0.0, -600.0, "(N)코팅액 조제1실"),      # 아래 - 제 이름
    ]
    _, got = match_name_to_anchor(0.0, 0.0, names, 6000, above_max=2500,
                                  above_penalty=1500, side="below")
    assert got == "(N)코팅액 조제1실", "아래쪽 관례를 안 쓰면 옆방 이름을 훔친다"


def test_이름이_번호_위에_오는_도면도_그대로_된다():
    """관례는 사무소마다 다르다. 반대 방향도 지켜야 한다."""
    names = [
        (0.0, 600.0, "타정실"),        # 위 - 제 이름
        (0.0, -1281.0, "포장실"),      # 아래 - 남의 이름
    ]
    _, got = match_name_to_anchor(0.0, 0.0, names, 6000, above_max=2500,
                                  above_penalty=1500, side="above")
    assert got == "타정실"


def test_side_기본값은_above다():
    """기존 프로파일이 깨지면 안 된다."""
    names = [(0.0, 600.0, "타정실"), (0.0, -600.0, "포장실")]
    _, got = match_name_to_anchor(0.0, 0.0, names, 6000, above_max=2500,
                                  above_penalty=1500)
    assert got == "타정실"


# ── 2. 천장고 ────────────────────────────────────────────────────
def test_이름에서_천장고를_뽑아낸다():
    """도면이 천장고를 알려준다. HVAC-001 이 "천장고가 없어 판정 불가"라고
    발주처에 요청까지 올렸는데, 도면이 이미 갖고 있었다."""
    assert split_ceiling_height("(N)타정4실 (예비실) (4.5m)") == ("(N)타정4실 (예비실)", 4.5)
    assert split_ceiling_height("일반복도 (증축) (3.0m)") == ("일반복도 (증축)", 3.0)
    assert split_ceiling_height("계단실2(기존) 3.0m") == ("계단실2(기존)", 3.0)


def test_천장고가_없으면_이름만_돌려준다():
    assert split_ceiling_height("공조실 (증축)") == ("공조실 (증축)", None)
    assert split_ceiling_height("샤워실(남)A") == ("샤워실(남)A", None)


def test_뒤에_붙은_하이픈을_떼어낸다():
    """'계단실4(기존) -' 처럼 적힌 방이 있다."""
    assert split_ceiling_height("계단실4(기존) -") == ("계단실4(기존)", None)


def test_상식_밖의_수치는_천장고가_아니다():
    """0.5m 짜리 방은 없다. 방번호나 다른 수치일 수 있다. 지어내지 않는다."""
    assert split_ceiling_height("타정실 (0.5m)") == ("타정실 (0.5m)", None)
    assert split_ceiling_height("타정실 (99m)") == ("타정실 (99m)", None)


# ── 3. 이름 비교용 정규화 ────────────────────────────────────────
def test_도면_단계_표기는_이름이_아니다():
    """평면도는 '(기존)'/'(증축)' 을 달고 차압도는 안 단다.
    그대로 비교하면 전부 이름 불일치가 된다."""
    assert strip_phase("일반복도 (증축)") == "일반복도"
    assert strip_phase("공조실 (기존)") == "공조실"
    assert strip_phase("샤워실(남)A") == "샤워실(남)A"      # (남)은 이름의 일부다


def test_부기를_떼면_같은_이름으로_보인다():
    """LBL-001 이 103건 폭발한 원인. 전부 거짓 위반이었다."""
    same = [
        ("공조실 (증축)", "공조실"),
        ("외조기 BUFFER ZONE-1 (기존)", "외조기 BUFFER ZONE-1"),
        ("EPS-1 (기존)", "EPS-1"),
        ("예비실 (기존) (3.0m)", "예비실"),
        ("(N)타정4실 (예비실) (4.5m)", "(N)타정4실 (예비실)"),
    ]
    for a, b in same:
        assert _norm(a) == _norm(b), f"{a!r} 와 {b!r} 은 같은 이름이다"


def test_진짜_다른_이름은_여전히_잡는다():
    """정규화가 너무 세면 진짜 불일치를 놓친다."""
    diff = [
        ("일반복도 (증축) (3.0m)", "복도"),
        ("휴게실 (기존) (3.0m)", "다용도실"),
        ("샤워실(남)A", "샤워실(여)A"),          # (남)/(여) 는 지우면 안 된다
    ]
    for a, b in diff:
        assert _norm(a) != _norm(b), f"{a!r} 와 {b!r} 은 다른 이름이다"


# ── 4. 샤프트는 방이다 ───────────────────────────────────────────
def test_샤프트_이름을_잡음으로_버리지_않는다():
    """PD/AV, EPS, TPS 는 방번호가 붙은 엄연한 방이다(3117, 3112, 3113).

    skip_names 에 넣어 뒀더니 3117 이 가까운 제 이름(PD/AV, 600mm)을 못 찾고
    5,495mm 떨어진 옆방 이름(전실A)을 훔쳤다.
    """
    import pathlib

    import pytest
    import yaml
    root = pathlib.Path(__file__).resolve().parents[1]
    f = root / "profiles/osd_hs_2025.yaml"
    if not f.exists():
        pytest.skip("프로파일이 없다")
    prof = yaml.safe_load(f.read_text(encoding="utf-8"))
    skip = set(prof["floorplan"].get("skip_names") or [])
    for shaft in ("PD/AV", "PD", "AV", "EPS", "TPS"):
        assert shaft not in skip, \
            f"{shaft} 를 잡음으로 버리면 그 방이 옆방 이름을 훔친다"
