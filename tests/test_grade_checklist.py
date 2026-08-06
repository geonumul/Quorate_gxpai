"""점검표 채점기 시험. **레이어 이름과 파일 이름으로는 통과하지 못한다.**

2026-07-31 에 실제 산출물로 재채점했더니 채점기가 13개를 과대평가했다.
    `'구조' in layers`               레이어는 7장 전부에 정의돼 있고 엔티티는 0개
    `'실시도면_일람.json' in files`   도면번호 7행이 전부 빈 문자열
    `'기류_에어락_인터락.json' in files` 에어락 유형이 도면 7장에 0건

여기 시험은 그 셋이 **되살아나면 잡히게** 하려고 쓴 것이다.
방식은 하나다 - **전부 채운 판을 만들어 두고 하나씩 무너뜨린다.**
그래야 "무너뜨린 그 하나 때문에 떨어졌다"가 증명된다. 하나만 세워 놓고
보면 다른 이유로 떨어져도 통과한 것처럼 읽힌다.
"""
from __future__ import annotations

import copy
import json

import pytest

from gxpai.scenario.grade import (
    _FLOW_LAYERS,
    CHECKLIST,
    CHECKS,
    DATA_ONLY,
    EMPTY,
    MANUAL,
    MISSING,
    NOT_PRODUCED,
    OK,
    PARTIAL,
    STATE_KO,
    STATES,
    grade_dxf,
    to_markdown,
)

# ── 전부 채운 판 ────────────────────────────────────────────────
FULL_ENTS = {
    "크린판넬": 2, "RoomName": 2, "도곽": 20, "기류": 5, "인터락": 3,
    "차압계": 3, "사용점": 2, "패스박스": 2, "치수": 9, "구조": 4,
    **{lyr: 1 for lyr in _FLOW_LAYERS.values()},
}
FULL_KINDS = {("치수", "DIMENSION"): 6}
FULL_TEXTS = [
    "(Grade D)", "(Grade D)", "Grade D", "X1", "12.5Pa", "10회/hr 이상",
    "(LEVEL 1)", "(LEVEL 2)", "H=2.7m", "Cascade", "22±2℃", "65%RH",
    "CCTV", "Mouse Hole", "EL.+200",
]
FULL_FRAMES = [["Drawing Title:", "청정도 구분도", "A", "2022-09-23",
                "For Review"]]
FULL_TABLES = {
    "면적표": [
        {"room_no": "001", "name": "칭량실", "grade": "D",
         "area_m2": 16.0, "width_mm": 4000.0, "depth_mm": 4000.0},
        {"room_no": "002", "name": "타정실", "grade": "D",
         "area_m2": 20.0, "width_mm": 5000.0, "depth_mm": 4000.0},
    ],
    "AHU 일람": [
        {"AHU": "AHU-1", "온도_공정": "20~25℃", "온도_디자인": "22±2℃",
         "습도_공정": "70%RH 이하", "습도_디자인": "65%RH 이하"},
        {"AHU": "AHU-2", "온도_공정": "20~25℃", "온도_디자인": "22±2℃",
         "습도_공정": "70%RH 이하", "습도_디자인": "65%RH 이하"},
    ],
    "사용점": [{"유틸리티": ["PW"], "수량": 1, "설치 위치": "벽면 H=1200"}],
    "훈증구역": {"훈증구역": [{"방번호": "003"}], "읽을 때": ["주의"]},
    "관찰설비": {"표": [{"방번호": "003", "종류": "CCTV"}], "주의": ["주의"]},
    "에어락 유형": [{"방번호": "020", "유형": "Cascade"}],
    "문 일람표": [{"번호": "D001", "위치": "칭량실 ↔ 복도", "폭(mm)": 900,
                 "높이(mm)": 2100, "종류": "여닫이", "재질": "SUS",
                 "인터락": "없음"}],
    "벽체 일람": [{"구분": "실간 칸막이벽", "두께(mm)": 50.0,
                 "심재": "그라스울", "마감": "도장", "내화등급": "비내화"}],
    "도면 목록": [{"순번": 1, "도면명": "청정도 구분도",
                 "도면번호": "GX-001", "축척": "1/150"}],
    "마감 일람": [{"구분": "칭량실", "바닥": "에폭시", "벽": "판넬",
                 "천장": "판넬"}],
    "구조": {"구조 종류": "철근콘크리트 라멘조", "기둥": [{"x": 0, "y": 0}]},
}


def run(**over) -> dict:
    """전부 채운 판을 한 군데만 바꿔서 돌린다."""
    kw = dict(produced_entities=copy.deepcopy(FULL_ENTS),
              produced_kinds=copy.deepcopy(FULL_KINDS),
              produced_texts=list(FULL_TEXTS),
              sheet_frames=copy.deepcopy(FULL_FRAMES),
              tables=copy.deepcopy(FULL_TABLES))
    kw.update(over)
    r = grade_dxf(None, **kw)
    return {i["key"]: i["state"] for i in r["items"]}


def less(key: str, value):
    """`tables` 에서 표 하나만 바꾼다."""
    t = copy.deepcopy(FULL_TABLES)
    if value is None:
        t.pop(key)
    else:
        t[key] = value
    return {"tables": t}


# ── 판정 값 ────────────────────────────────────────────────────
def test_판정이_여섯_가지다():
    """셋(`ok/missing/manual`)뿐이면 `부분` 과 `빈 표` 를 담을 칸이 없고,
    담을 칸이 없으면 애매한 것이 전부 `낸다` 로 올라간다."""
    assert STATES == (OK, PARTIAL, EMPTY, DATA_ONLY, MISSING, MANUAL)
    assert set(STATE_KO) == set(STATES)
    assert STATE_KO[PARTIAL] == "부분"
    assert STATE_KO[EMPTY] == "빈 표"
    assert STATE_KO[DATA_ONLY] == "자료만 있음"


def test_요약이_여섯_칸을_다_센다():
    """한 칸이라도 빠지면 그 판정을 받은 항목이 합계에서 사라진다."""
    r = grade_dxf(None, produced_entities=FULL_ENTS, tables=FULL_TABLES)
    for st in ("CD", "BD", "실시"):
        s = r["summary"][st]
        assert set(STATES) <= set(s)
        assert sum(s[k] for k in STATES) == s["total"]


def test_모든_항목이_판정되거나_못_만든다고_적혀_있다():
    """**조용히 `못 냄` 으로 떨어지는 항목이 없어야 한다.**

    판정기를 안 붙인 것과 재료가 없는 것은 다르다. 섞이면 "왜 0점인가"를
    아무도 못 센다. 항목을 늘리면 판정기를 붙이든 `NOT_PRODUCED` 에
    이유를 적든 둘 중 하나를 해야 이 시험이 통과한다.
    """
    state = run()
    manual = {i.key for i in CHECKLIST if i.check == "manual"}
    for k, v in state.items():
        if k in manual or k in NOT_PRODUCED:
            continue
        assert v != MISSING, f"{k} 에 판정기가 없다"
    assert set(NOT_PRODUCED) <= {i.key for i in CHECKLIST}
    for k, why in NOT_PRODUCED.items():
        assert why.strip(), f"{k} 를 왜 못 내는지 안 적었다"
        assert state[k] == MISSING


def test_검사_방법에_레이어_이름이_없다():
    """`dxf_layer` 를 없앴다. **레이어 이름은 아무것도 증명하지 않는다.**"""
    for i in CHECKLIST:
        assert i.check in CHECKS, f"{i.key} 의 검사 방법 `{i.check}`"
    assert "dxf_layer" not in CHECKS
    assert "file" not in CHECKS


def test_전부_채우면_전부_낸다():
    """무너뜨리기 전의 판이 성한지부터 본다. 여기가 깨지면 아래가 전부 거짓이다."""
    state = run()
    manual = {i.key for i in CHECKLIST if i.check == "manual"}
    for k, v in state.items():
        if k in manual or k in NOT_PRODUCED:
            continue
        assert v == OK, f"{k} 가 {STATE_KO[v]}"


# ── 레이어 이름 -> 엔티티 수 ────────────────────────────────────
@pytest.mark.parametrize(("key", "layer"), [
    ("plan", "크린판넬"), ("room_name", "RoomName"), ("frame", "도곽"),
    ("airflow_arrow", "기류"), ("interlock", "인터락"), ("gauge", "차압계"),
    ("opening", "패스박스"),
    *((k, lyr) for k, lyr in _FLOW_LAYERS.items()),
])
def test_레이어가_비면_낸_것이_아니다(key, layer):
    """**레이어는 정의만 해 놓고 엔티티가 0개일 수 있다.**

    `produced_layers` 에 이름을 다 넣어 줘도 엔티티가 0이면 떨어져야 한다.
    이것이 `구조` 에서 실제로 난 일이다.
    """
    ents = copy.deepcopy(FULL_ENTS)
    ents[layer] = 0
    state = run(produced_entities=ents,
                produced_layers=set(FULL_ENTS) | {"구조"})
    assert state[key] != OK, f"{layer} 가 비었는데 {key} 가 통과했다"


def test_구조는_기둥이_그려졌을_때만_낸다():
    """주석은 "기둥이 실제로 그려졌을 때만" 이라고 적어 놓고 코드는
    레이어 이름만 봤다. **제일 큰 과대평가였다.**

    그리고 레이어도 표도 있는데 둘 다 비면 `못 냄` 이 아니라 `빈 표` 다 -
    파일과 키가 나가니까 받는 사람은 있다고 읽는다.
    """
    ents = copy.deepcopy(FULL_ENTS)
    ents["구조"] = 0
    assert run(produced_entities=ents, produced_layers={"구조"})["structure"] \
        == EMPTY
    t = copy.deepcopy(FULL_TABLES)
    t.pop("구조")
    assert run(produced_entities=ents, tables=t)["structure"] == MISSING


def test_치수는_DIMENSION_이_있어야_낸다():
    """치수 레이어에 글자만 찍는 것은 **적은 것**이지 **잰 것**이 아니다.
    실제 산출물은 DIMENSION 엔티티가 0개였다."""
    assert run(produced_kinds={})["dim"] == PARTIAL
    ents = copy.deepcopy(FULL_ENTS)
    ents["치수"] = 0
    assert run(produced_entities=ents, produced_kinds={})["dim"] == MISSING


# ── 파일 이름 -> 표 채움률 ──────────────────────────────────────
def test_도면번호가_빈_문자열이면_부분이다():
    """`''` 는 채운 것이 아니다. 실제 산출물은 7행 전부 `''` 였는데
    `'실시도면_일람.json' in files` 로 통과했다."""
    rows = [{"순번": 1, "도면명": "청정도 구분도", "도면번호": "", "축척": "1/150"}]
    assert run(**less("도면 목록", rows))["sheet_index"] == PARTIAL


def test_문_일람표는_요구한_열이_다_차야_낸다():
    """항목이 요구한 것은 번호·크기·**재질·인터락** 넷이다.
    실제 산출물은 높이·종류·재질·인터락이 0/72 였다."""
    rows = [{"번호": "D001", "위치": "칭량실 ↔ 복도", "폭(mm)": 900,
             "높이(mm)": None, "종류": None, "재질": None, "인터락": None}]
    assert run(**less("문 일람표", rows))["door_schedule"] == PARTIAL
    assert run(**less("문 일람표", []))["door_schedule"] == EMPTY
    assert run(**less("문 일람표", None))["door_schedule"] == MISSING


def test_벽체_일람은_JSON_을_본다():
    """옛 채점기는 `dxf_text` 로 봐서 3행이 실재하는데도 `못 냄` 을 줬다 -
    **과소평가**다. 과대평가만 고치면 반대쪽이 남는다."""
    rows = [{"구분": "실간 칸막이벽", "두께(mm)": 50.0,
             "심재": None, "마감": None, "내화등급": None}]
    assert run(**less("벽체 일람", rows))["wall_type"] == PARTIAL


def test_면적표는_행이_다_차야_낸다():
    rows = [{"room_no": "001", "name": "칭량실", "grade": "D",
             "area_m2": None, "width_mm": None, "depth_mm": None}]
    assert run(**less("면적표", rows))["area_table"] == PARTIAL


# ── 빈 표 / 자료만 있음 ────────────────────────────────────────
def test_빈_표와_못_냄을_구분한다():
    """점수로는 같은 0점인데 **빈 표 쪽이 더 나쁘다.**
    파일과 키가 나가니까 받는 사람은 있다고 읽는다."""
    assert run(**less("훈증구역", {"훈증구역": [], "읽을 때": ["주의"]}))[
        "fumigation"] == EMPTY
    assert run(**less("훈증구역", None))["fumigation"] == MISSING


def test_JSON_에만_있고_도면에_없으면_자료만_있음이다():
    """에어락 유형·온습도·관찰설비 셋 다 이 함정이었다.
    JSON 에는 값이 있는데 **도면 7장에 글자가 0건**인데도 `낸다` 가 나왔다."""
    texts = [t for t in FULL_TEXTS
             if t not in ("Cascade", "22±2℃", "65%RH", "CCTV")]
    state = run(produced_texts=texts)
    assert state["airlock_type"] == DATA_ONLY
    assert state["temp_humid"] == DATA_ONLY
    assert state["observation"] == DATA_ONLY


def test_천장고는_빈_시트가_나가면_빈_표다(tmp_path):
    """`높이표시도.dxf` 가 방별 값 0개인 채로 파일로 나가고 도면 목록
    5번에도 올라갔다. 채점은 못 넘었는데 산출물은 나간다."""
    texts = [t for t in FULL_TEXTS if not t.startswith("H=")]
    assert run(produced_texts=texts)["height"] == MISSING
    # 시트가 실재하는지는 파일 이름으로 안다 - 그래서 DXF 를 하나 만든다
    import ezdxf
    doc = ezdxf.new()
    doc.saveas(tmp_path / "높이표시도.dxf")
    state = {i["key"]: i["state"] for i in
             grade_dxf([str(tmp_path / "높이표시도.dxf")], tables={})["items"]}
    assert state["height"] == EMPTY


# ── 문구·개수 판정 ─────────────────────────────────────────────
def test_공조_구분은_계통이_등급_구역보다_적으면_부분이다():
    """실제 산출물은 계통이 `AHU-P-G` 하나뿐이었다.
    **구분이 하나면 구분도가 아니다.**"""
    t = copy.deepcopy(FULL_TABLES)
    t["AHU 일람"] = [t["AHU 일람"][0]]
    t["면적표"][1]["grade"] = "CNC"       # 등급 구역 2개, 계통 1개
    state = {i["key"]: i["state"] for i in grade_dxf(
        None, produced_entities=FULL_ENTS, produced_texts=FULL_TEXTS,
        sheet_frames=FULL_FRAMES, tables=t)["items"]}
    assert state["hvac_zone"] == PARTIAL


def test_중요도는_등급_있는_방보다_적으면_부분이다():
    """전실 2실이 빠졌는데 `(LEVEL ` 글자 하나로 통과했다."""
    texts = [t for t in FULL_TEXTS if t != "(LEVEL 2)"]
    assert run(produced_texts=texts)["importance"] == PARTIAL


def test_표제란은_Rev_날짜가_있어야_낸다():
    """`'Drawing Title:' in texts` 하나로 통과했는데 Rev 값은 0개였다.
    라벨은 값이 없어도 늘 찍힌다."""
    labels = [["Drawing Title:", "청정도 구분도", "Rev.No.", "Date"]]
    assert run(sheet_frames=labels)["titleblock"] == PARTIAL
    assert run(sheet_frames=[])["titleblock"] == MISSING


def test_사용점은_수량과_설치_위치를_본다():
    """자리는 찍었는데 수량·설치 위치가 전부 null 이었다."""
    rows = [{"유틸리티": ["PW"], "수량": None, "설치 위치": None}]
    assert run(**less("사용점", rows))["usepoint"] == PARTIAL


def test_개구부는_셋_다_있어야_낸다():
    """항목이 요구하는 것은 패스박스·마우스홀·에어커튼 셋이다."""
    texts = [t for t in FULL_TEXTS if t != "Mouse Hole"]
    assert run(produced_texts=texts)["opening"] == PARTIAL


def test_항목_문구가_산출물보다_큰_것을_요구하지_않는다():
    """`면적표(용적률 산정)` 은 영영 `부분` 이다 - 우리가 내는 것은 벽 두께·
    코어가 빠진 실면적이고 JSON 스스로 그렇게 적어 놨다.
    용적률 연면적은 **따로 세울 항목**이지 이 항목이 아니다."""
    what = {i.key: i.what for i in CHECKLIST}
    assert what["area_table"] == "실면적표"
    assert "용적률" not in what["area_table"]


# ── 곁딸린 JSON 을 스스로 찾는다 ────────────────────────────────
def test_표를_DXF_옆에서_찾는다(tmp_path):
    """부르는 쪽을 안 고쳐도 표를 읽을 수 있어야 한다.
    `data_dir` 를 안 주면 **DXF 가 있는 폴더**를 본다."""
    import ezdxf
    doc = ezdxf.new()
    doc.saveas(tmp_path / "청정도 구분도.dxf")
    (tmp_path / "실시도면_일람.json").write_text(json.dumps(
        {"도면 목록": [{"순번": 1, "도면명": "청정도 구분도",
                     "도면번호": "", "축척": "1/150"}]},
        ensure_ascii=False), encoding="utf-8")
    state = {i["key"]: i["state"] for i in
             grade_dxf([str(tmp_path / "청정도 구분도.dxf")])["items"]}
    assert state["sheet_index"] == PARTIAL      # 파일은 있는데 도면번호가 비었다


def test_블록_안의_엔티티도_센다(tmp_path):
    """`INSERT` 를 그냥 세면 블록 안의 선을 통째로 놓친다.
    지금 생성기는 블록을 안 쓰지만, 쓰기 시작하는 날 채점기가 조용히 0을 센다.
    **블록 안 레이어 `0` 은 CAD 규칙대로 INSERT 의 레이어로 친다.**
    """
    import ezdxf
    doc = ezdxf.new()
    blk = doc.blocks.new("벽")
    blk.add_lwpolyline([(0, 0), (1, 0), (1, 1)])          # 레이어 0
    doc.layers.add("크린판넬")
    doc.modelspace().add_blockref("벽", (0, 0), dxfattribs={"layer": "크린판넬"})
    doc.saveas(tmp_path / "청정도 구분도.dxf")
    state = {i["key"]: i["state"] for i in grade_dxf(
        [str(tmp_path / "청정도 구분도.dxf")], tables={})["items"]}
    assert state["plan"] == OK


# ── 보고서 ─────────────────────────────────────────────────────
def test_점검표_문서가_여섯_판정을_다_적는다():
    """`부분` 과 `빈 표` 가 문서에 안 보이면 늘린 의미가 없다."""
    md = to_markdown(grade_dxf(None, produced_entities={}, tables={}))
    for ko in STATE_KO.values():
        assert ko in md
    assert "제일 위험하다" in md
