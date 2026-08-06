"""등급 -> 차압·환기횟수·공조계통 배정 시험.

**여기서 지키는 것은 값이 아니라 겸손이다.** 배정값은 제안이고, 우리가 그 사실을
잃지 않는지를 본다. 값만 맞고 출처가 사라지면 검수자가 확정값으로 읽는다.
"""
from __future__ import annotations

from gxpai.generate.assign import (
    DESIGN_ACH,
    PROCESS_ACH,
    STEP_PA,
    assign,
    pressure_ladder,
    to_room_map,
)
from gxpai.generate.dxf_writer import RoomShape


def _room(no, grade=None):
    return RoomShape(room_no=no, name=no, grade=grade,
                     polygon=[(0, 0), (1, 0), (1, 1)])


# ───────────────────────────── 계단
def test_979_계단을_재현한다():
    """실제 도면(979 B1F 실간차압도)의 값이 나와야 한다.

    0 - 7.5 - 20 - 32.5 - 45 - 57.5. 우리가 고른 수가 아니라 도면의 수다.
    """
    lad = pressure_ladder(["NC", "CNC", "D", "C", "B", "A"])
    assert lad == {"NC": 0.0, "CNC": 7.5, "D": 20.0,
                   "C": 32.5, "B": 45.0, "A": 57.5}


def test_첫_칸만_7_5_이고_나머지는_12_5():
    lad = pressure_ladder(["NC", "CNC", "D", "C"])
    steps = list(lad.values())
    assert steps[1] - steps[0] == 7.5
    assert all(b - a == STEP_PA for a, b in zip(steps[1:], steps[2:], strict=False))


def test_등급이_하나면_계단이_없다():
    """전부 D 인 시설에 차압을 만들어 내면 안 된다. 계단은 등급 차이에서 나온다."""
    assert pressure_ladder(["D", "D", "D"]) == {"D": 0.0}


def test_쓰인_등급만_올린다():
    """C 가 없는 시설이면 D 다음 칸이 곧 B 다. 빈 칸을 채우지 않는다."""
    lad = pressure_ladder(["NC", "D", "B"])
    assert lad == {"NC": 0.0, "D": 7.5, "B": 20.0}


def test_모르는_등급은_계단에_넣지_않는다():
    lad = pressure_ladder(["D", "C", "Grade Z", None, ""])
    assert set(lad) == {"D", "C"}


# ───────────────────────────── 배정
def test_등급이_없으면_아무것도_배정하지_않는다():
    """**0Pa 로 채우면 동압이라고 말하는 것이 된다.** 모르는 것은 비워 둔다."""
    a = assign([_room("001")])[0]
    assert a.pressure_pa is None
    assert a.ach is None
    assert a.ahu is None
    assert "모른다" in a.source["판단"]


def test_설계요구값을_쓴다_공정요구값이_아니라():
    """1068·1089 는 Process 와 Design 두 수를 준다. 판정에는 Design 을 쓴다."""
    rooms = [_room("001", "B"), _room("002", "C"), _room("003", "D")]
    got = {a.room_no: a.ach for a in assign(rooms)}
    assert got["001"] == DESIGN_ACH["B"] == 45.0
    assert got["002"] == DESIGN_ACH["C"] == 35.0
    assert got["003"] == DESIGN_ACH["D"] == 22.0
    # 공정요구값과 다르다는 것 자체가 요점이다
    assert PROCESS_ACH["B"] < DESIGN_ACH["B"]


def test_안전율_하나로_계산하지_않는다():
    """비율이 등급마다 다르다(1.125 / 1.17 / 1.10). 하나로 곱하면 틀린다."""
    ratios = {g: DESIGN_ACH[g] / PROCESS_ACH[g] for g in ("B", "C", "D")}
    assert len(set(round(v, 3) for v in ratios.values())) == 3


def test_무균은_공조계통을_따로_뽑는다():
    """1068 `P1AHU1(Grade C, D, CNC)` / `P1AHU2(Grade B)`."""
    m = to_room_map(assign([_room("001", "B"), _room("002", "A"),
                            _room("003", "C"), _room("004", "D")]))
    assert m["001"].ahu == m["002"].ahu            # A·B 는 같은 무균 계통
    assert m["003"].ahu == m["004"].ahu            # C·D 는 일반 계통
    assert m["001"].ahu != m["003"].ahu


def test_배정마다_출처가_붙는다():
    """**출처 없는 배정은 도면값과 구분이 안 된다.**"""
    a = assign([_room("001", "C")])[0]
    assert set(a.source) >= {"pressure", "ach", "ahu"}
    assert "제안" in a.source["pressure"]
    assert "979" in a.source["pressure"]


def test_프로파일이_이긴다():
    """시설이 다른 표를 주면 우리 기본값이 아니라 그것을 쓴다."""
    a = assign([_room("001", "D")], design_ach={"D": 15.0}, step_pa=10.0)[0]
    assert a.ach == 15.0


def test_계단_간격을_바꾸면_따라간다():
    rooms = [_room("001", "NC"), _room("002", "D"), _room("003", "C")]
    got = [a.pressure_pa for a in assign(rooms, step_pa=10.0)]
    assert got == [0.0, 7.5, 17.5]


def test_방_순서를_유지한다():
    rooms = [_room("003", "C"), _room("001", "D"), _room("002")]
    assert [a.room_no for a in assign(rooms)] == ["003", "001", "002"]


# ───────────────────────────── AHU 일람 (온습도)
def test_온습도는_방이_아니라_AHU_에_붙는다():
    """도면이 그렇게 해 놓았고 실제로 그것이 맞다.

    한 AHU 가 여러 방에 **같은 공기**를 보낸다. 방마다 적으면 한 계통 안에서
    값이 달라도 안 보인다.
    """
    from gxpai.generate.assign import ahu_table

    rooms = [_room("001", "B"), _room("002", "C"), _room("003", "D")]
    rows = ahu_table(assign(rooms))
    assert rows
    assert all("온도_디자인" in r for r in rows)
    # 방 수만큼이 아니라 **계통 수**만큼 나온다
    assert len(rows) < len(rooms)


def test_무균_계통은_온도가_더_낮다():
    """1089 `P1AHU2(Grade B)` 공정 18~24℃ / 디자인 21±2℃.

    일반 계통(20~25 / 22±2)보다 낮고 좁다.
    """
    from gxpai.generate.assign import ahu_table

    rows = {r["AHU"]: r for r in
            ahu_table(assign([_room("001", "B"), _room("002", "D")]))}
    ster = next(r for k, r in rows.items() if k.endswith("-B"))
    gen = next(r for k, r in rows.items() if not k.endswith("-B"))
    assert ster["온도_공정"] == "18~24℃"
    assert gen["온도_공정"] == "20~25℃"


def test_공정과_디자인_두_값을_다_적는다():
    """**환기횟수와 같은 2단 구조다.** 디자인이 공정보다 엄격하다."""
    from gxpai.generate.assign import ahu_table

    for r in ahu_table(assign([_room("001", "C")])):
        assert r["온도_공정"] and r["온도_디자인"]
        assert r["습도_공정"] and r["습도_디자인"]


def test_모르는_것은_비운다():
    """Terminal HEPA 여부와 RA 비율은 공정이 정한다."""
    from gxpai.generate.assign import ahu_table

    for r in ahu_table(assign([_room("001", "C")])):
        assert r["SA 필터"] is None
        assert r["RA 비율"] is None
        assert "한 설계사의 값" in r["근거"]


def test_프로파일이_온습도를_이긴다():
    """저습 구역은 40%RH, 냉장실은 3~7℃ 다. 시설마다 다르다."""
    from gxpai.generate.assign import ahu_table

    mine = {"무균": {"온도_공정": "2~8℃", "온도_디자인": "3~7℃",
                   "습도_공정": "-", "습도_디자인": "-"},
            "일반": {"온도_공정": "2~8℃", "온도_디자인": "3~7℃",
                   "습도_공정": "-", "습도_디자인": "-"}}
    rows = ahu_table(assign([_room("001", "C")]), conditions=mine)
    assert rows[0]["온도_디자인"] == "3~7℃"


def test_등급이_없는_방은_AHU_일람에_안_들어간다():
    """AHU 를 배정하지 않았으니 셀 것도 없다."""
    from gxpai.generate.assign import ahu_table

    assert ahu_table(assign([_room("001")])) == []


# ─────────────────────────────────────────────────────────────────────
# 2026-07-31. **생성기와 검사기가 서로 싸우고 있었다.**
#
# 생성기는 979 도면 실측 계단(첫 칸 7.5Pa), 검사기는 1068·1089 주기의
# `10~15Pa`. 서로 다른 시설의 값이라 **우리가 만든 도면이 우리 규칙에 걸렸다.**
# 실제 발주처 질의서로 돌렸더니 CNC->D 경계에서 위반 9건.
# ─────────────────────────────────────────────────────────────────────

def test_첫_칸을_부르는_쪽이_정할_수_있다():
    """`first_step_pa` 를 안 넘기면 979 기본값 7.5 가 그대로 나갔다."""
    from gxpai.generate.assign import pressure_ladder
    g = ["NC", "CNC", "D", "C"]
    assert pressure_ladder(g)["CNC"] == 7.5                    # 기본값은 그대로
    assert pressure_ladder(g, None, 12.5, 12.5)["CNC"] == 12.5  # 넘기면 바뀐다


def test_검사기준에서_계단을_뽑는다():
    from gxpai.generate.pipeline import _pressure_step
    # 범위를 주면 **가운데**를 쓴다. 하한에 딱 붙이면 반올림 한 번에 미달이 된다
    assert _pressure_step({"diff_grade_pa": [10, 15]}) == (12.5, 12.5)
    # 상한이 없는 발주처(`[12, 999]`)는 하한의 1.25배까지로 본다
    fs, st = _pressure_step({"diff_grade_pa": [12, 999]})
    assert fs == st and 12.0 < fs <= 15.0
    # 기준이 없으면 979 실측 그대로 둔다. **없는 기준을 지어내지 않는다**
    from gxpai.generate.assign import FIRST_STEP_PA, STEP_PA
    assert _pressure_step({}) == (FIRST_STEP_PA, STEP_PA)


def test_계단이_검사기준을_만족한다():
    """이 시험이 곧 '우리끼리 안 싸운다'는 뜻이다."""
    from gxpai.generate.assign import pressure_ladder
    from gxpai.generate.pipeline import _pressure_step
    lo, hi = 10.0, 15.0
    fs, st = _pressure_step({"diff_grade_pa": [lo, hi]})
    lad = pressure_ladder(["NC", "CNC", "D", "C", "B"], None, st, fs)
    v = sorted(lad.values())
    for a, b in zip(v, v[1:]):
        assert lo <= b - a <= hi, f"{a} -> {b} 가 기준 밖이다"
