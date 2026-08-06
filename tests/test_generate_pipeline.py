"""생성 파이프라인 시험 - 질의서 -> 배치 -> 자기검증 -> DXF.

산출물이 **네 개 다** 나와야 한다. DXF 만 주면 검수자가 "이게 규칙을 지키는지"
알 수 없다. 그래서 planspec / selfcheck / 요약을 함께 낸다.
"""
from __future__ import annotations

import json

import ezdxf

from gxpai.cli import main as cli_main
from gxpai.generate.pipeline import (
    DEFAULT_RULE_CFG,
    default_rules,
    generate_from_questionnaire,
)
from gxpai.generate.sheet_frame import GridSpec

SAMPLE = """제조공정별 Room List (가공정)
[표 2]
No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고
 | 타정 | 가타정실 | ● | ● | D | 타정기 장비수량:2EA
 | 갱의 | 가갱의실 | ● | ● | D | 인원수:20명
 | 사무 | 가사무실 | ● | ● | NC |
"""


def test_한_벌이_나온다(tmp_path):
    """실제 세트는 같은 평면에 값만 갈아 끼운 시트 여러 장이다(-004 ~ -008).

    **높이표시도는 여기 없다.** 질의서가 천장고를 안 줘서 방별 값이 0건이고,
    빈 시트는 안 낸다(`test_빈_시트를_내보내지_않는다`).
    """
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out",
                                    project_title="시험공장")
    names = {p.name for p in r.files}
    assert names == {"청정도 구분도.dxf", "실간차압도.dxf", "환기횟수 표시도.dxf",
                     "공조구분도.dxf", "중요도 구분도.dxf",
                     "동선 종합도.dxf",
                     "planspec.json", "selfcheck.json",
                     "문_일람표.json", "동선.json",
                     "실시도면_일람.json", "기류_에어락_인터락.json",
                     "요약.md"}
    for p in r.files:
        assert p.exists() and p.stat().st_size > 0
    assert r.sheets[0].name == "청정도 구분도.dxf"    # 첫 장은 호출자가 준 제목


def test_시트마다_도면번호가_올라간다(tmp_path):
    """한 벌인데 번호가 같으면 도면 관리가 안 된다.

    **번호는 실제로 낸 시트를 따라 붙는다.** 걸러 낸 빈 시트가 번호를 태우면
    도면 목록에 구멍이 뚫리고, 받는 사람은 시트를 빠뜨렸다고 읽는다.
    """
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out",
                                    drawing_no="GX-TEST-CD-004",
                                    grid=GridSpec(x_spans=[6000],
                                                  y_spans=[6000]))
    nos = []
    for p in r.sheets:
        t = {e.dxf.text for e in ezdxf.readfile(p).modelspace()
             if e.dxftype() == "TEXT"}
        # 예건사 서식은 `도면번호 / DRAWING NO.` 칸 이름이 따로 박혀 있어서
        #   값 자리에는 번호만 들어간다. 예전 서식은 `Drawing No.: GX-...`
        #   처럼 이름과 값이 한 줄이었다 (2026-07-31 도곽 교체)
        nos += [x for x in t if x.startswith("GX-TEST-CD-")]
    # 값 시트 5장(청정도·차압·환기횟수·공조·중요도) + 동선 종합도 1장.
    #   높이표시도는 천장고가 0건이라 안 냈다 - 번호도 안 태운다
    assert sorted(nos) == ["GX-TEST-CD-004", "GX-TEST-CD-005",
                           "GX-TEST-CD-006", "GX-TEST-CD-007",
                           "GX-TEST-CD-008", "GX-TEST-CD-009"]
    assert len(nos) == len(r.sheets)


def test_번호_체계를_모르면_손대지_않는다(tmp_path):
    """끝이 숫자가 아니면 우리가 지어내지 않는다. 발주처 체계다."""
    from gxpai.generate.pipeline import _sheet_no
    assert _sheet_no("GX-CD-A", 2) == "GX-CD-A"
    assert _sheet_no("", 2) == ""
    assert _sheet_no("GX-CD-004", 0) == "GX-CD-004"


def test_dxf_가_다시_읽힌다(tmp_path):
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out",
                                    project_title="시험공장",
                                    grid=GridSpec(x_spans=[6000],
                                                  y_spans=[6000]))
    dxf = next(p for p in r.files if p.suffix == ".dxf")
    back = ezdxf.readfile(dxf)
    texts = {e.dxf.text for e in back.modelspace() if e.dxftype() == "TEXT"}
    assert "가타정실" in texts
    assert "시험공장" in texts        # 표제란
    assert "X1" in texts             # 그리드


def test_planspec_에_원문_비고가_남는다(tmp_path):
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out")
    ps = json.loads((r.out_dir / "planspec.json").read_text(encoding="utf-8"))
    room = next(x for x in ps["rooms"] if x["name"] == "가타정실")
    assert room["remark"] == "타정기 장비수량:2EA"
    assert room["equipment_count"] == 2


def test_위반이_있어도_DXF_를_만든다(tmp_path):
    """만들지 않으면 무엇이 잘못됐는지 볼 수 없다."""
    # D 와 NC 가 붙게 만든다(격자에서 나란히 놓인다)
    text = SAMPLE.replace(" | 갱의 | 가갱의실 | ● | ● | D | 인원수:20명\n", "")
    r = generate_from_questionnaire(text, tmp_path / "out")
    dxf = next(p for p in r.files if p.suffix == ".dxf")
    assert dxf.exists()
    sc = json.loads((r.out_dir / "selfcheck.json").read_text(encoding="utf-8"))
    assert "violations" in sc


def test_요약에_위반_수와_주의사항이_적힌다(tmp_path):
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out")
    md = (r.out_dir / "요약.md").read_text(encoding="utf-8")
    assert "자기검증" in md
    assert "추정이다" in md                      # 면적이 추정임을 밝힌다
    assert "위반 0건은 '안전하다'가 아니다" in md    # 0건 해석을 밝힌다
    assert "켠 규칙: ADJ-001, ADJ-002, ADJ-007, PRES-002" in md
    assert "배정한 제안값" in md                  # 배정값임을 밝힌다
    # **위반 0건이 배치 때문임을 밝힌다.** 안 밝히면 '검증 통과'로 읽힌다
    assert "배치가 그렇게 만들어졌기 때문" in md
    assert "자기 구역 복도로만" in md          # 문을 어떻게 놓았는지 밝힌다
    assert "빈칸이 거짓말보다 낫다" in md        # 모르는 것을 안 지어냈다고 밝힌다


def test_격자_배치는_스스로_격자라고_밝힌다(tmp_path):
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out", placer="grid")
    md = (r.out_dir / "요약.md").read_text(encoding="utf-8")
    assert "CSP 가 아니다" in md
    assert r.place["placer"] == "grid"


def test_기본_배치는_CSP_이고_복도를_낸다(tmp_path):
    """복도는 실제 도면의 뼈대다. 격자에는 없었다."""
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out")
    assert r.place["placer"] == "csp"
    assert r.place["zones"]
    assert r.place["doors"] > 0
    ps = json.loads((r.out_dir / "planspec.json").read_text(encoding="utf-8"))
    # 질의서 방 수보다 그린 도형이 많다 - 복도와 전실이 더해졌다
    assert r.drawn_count > ps["room_count"]


def test_풀_것이_있으면_CP_SAT_이_돈다(tmp_path):
    """`SAMPLE` 은 구역마다 방이 하나뿐이라 풀 것이 없어 solver 가 빈 값이다.

    그 빈 값을 'CP-SAT 이 안 돈다'로 읽으면 안 된다. 방이 여럿인 구역을 주면
    실제로 돈다는 것을 여기서 고정한다.
    """
    from gxpai.scenario.cases import OSD

    r = generate_from_questionnaire(OSD.questionnaire, tmp_path / "out2")
    assert r.place["solver"].startswith("cp-sat")


def test_기본_규칙에_HVAC_를_넣지_않는다():
    """**우리가 넣은 수를 우리가 확인하는 시늉을 하지 않는다.**

    환기횟수를 등급에서 배정해 놓고 그것을 풍량으로 바꿔 넣으면 HVAC-001 은
    반드시 통과한다. 그 통과는 아무것도 증명하지 않는다.
    PRES-002 는 다르다 - 인접이라는 다른 축이 배정을 반증할 수 있다.
    """
    ids = [rid for rid, _ in default_rules()]
    assert ids == ["ADJ-001", "ADJ-002", "ADJ-007", "PRES-002"]
    assert not [i for i in ids if i.startswith("HVAC")]
    assert set(DEFAULT_RULE_CFG) == set(ids)


def test_환기횟수를_풍량으로_되먹이지_않는다(tmp_path):
    """`to_room_views` 가 airflow_cmh 를 채우면 위 시험이 무의미해진다."""
    from gxpai.generate.assign import assign
    from gxpai.generate.layout_grid import layout
    from gxpai.generate.selfcheck import to_room_views
    from gxpai.ingest.questionnaire import parse_text

    shapes = layout(parse_text(SAMPLE))
    views = to_room_views(shapes, assign(shapes))
    assert all(v.airflow_cmh is None for v in views)
    assert all(v.ceiling_height_m is None for v in views)
    # 압력은 실린다. 그리고 **배정값임이 표시된다**
    graded = [v for v in views if v.grade]
    assert graded and all(v.pressure_pa is not None for v in graded)
    assert all(v.regime_source == "generated" for v in graded)


def test_방이_없어도_터지지_않는다(tmp_path):
    r = generate_from_questionnaire("제목만 있고 표가 없다\n", tmp_path / "out")
    assert r.room_count == 0
    assert r.drawn_count == 0
    assert (r.out_dir / "요약.md").exists()


# ───────────────────────────── CLI
def test_cli_plan_이_돈다(tmp_path, capsys):
    src = tmp_path / "q.txt"
    src.write_text(SAMPLE, encoding="utf-8")
    rc = cli_main(["plan", str(src), "-o", str(tmp_path / "o"),
                   "--title", "시험공장", "--paper", "A2"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "자기검증" in out
    assert "안전하다" in out           # 0건 해석 경고를 사람이 보게 한다
    assert (tmp_path / "o" / "요약.md").exists()


def test_cli_는_위반이_있어도_0을_돌려준다(tmp_path):
    """위반은 실패가 아니다. 도면을 못 만들었을 때만 1 이다."""
    src = tmp_path / "q.txt"
    src.write_text(SAMPLE, encoding="utf-8")
    assert cli_main(["plan", str(src), "-o", str(tmp_path / "o")]) == 0


def test_cli_는_파일이_없으면_1을_돌려준다(tmp_path, capsys):
    rc = cli_main(["plan", str(tmp_path / "없다.txt"), "-o", str(tmp_path / "o")])
    assert rc == 1
    assert "없음" in capsys.readouterr().out


def test_질의서에_없는_방을_요약_앞쪽에_내놓는다(tmp_path):
    """**발주처가 다음에 할 일**이다. 산출물 뒤에 묻어 두면 아무도 안 본다.

    동선을 못 그린 것이 우리 한계인지 질의서 한계인지 가려서 적는다.
    """
    from gxpai.scenario.cases import OSD

    r = generate_from_questionnaire(OSD.questionnaire, tmp_path / "out")
    md = (r.out_dir / "요약.md").read_text(encoding="utf-8")
    assert "질의서에 방이 없어서 못 그린 동선" in md
    assert "우리 한계가 아니라" in md
    assert "폐기물동선" in md
    assert "방 목록부터 고쳐야 한다" in md


# --- 판정 못 함을 통과와 가른다 (2026-07-31) --------------------------------

def test_판정_못_함은_위반도_통과도_아니다():
    """**0건은 '다 통과'처럼 보인다.** 재료가 없어 못 본 것과 갈라야 한다."""
    from gxpai.generate.selfcheck import run

    def 재료없음(pairs, views, cfg):
        return [{"rule": "X", "severity": "blocked", "판정": "못 함",
                 "이유": "등급표가 없다"}]

    def 진짜위반(pairs, views, cfg):
        return [{"severity": "critical", "message": "위반"}]

    res = run([], [("X-001", 재료없음), ("Y-001", 진짜위반)])
    assert len(res.violations) == 1          # 위반에 섞이지 않았다
    assert len(res.blocked) == 1
    assert res.blocked[0]["rule_id"] == "X-001"
    assert res.by_severity() == {"critical": 1}   # 집계도 안 틀어진다


def test_위반이_없어도_다_판정한_것이_아니다():
    from gxpai.generate.selfcheck import run

    def 재료없음(pairs, views, cfg):
        return [{"severity": "blocked", "이유": "층을 모른다"}]

    res = run([], [("X-001", 재료없음)])
    assert res.ok is True                    # 위반은 없다
    assert res.complete is False             # 그런데 다 본 것이 아니다
    assert "통과가 아니다" in res.verdict()


# --- 빈 시트를 조용히 내보내지 않는다 (2026-07-31) -----------------------------
#
# `높이표시도` 가 방별 값 0개로 나갔다. 도곽·범례 제목·문·치수가 다 있어
# **파일만 보면 멀쩡한 시트**라, 받는 사람은 시트가 있으니 값도 있다고 읽는다.

def _texts(p, layer=None):
    return [e.dxf.text for e in ezdxf.readfile(p).modelspace()
            if e.dxftype() == "TEXT" and (layer is None
                                          or e.dxf.layer == layer)]


def test_빈_시트를_내보내지_않는다(tmp_path):
    """`SAMPLE` 은 천장고를 안 준다. 그러면 높이표시도에 적을 값이 0건이다."""
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out")
    assert "높이표시도.dxf" not in {p.name for p in r.sheets}
    assert not (r.out_dir / "높이표시도.dxf").exists()
    gone = r.place["sheets_empty"]
    assert [g["도면명"] for g in gone] == ["높이표시도"]
    assert gone[0]["값"] == 0 and gone[0]["낸다"] is False


def test_안_낸_시트를_요약과_도면일람에_적는다(tmp_path):
    """**조용히 빼면 그런 시트가 원래 없는 것으로 읽힌다.**"""
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out")
    md = (r.out_dir / "요약.md").read_text(encoding="utf-8")
    assert "안 낸 시트 1장: 높이표시도" in md
    assert "값이 없는 것이지 **0 인 것이 아니다.**" in md
    dt = json.loads((r.out_dir / "실시도면_일람.json").read_text(encoding="utf-8"))
    assert [x["도면명"] for x in dt["안 낸 시트"]] == ["높이표시도"]
    assert any("높이표시도" in n for n in dt["읽을 때"])
    # 목록에는 없다 - 목록은 **낸 도면**의 목록이다
    assert "높이표시도" not in {x["도면명"] for x in dt["도면 목록"]}


def test_mark_로_부르면_내되_내용_없음을_박는다(tmp_path):
    """평면이라도 필요한 호출자를 위한 다른 쪽 선택지. **조용히는 안 된다.**"""
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out",
                                    empty_sheets="mark")
    p = r.out_dir / "높이표시도.dxf"
    assert p.exists()
    assert any("내용 없음" in t for t in _texts(p, "범례"))
    dt = json.loads((r.out_dir / "실시도면_일람.json").read_text(encoding="utf-8"))
    row = next(x for x in dt["도면 목록"] if x["도면명"] == "높이표시도")
    assert "내용 없음" in row["비고"]
    # 값이 있는 시트의 비고까지 더럽히면 안 된다
    assert all(x["비고"] is None for x in dt["도면 목록"]
               if x["도면명"] != "높이표시도")
    md = (r.out_dir / "요약.md").read_text(encoding="utf-8")
    assert "0건인 채로 낸 시트 1장: 높이표시도" in md


def test_전부_0건이면_첫_장은_남긴다(tmp_path):
    """**도면 0장짜리 산출물은 산출물이 아니다.**

    거르는 쪽으로만 기울면 방이 하나도 없을 때 DXF 가 통째로 사라진다.
    용지·축척도 첫 장 도곽에서 나온다. 첫 장만 남기되 `내용 없음` 을 박고,
    남긴 이유를 적는다.
    """
    r = generate_from_questionnaire("제목만 있고 표가 없다\n", tmp_path / "out")
    assert len(r.sheets) == 1
    assert r.frame["paper"]                    # 도곽이 살아 있다
    kept = [g for g in r.place["sheets_empty"] if g["낸다"]]
    assert [g["도면명"] for g in kept] == ["청정도 구분도"]
    assert "도곽이라도 남기려고" in kept[0]["이유"]
    dt = json.loads((r.out_dir / "실시도면_일람.json").read_text(encoding="utf-8"))
    assert "내용 없음" in dt["도면 목록"][0]["비고"]
    # 안 낸 시트도 안 낸 것으로 적힌다 - 정책만 보고 가르면 어긋난다
    assert len(dt["안 낸 시트"]) == len(r.place["sheets_empty"]) - 1


def test_빈_시트_정책은_두_가지뿐이다(tmp_path):
    """오타로 `skip` 이 아닌 값이 들어오면 **조용히 내보내는 쪽으로 흐른다.**"""
    import pytest

    with pytest.raises(ValueError):
        generate_from_questionnaire(SAMPLE, tmp_path / "out",
                                    empty_sheets="무시")


def test_값이_있는_시트는_안_걸러진다(tmp_path):
    """거르는 쪽으로 기울어 **값이 있는 시트까지 사라지면** 더 나쁘다."""
    rooms = SAMPLE + " | 충전 | 가충전실 | ● | ● | B | 인원수:4명\n"
    r = generate_from_questionnaire(rooms, tmp_path / "out")
    names = {p.name for p in r.sheets}
    assert {"청정도 구분도.dxf", "실간차압도.dxf", "환기횟수 표시도.dxf",
            "공조구분도.dxf", "중요도 구분도.dxf"} <= names


# --- 한 파일 안에서 시트 제목이 하나여야 한다 --------------------------------

def test_범례_제목이_시트_제목과_같다(tmp_path):
    """범례를 `SheetKind.title` 에서 뽑아 **한 파일에 제목이 둘**이었다.

    호출자가 첫 장 제목을 `제조소 평면도` 로 줘도 범례는 `청정도 구분도` 였다.
    """
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out",
                                    drawing_title="제조소 평면도")
    for p in r.sheets:
        leg = _texts(p, "범례")
        assert leg, p.name
        # 파일명 = 도곽 = 범례 첫 줄. 셋이 한 이름이다
        assert leg[0] == p.stem, (p.name, leg[0])
        assert p.stem in _texts(p, "도곽"), p.name


def test_동선_종합도_범례가_청정도_구분도라고_하지_않는다(tmp_path):
    """동선도는 `cleanliness` 를 바탕으로 그린다 - 그 이름이 새어 나왔었다."""
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out")
    p = next(x for x in r.sheets if x.stem == "동선 종합도")
    leg = _texts(p, "범례")
    assert leg[0] == "동선 종합도"
    # 등급이 하나도 안 실린 시트에 **등급 출처 주기**가 붙어 있었다
    assert not [t for t in leg if "등급은 질의서에서" in t]


# --- 요약의 시트 수가 실제와 같아야 한다 --------------------------------------

def test_요약의_시트_수가_실제_파일_수와_같다(tmp_path):
    """요약은 6장이라 적었는데 DXF 는 7개였다. **세는 것과 내는 것이 달랐다.**"""
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out")
    n = len(r.sheets)
    md = (r.out_dir / "요약.md").read_text(encoding="utf-8")
    line = next(x for x in md.splitlines() if x.startswith("- 뽑은 시트 "))
    assert line.startswith(f"- 뽑은 시트 {n}장: ")
    listed = line.split(": ", 1)[1].split(", ")
    assert listed == [p.stem for p in r.sheets]
    # 도면 목록도 같은 수·같은 이름이다
    dt = json.loads((r.out_dir / "실시도면_일람.json").read_text(encoding="utf-8"))
    assert [x["도면명"] for x in dt["도면 목록"]] == listed
    assert len({p.name for p in r.files if p.suffix == ".dxf"}) == n


def test_동선_종합도도_시트로_센다(tmp_path):
    """값 시트만 세면 늘 한 장이 모자란다."""
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out")
    assert "동선 종합도" in {x["도면명"] for x in r.place["sheets"]}


# --- 0건인 묶음은 '해당 없음'이라고 말한다 ------------------------------------

def test_훈증구역_0건이면_해당_없음이라고_적는다(tmp_path):
    """묶음 키만 있고 안이 비면 **'아직 안 채운 칸'으로 읽힌다.**"""
    r = generate_from_questionnaire(SAMPLE, tmp_path / "out")
    aj = json.loads((r.out_dir / "기류_에어락_인터락.json")
                    .read_text(encoding="utf-8"))
    fum = aj["훈증구역"]
    assert not fum["훈증구역"] and not fum["훈증 패스박스"]
    assert "해당 없음" in fum["판정"]
    assert "검토를 빠뜨린 것이 아니다" in fum["판정"]


# --- 세는 쪽과 그리는 쪽이 같아야 한다 ----------------------------------------

def test_세는_값과_그리는_값이_같다(tmp_path):
    """`count_values` 가 `build_sheet` 보다 후하면 빈 시트가 새어 나가고,
    박하면 값이 있는 시트가 사라진다. **둘이 어긋나는 것이 조용한 실패다.**
    """
    import ezdxf as _ez

    from gxpai.generate.assign import assign
    from gxpai.generate.dxf_writer import DEFAULT_LAYERS, save
    from gxpai.generate.layout_grid import layout
    from gxpai.generate.sheets import KINDS, build_sheet, count_values
    from gxpai.ingest.questionnaire import parse_text

    shapes = layout(parse_text(SAMPLE))
    shapes[0].ceiling_h_m = 3.0
    assigns = assign(shapes)
    for kind in KINDS:
        doc = build_sheet(shapes, assigns, kind)
        p = tmp_path / f"{kind}.dxf"
        save(doc, p)
        drawn = len([e for e in _ez.readfile(str(p)).modelspace()
                     if e.dxftype() == "TEXT"
                     and e.dxf.layer == DEFAULT_LAYERS["grade"]])
        assert count_values(shapes, assigns, kind) == drawn, kind
