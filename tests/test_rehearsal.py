"""가상 발주 리허설 시험.

리허설의 목적은 "돌아가나"가 아니라 **"우리 엔진이 잡나"** 다.
그래서 시험도 "산출물이 나왔나"가 아니라 **"심은 결함을 잡았나"** 를 본다.

그리고 **못 잡은 이유를 섞지 않는 것**이 이 하네스의 핵심이다.
    규칙 잘못   규칙도 있고 재료도 있는데 못 잡음  <- 진짜 실패
    질의서     질의서에 그 칸이 없다
    생성물     우리가 그 재료를 안 만든다(문·압력)
    배치       배치가 그 상황을 안 만들었다(CSP 몫)
"""
from __future__ import annotations

from gxpai.cli import main as cli_main
from gxpai.scenario.cases import ALL, by_key
from gxpai.scenario.grade import CHECKLIST, STAGES, STATES
from gxpai.scenario.rehearsal import run_all, run_case, write_report


def test_시나리오가_셋_이상_있다():
    assert len(ALL) >= 3
    keys = {c.key for c in ALL}
    assert {"sterile_vial", "osd_tablet", "health_food"} <= keys


def test_모든_시나리오에_결함이_심겨_있다():
    """결함이 없는 시나리오는 리허설이 아니다. 위반 0건이 나와도 배울 것이 없다."""
    for c in ALL:
        assert c.planted, f"{c.key} 에 심은 결함이 없다"


def test_심은_결함마다_근거가_있다():
    """근거 없는 결함은 우리 짐작이다."""
    for c in ALL:
        for p in c.planted:
            assert p.why.strip(), f"{c.key} 의 '{p.what}' 에 근거가 없다"


def test_무균_시나리오는_관찰설비를_잡는다(tmp_path):
    """2023 개정 신규 요구(별표1 제4호 더목). A/B 가 있으면 걸려야 한다."""
    r = run_case(by_key("sterile_vial"), tmp_path)
    assert "OBS-001" in r.caught
    ids = {v["rule_id"] for v in r.violations}
    assert "OBS-001" in ids


def test_내용고형제_완충구역은_배치가_막는다(tmp_path):
    """D 와 NC 가 붙으면 ADJ-007 이 걸린다. **그런데 CSP 는 붙지 않게 놓는다.**

    그러면 규칙이 잡을 것이 없어진다. 그것을 '규칙 잘못'으로 세면 거꾸로 읽는
    것이다 - 규칙은 멀쩡하고, 배치가 상황을 없앤 것이다.
    격자 판에서 울었다는 사실이 규칙이 일한다는 증거고, CSP 판에서 사라졌다는
    사실이 배치가 일한다는 증거다. **둘을 섞지 않는다.**
    """
    r = run_case(by_key("osd_tablet"), tmp_path)
    assert "ADJ-007" in r.prevented
    assert "ADJ-007" not in r.missed


def test_배치가_막은_것을_잡음으로_세지_않는다(tmp_path):
    """합치면 '규칙이 잡았다'는 거짓 성과가 된다."""
    for r in run_all(tmp_path):
        assert not (set(r.caught) & set(r.prevented))


def test_규칙_잘못이_없어야_한다(tmp_path):
    """**이것이 이 하네스의 합격선이다.**

    질의서·생성기·배치 때문에 못 잡은 것은 실패가 아니다. 고칠 곳이 다르다.
    규칙도 있고 재료도 있는데 못 잡은 것만 실패다.
    """
    results = run_all(tmp_path)
    missed = {(r.case.key, m) for r in results for m in r.missed}
    assert not missed, f"규칙이 놓쳤다: {missed}"


def test_못_잡은_이유를_섞지_않는다(tmp_path):
    """한 결함이 두 칸에 동시에 들어가면 원인을 못 센다."""
    for r in run_all(tmp_path):
        buckets = [r.caught, r.prevented, r.missed, r.need_form,
                   r.need_gen, r.need_layout]
        assert sum(len(b) for b in buckets) == len(r.case.planted)


def test_산출물이_시나리오마다_나온다(tmp_path):
    for r in run_all(tmp_path):
        assert (r.out_dir / "청정도 구분도.dxf").exists()
        assert (r.out_dir / "요약.md").exists()
        assert (r.out_dir / "점검표.md").exists()
        assert (r.out_dir / "selfcheck.json").exists()


def test_보고서에_고칠_곳이_나뉘어_적힌다(tmp_path):
    md = write_report(run_all(tmp_path), tmp_path)
    t = md.read_text(encoding="utf-8")
    assert "규칙 잘못" in t
    assert "질의서 양식을 고쳐야" in t
    assert "생성기를 고쳐야" in t
    assert "배치(CSP)가 있어야 보장" in t
    assert "배치가 막음" in t
    assert "가상이다" in t          # 시나리오가 가상임을 밝힌다


# ───────────────────────────── 점검표
def test_점검표는_세_단계로_나뉜다():
    stages = {i.stage for i in CHECKLIST}
    assert stages == set(STAGES)


def test_점검표_항목마다_근거_도면이_있다():
    """항목은 우리가 만든 것이 아니라 정독한 도면에서 뽑은 것이다."""
    for i in CHECKLIST:
        assert i.evidence.strip(), f"{i.key} 에 근거 도면이 없다"


def test_실시도면_항목이_아직_대부분_없다(tmp_path):
    """**지금 상태를 고정한다.** 좋아지면 이 시험이 알려 준다.

    2026-07-31 에 숫자가 내려갔다. 나빠진 것이 아니라 **채점기가 거짓말을
    그만둔 것**이다 - 레이어 이름·파일 존재로 통과시키던 것을 엔티티 수와
    표 채움률로 바꿨다. 내려간 항목은 `부분`·`빈 표`·`자료만 있음` 으로 갔다.
    """
    r = run_case(by_key("osd_tablet"), tmp_path)
    s = r.checklist["summary"]
    state = {i["key"]: i["state"] for i in r.checklist["items"]}
    # 20 -> 15. 표제란(Rev 값 없음)·공조구분(계통 1개)·중요도(전실 누락)·
    #   사용점(수량·위치 null)이 `부분` 으로, 에어락 유형이 `자료만 있음` 으로 갔다
    assert s["CD"]["ok"] == 15
    for k in ("titleblock", "hvac_zone", "importance", "usepoint"):
        assert state[k] == "partial", k
    assert state["airlock_type"] == "data_only"
    # 5 -> 3. 치수선(DIMENSION 0개)·문 일람표(재질·인터락 빈칸)·벽체 일람이
    #   `부분` 이다. 벽체 일람은 반대로 `못 냄` 에서 올라온 것이다 - 과소평가였다
    assert s["실시"]["ok"] == 3
    for k in ("dim", "door_schedule", "wall_type"):
        assert state[k] == "partial", k
    # 3 -> 1. 온습도는 AHU 일람에만 있고 **도면에 ℃·%RH 글자가 0건**이라
    #   `자료만 있음` 이다. 관찰설비·훈증구역은 내용고형제에 대상 방이 없어
    #   표가 진짜로 빈다 - 맞는 결과지만 표가 '해당 없음'이라고 말하지 않으니
    #   `못 냄` 이 아니라 `빈 표` 로 센다. 받는 사람은 키가 있으니 있다고 읽는다
    assert s["BD"]["ok"] == 1
    assert state["temp_humid"] == "data_only"
    assert state["fumigation"] == "empty"
    assert state["observation"] == "empty"


def test_점수는_낸다만_센다(tmp_path):
    """`부분` 을 반 점으로 세고 싶어지는데, 그러면 다시 "몇 점"이 목적이 되고
    빠진 것의 목록이 흐려진다."""
    r = run_case(by_key("osd_tablet"), tmp_path)
    for st, s in r.checklist["summary"].items():
        assert sum(s[k] for k in STATES) == s["total"], st


def test_한_벌_전체를_채점한다(tmp_path):
    """**한 장만 보면 나머지 시트에 있는 것을 '못 냄'으로 찍는다.**

    차압은 차압도에, 환기횟수는 환기횟수도에 있다. 청정도 구분도 한 장만
    채점하면 우리가 이미 내는 것을 못 낸다고 보고하게 된다.
    """
    r = run_case(by_key("osd_tablet"), tmp_path)
    state = {i["key"]: i["state"] for i in r.checklist["items"]}
    assert state["pressure"] == "ok"
    assert state["ach"] == "ok"
    # 공조구분도는 나오는데 **계통이 하나뿐**이다. 등급 구역보다 적으면 부분이다
    assert state["hvac_zone"] == "partial"
    assert state["flow_person"] == "ok"          # 동선을 낸다
    assert state["airflow_arrow"] == "ok"         # 차압에서 방향을 낸다
    assert state["flow_escape"] == "ok"          # 피난계단이 생겨 도착지가 있다
    # 벽체 일람은 3행이 실재한다. 옛 채점기는 `dxf_text` 로 봐서 못 봤다 -
    #   **과소평가**였다. 심재·내화는 여전히 비어 있으니 `부분` 이다
    assert state["wall_type"] == "partial"
    # 아직 안 그리는 것은 여전히 '못 냄'이어야 한다. 다 ok 로 만들면 자가 무의미하다
    assert state["section"] == "missing"         # 단면도를 안 그린다
    assert state["duct"] == "missing"            # 덕트 루트를 안 그린다


def test_한_벌이_시나리오마다_나온다(tmp_path):
    for r in run_all(tmp_path):
        for name in ("청정도 구분도", "실간차압도", "환기횟수 표시도", "공조구분도"):
            assert (r.out_dir / f"{name}.dxf").exists(), name


def test_점검표가_없는_것을_숨기지_않는다(tmp_path):
    r = run_case(by_key("osd_tablet"), tmp_path)
    md = (r.out_dir / "점검표.md").read_text(encoding="utf-8")
    assert "못 냄" in md
    assert "치수선" in md               # 실시도면 필수 항목이 목록에 있다


# ───────────────────────────── CLI
def test_cli_rehearse(tmp_path, capsys):
    rc = cli_main(["rehearse", "-o", str(tmp_path)])
    assert rc == 0                       # 규칙 잘못이 없으면 0
    out = capsys.readouterr().out
    assert "sterile_vial" in out
    assert "규칙잘못" in out
    assert (tmp_path / "리허설_결과.md").exists()


def test_cli_rehearse_한_건만(tmp_path, capsys):
    rc = cli_main(["rehearse", "-o", str(tmp_path), "--case", "osd_tablet"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "osd_tablet" in out
    assert "sterile_vial" not in out


def test_cli_rehearse_없는_시나리오는_1(tmp_path, capsys):
    rc = cli_main(["rehearse", "-o", str(tmp_path), "--case", "없는거"])
    assert rc == 1
    assert "없음" in capsys.readouterr().out
