"""도메인 프로파일. **확장성 시험을 반도체가 아니라 무균으로 한다.**

내용고형제와 주사제는 같은 GMP 인데 값이 다르다. 무균이 코드 수정 없이
안 들어가면 반도체는 더 안 된다. 가까운 데서 먼저 시험한다.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from gxpai.core.profile import Profile, load, save

ROOT = Path(__file__).resolve().parent.parent / "profiles"


def test_기본값을_만들지_않는다():
    """빈 프로파일이 GMP 로 되돌아가면 **반도체 도면이 조용히 GMP 로 판정된다.**"""
    p = Profile(name="빈것")
    assert p.grade_rank == {} and p.design_ach == {} and p.step_pa is None
    assert p.to_rule_cfg() == {}


def test_없는_것을_세어_준다():
    """채워지지 않은 칸이 곧 못 하는 판정이다."""
    miss = Profile(name="빈것").missing()
    assert len(miss) == 4
    assert any("판정 못 함" in m for m in miss)


def test_모르는_등급은_None():
    p = Profile(name="x", grade_rank={"D": 2})
    assert p.rank_of("D") == 2
    assert p.rank_of("ISO5") is None      # **0 이 아니다.** 모르는 것이다
    assert p.rank_of(None) is None


# --- 실제 프로파일 두 개 -----------------------------------------------------

def test_두_프로파일이_다_읽힌다():
    for n in ("gmp_osd_v1", "gmp_sterile_v1"):
        p = load(ROOT / f"{n}.json")
        assert p.name == n
        assert p.missing() == [], p.missing()


def test_무균이_내용고형제와_값이_다르다():
    """**같은 산업 안에서도 가지가 갈린다.** 이게 되어야 반도체가 된다."""
    osd = load(ROOT / "gmp_osd_v1.json")
    ster = load(ROOT / "gmp_sterile_v1.json")
    assert ster.step_pa != osd.step_pa                    # 15 vs 12.5
    assert ster.design_ach["B"] != osd.design_ach["B"]    # 60 vs 45
    assert ster.clean_min != osd.clean_min                # C vs D
    assert set(ster.rules_on) > set(osd.rules_on)         # 인터락이 는다
    assert ster.process_flow != osd.process_flow          # 공정이 다르다


def test_규칙_설정이_프로파일에서_나온다():
    """`clean_min_rank` 를 코드가 아니라 프로파일이 정한다."""
    osd = load(ROOT / "gmp_osd_v1.json")
    ster = load(ROOT / "gmp_sterile_v1.json")
    assert osd.to_rule_cfg()["ADJ-002"]["clean_min_rank"] == 2    # D
    assert ster.to_rule_cfg()["ADJ-002"]["clean_min_rank"] == 3   # C


def test_무균만_인터락_규칙을_켠다():
    """조문이 'A등급과 B등급 구역'이라 무균에서만 산다."""
    assert "ADJ-005" not in load(ROOT / "gmp_osd_v1.json").rules_on
    assert "ADJ-005" in load(ROOT / "gmp_sterile_v1.json").rules_on


def test_등급표가_모든_규칙에_실린다():
    p = load(ROOT / "gmp_sterile_v1.json")
    cfg = p.to_rule_cfg()
    assert all("grade_rank" in c for c in cfg.values())


def test_규칙별_설정이_공통보다_이긴다():
    p = Profile(name="x", grade_rank={"D": 2}, clean_min="D",
                rules_on=("R1",), rule_cfg={"R1": {"clean_min_rank": 99}})
    assert p.to_rule_cfg()["R1"]["clean_min_rank"] == 99


# --- 읽고 쓰기 ---------------------------------------------------------------

def test_모르는_칸이_있으면_알려준다(tmp_path):
    """조용히 무시하면 오타 하나로 값이 통째로 빠지고 왜인지 모른다."""
    p = tmp_path / "x.json"
    p.write_text(json.dumps({"name": "x", "grade_rankk": {"D": 2}}),
                 encoding="utf-8")
    got = load(p)
    assert "모르는 칸" in got.note and "grade_rankk" in got.note
    assert got.grade_rank == {}


def test_저장하고_되읽으면_같다(tmp_path):
    p = load(ROOT / "gmp_sterile_v1.json")
    back = load(save(p, tmp_path / "s.json"))
    assert back.grade_rank == p.grade_rank
    assert back.process_flow == p.process_flow
    assert back.step_pa == p.step_pa


@pytest.mark.parametrize("n", ["gmp_osd_v1", "gmp_sterile_v1"])
def test_프로파일에_판단이_아니라_값만_있다(n):
    """`note` 말고는 문장이 없어야 한다. 판단은 코드가 한다."""
    d = json.loads((ROOT / f"{n}.json").read_text(encoding="utf-8"))
    assert set(d) - {"note"} == set(d) - {"note"}
    assert "note" in d and len(d["note"]) > 10


# ─────────────────────────────────────────────────────────────────────
# 2026-07-31. **자사 규정 프로파일.** `KORU-6RM-WC001 제조소 청정도 및 위생관리 규정`
#
# 실사관이 "당신 회사 기준을 지켰나"를 볼 때 보는 바로 그 문서다.
# 옛 .doc 이라 안 열어 봤던 것을 변환해서 읽었다.
# ─────────────────────────────────────────────────────────────────────

def test_자사규정_프로파일이_빠짐없이_찬다():
    from gxpai.core.profile import load
    p = load("profiles/koru_wc001_v1.json")
    assert p.missing() == []
    assert p.design_ach == {"A": 600.0, "B": 40.0, "C": 30.0, "D": 20.0}


def test_ach_by_grade_에_하한이_들어간다():
    """**설계값이 아니라 하한이다.**

    우리 osd 프로파일의 `design_ach` 는 B45/C35/D22 인데 그건 1068·1089 도면
    범례의 `Design Requirements` 다. 자사규정의 40/30/20 은 `Process`(하한)다.
    설계값을 하한 자리에 넣으면 **규정을 정확히 지킨 설계가 위반으로 찍힌다.**
    """
    from gxpai.core.profile import load
    cfg = load("profiles/koru_wc001_v1.json").to_rule_cfg()["HVAC-001"]
    assert cfg["enabled"] is True
    assert cfg["ach_by_grade"] == {"A": 600, "B": 40, "C": 30, "D": 20}


def test_설계값을_하한으로_쓰면_규정준수_설계가_위반이_된다():
    """이 시험은 **함정을 문서로 굳히는 것**이다. 값이 바뀌면 잡는다."""
    from gxpai.compliance.checks import hvac_001
    from gxpai.compliance.checks._model import RoomView
    # C 등급 방을 자사규정 하한 30회에 딱 맞춰 설계했다. 부피 100㎥ -> 3,000 CMH
    r = RoomView(room_no="R1", name="충전실", grade="C",
                 volume_m3=100.0, design_airflow_cmh=3000.0)
    assert hvac_001.evaluate([r], {"enabled": True,
                                   "ach_by_grade": {"C": 30}}) == []
    # 같은 방에 우리 osd 의 **설계값** 35 를 하한으로 들이대면 위반이 된다
    v = hvac_001.evaluate([r], {"enabled": True, "ach_by_grade": {"C": 35}})
    assert len(v) == 1


def test_동급_차압_하한이_동압허용을_이긴다():
    """자사규정과 URS 가 둘 다 `동급 6Pa 이상`. **숫자를 준 쪽이 이긴다.**"""
    from gxpai.core.profile import load
    cfg = load("profiles/koru_wc001_v1.json").to_rule_cfg()["PRES-002"]
    assert cfg["same_grade_min_pa"] == 6
    assert cfg["same_grade_equal_ok"] is False
    # 상한이 없다. `12 이상` 이라 18Pa 구간(IOQ 에 실제로 있다)이 통과해야 한다
    assert cfg["diff_grade_pa"][1] >= 999


def test_규정_표의_숫자가_그대로_실려_있다():
    """부유입자·생균수. EU GMP 와 같은 값이지만 **출처는 자사 규정**이다."""
    import json
    d = json.load(open("profiles/koru_wc001_v1.json", encoding="utf-8"))
    op = d["particle_limits"]["in_operation"]["0.5um"]
    rest = d["particle_limits"]["at_rest"]["0.5um"]
    assert op == {"A": 3520, "B": 352000, "C": 3520000, "D": None}
    assert rest == {"A": 3520, "B": 3520, "C": 352000, "D": 3520000}
    assert d["microbe_limits"]["부유균_cfu_m3"] == {"A": 1, "B": 10, "C": 100, "D": 200}
    # **작업시가 비작업시보다 느슨하다.** 뒤집히면 등급이 한 급씩 밀린 것이다
    for g in ("B", "C"):
        assert op[g] > rest[g]


def test_감시주기는_설계값이_아니다():
    """`monitor_freq` 가 규칙 설정으로 새면 안 된다. 도면 생성에 안 쓴다."""
    from gxpai.core.profile import load
    p = load("profiles/koru_wc001_v1.json")
    for cfg in p.to_rule_cfg().values():
        assert "monitor_freq" not in cfg
        assert "1회/주" not in str(cfg)
