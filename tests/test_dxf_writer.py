"""DXF 생성기 시험 - **써서 다시 읽어 같은지 본다**(왕복 검증).

모듈 3(DXF 생성기)의 첫 시트. 목표는 하나다.
**AutoCAD 에서 열리고, 방과 등급이 보이고, 우리가 넣은 값이 그대로 다시 읽히는 DXF.**

그림이 맞는지는 사람이 봐야 한다. 그러나 **값이 보존되는지는 시험이 볼 수 있다.**
써 놓고 안 읽히는 DXF 를 "생성 완료"라고 말하지 않기 위해 왕복으로 확인한다.

## 2026-07-31 개정 - 벽이 두께를 갖게 되면서 깬 시험 두 개

`방 폴리라인 한 줄` 을 세던 두 시험을 고쳤다. **이제 방마다 폴리라인을 안 그린다.**
벽 목록을 먼저 만들고(붙은 방은 벽 하나를 공유) 두께에서 안·바깥 두 줄을 낸다.
그래서 폴리라인 수가 `방 수` 가 아니라 `벽 수 x 2` 다. 근거는
`90_임시작업\\0728분석_2026-07-29\\out\\실시도면_작도법.md` ① - 5개 시설 전부
벽이 두 줄이고 겹쳐 그은 곳이 없다.
"""
from __future__ import annotations

import ezdxf

from gxpai.generate.doors import Door
from gxpai.generate.dxf_writer import (
    GRADE_COLORS,
    RoomShape,
    SheetSpec,
    _centroid,
    build_cleanliness_sheet,
    build_walls,
    door_leaves,
    inset_polygon,
    save,
    split_walls_at_doors,
    wall_faces,
)


def _box(x0, y0, w, h):
    return [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]


ROOMS = [
    RoomShape("3101", "(N)타정1실", "D", _box(0, 0, 6000, 5000)),
    RoomShape("3102", "무균충전실", "B", _box(6000, 0, 5000, 5000)),
    RoomShape("3103", "일반복도", "CNC", _box(0, 5000, 11000, 2500)),
]


def test_쓰고_다시_읽으면_방이_그대로_있다(tmp_path):
    doc = build_cleanliness_sheet(ROOMS)
    p = tmp_path / "out" / "청정도.dxf"
    save(doc, p)
    assert p.exists()

    back = ezdxf.readfile(p)
    msp = back.modelspace()
    polys = [e for e in msp if e.dxftype() == "LWPOLYLINE"]
    # 벽면선(벽 수 x 2) + 범례 견본 3개.
    #   **방 수와 무관하다** - 붙은 방은 벽을 공유하기 때문이다
    assert len(polys) == len(build_walls(ROOMS)) * 2 + 3
    texts = {e.dxf.text for e in msp if e.dxftype() == "TEXT"}
    assert "(N)타정1실" in texts
    assert "무균충전실" in texts
    assert "일반복도" in texts


def test_등급_글자가_방마다_붙는다(tmp_path):
    doc = build_cleanliness_sheet(ROOMS)
    p = tmp_path / "a.dxf"
    save(doc, p)
    texts = [e.dxf.text for e in ezdxf.readfile(p).modelspace()
             if e.dxftype() == "TEXT"]
    assert "(Grade D)" in texts
    assert "(Grade B)" in texts
    assert "(Grade CNC)" in texts


def test_등급색이_도면에서_잰_값으로_들어간다(tmp_path):
    """색은 우리가 정한 것이 아니라 범례를 픽셀로 재서 얻은 값이다."""
    doc = build_cleanliness_sheet(ROOMS)
    p = tmp_path / "a.dxf"
    save(doc, p)
    hatches = [e for e in ezdxf.readfile(p).modelspace()
               if e.dxftype() == "HATCH"]
    got = {h.rgb for h in hatches}
    for g in ("D", "B", "CNC"):
        h = GRADE_COLORS[g].lstrip("#")
        assert (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)) in got


def test_등급을_모르면_칠하지_않는다(tmp_path):
    """모르는 것을 NC 로 칠하면 도면이 거짓말을 한다."""
    rooms = [RoomShape("1", "미정실", None, _box(0, 0, 3000, 3000))]
    doc = build_cleanliness_sheet(rooms)
    p = tmp_path / "a.dxf"
    save(doc, p)
    msp = ezdxf.readfile(p).modelspace()
    assert not [e for e in msp if e.dxftype() == "HATCH"]
    # 방 경계와 이름은 그린다
    assert [e for e in msp if e.dxftype() == "LWPOLYLINE"]
    assert "미정실" in {e.dxf.text for e in msp if e.dxftype() == "TEXT"}


def test_범례는_쓰인_등급만_싣는다(tmp_path):
    """864 내용고형제 작업소가 제형에 맞는 표만 실었다(관찰기록 024).

    안 쓰는 등급을 실으면 검수자가 있는 줄 알고 찾는다.
    """
    rooms = [RoomShape("1", "타정실", "D", _box(0, 0, 3000, 3000))]
    doc = build_cleanliness_sheet(rooms)
    p = tmp_path / "a.dxf"
    save(doc, p)
    texts = [e.dxf.text for e in ezdxf.readfile(p).modelspace()
             if e.dxftype() == "TEXT"]
    assert "Grade D" in texts
    assert "Grade B" not in texts
    assert "Grade A" not in texts


def test_레이어_이름을_설정으로_바꿀_수_있다(tmp_path):
    """설계사마다 다르다. TXT/RM/ROOMNAME, 크린판넬/판넬벽(내벽)."""
    sp = SheetSpec(layers={"wall": "1-판넬벽(내벽)", "room_name": "TXT",
                           "grade": "GRADE", "fill": "FILL",
                           "legend": "LEGEND"})
    doc = build_cleanliness_sheet(ROOMS, sp)
    p = tmp_path / "a.dxf"
    save(doc, p)
    back = ezdxf.readfile(p)
    assert "1-판넬벽(내벽)" in back.layers
    assert "TXT" in back.layers
    walls = [e for e in back.modelspace()
             if e.dxftype() == "LWPOLYLINE" and e.dxf.layer == "1-판넬벽(내벽)"]
    # 벽 하나에 면선 두 줄. 예전에는 방 수(3)를 셌다
    assert len(walls) == len(build_walls(ROOMS)) * 2


def test_시설별_색을_바꿀_수_있다(tmp_path):
    """기준값은 매번 발주처가 준다. 기본값은 기본값일 뿐이다."""
    sp = SheetSpec(palette={"D": "#FF0000"})
    doc = build_cleanliness_sheet(
        [RoomShape("1", "타정실", "D", _box(0, 0, 3000, 3000))], sp)
    p = tmp_path / "a.dxf"
    save(doc, p)
    hatches = [e for e in ezdxf.readfile(p).modelspace()
               if e.dxftype() == "HATCH"]
    assert (255, 0, 0) in {h.rgb for h in hatches}


def test_L자_방의_중심이_벽으로_나가지_않는다():
    """꼭짓점 평균을 쓰면 점이 몰린 쪽으로 끌려간다. 면적 가중이어야 한다."""
    # ㄴ 자 방
    poly = [(0, 0), (6000, 0), (6000, 2000), (2000, 2000),
            (2000, 6000), (0, 6000)]
    cx, cy = _centroid(poly)
    # 면적 무게중심은 꺾인 안쪽에 있다
    assert 0 < cx < 6000 and 0 < cy < 6000
    # 꼭짓점 평균과 다르다(다르지 않으면 면적 가중이 아니다)
    vx = sum(p[0] for p in poly) / len(poly)
    vy = sum(p[1] for p in poly) / len(poly)
    assert (round(cx), round(cy)) != (round(vx), round(vy))


def test_점이_모자란_폴리곤은_조용히_건너뛴다(tmp_path):
    rooms = [RoomShape("1", "선분", "D", [(0, 0), (1000, 0)]),
             RoomShape("2", "정상방", "D", _box(0, 0, 3000, 3000))]
    doc = build_cleanliness_sheet(rooms)
    p = tmp_path / "a.dxf"
    save(doc, p)
    texts = {e.dxf.text for e in ezdxf.readfile(p).modelspace()
             if e.dxftype() == "TEXT"}
    assert "정상방" in texts
    assert "선분" not in texts


def test_방이_없으면_빈_도면이라도_읽힌다(tmp_path):
    doc = build_cleanliness_sheet([])
    p = tmp_path / "a.dxf"
    save(doc, p)
    assert ezdxf.readfile(p) is not None


# ═══════════════════════════════ 벽 ═══════════════════════════════
# 근거는 전부 `90_임시작업\0728분석_2026-07-29\out\실시도면_작도법.md` (실측)이다.

def test_붙은_두_방_사이에_벽이_하나만_생긴다():
    """**이게 이번 판의 핵심이다.**

    방마다 폴리라인을 닫으면 붙은 자리에 선이 두 번 그어진다. 화면으로는 티가
    안 나는데 인쇄하면 선이 진해지고 물량을 뽑으면 벽 길이가 두 배가 된다.
    실시도면 5개 시설 어디에도 겹쳐 그은 벽이 없다.
    """
    rooms = [RoomShape("A", "방1", "D", _box(0, 0, 6000, 5000)),
             RoomShape("B", "방2", "D", _box(6000, 0, 5000, 5000))]
    walls = build_walls(rooms)
    # 변은 8개지만 벽은 7개. 맞닿은 x=6000 이 하나로 합쳐진다
    assert len(walls) == 7
    shared = [w for w in walls if w.a[0] == 6000 and w.b[0] == 6000]
    assert len(shared) == 1
    assert shared[0].shared is True


def test_떨어진_두_방은_벽을_공유하지_않는다():
    rooms = [RoomShape("A", "방1", "D", _box(0, 0, 5000, 5000)),
             RoomShape("B", "방2", "D", _box(9000, 0, 5000, 5000))]
    assert len(build_walls(rooms)) == 8
    assert not [w for w in build_walls(rooms) if w.shared]


def test_벽은_두께만큼_벌어진_두_줄이다():
    """5개 시설 전부 벽이 안쪽선 + 바깥선이다. 최빈 두께 50(크린판넬)."""
    walls = build_walls([RoomShape("1", "방", "D", _box(0, 0, 4000, 3000))])
    faces = [seg for seg, kind in wall_faces(walls) if kind == "face"]
    assert len(faces) == len(walls) * 2 == 8
    # 아래 벽(y=0)의 두 줄이 -25 / +25 에 있다
    ys = sorted({round(p[1]) for (p, q) in faces
                 for p in (p, q) if abs(p[1]) < 100})
    assert ys == [-25, 25]


def test_모서리가_마이터로_맞물린다():
    """실시도면 모서리는 마이터 60~88%. 끝을 잘라 맞춘다.

    한 방만 있으면 안쪽 사각형과 바깥 사각형이 정확히 벽 두께의 절반씩
    안팎으로 벌어져야 한다. 마이터가 없으면 모서리에 25mm 짜리 꼬리가 남는다.
    """
    walls = build_walls([RoomShape("1", "방", "D", _box(0, 0, 4000, 3000))])
    pts = [p for seg, kind in wall_faces(walls) if kind == "face" for p in seg]
    xs = sorted({round(p[0]) for p in pts})
    ys = sorted({round(p[1]) for p in pts})
    assert xs == [-25, 25, 3975, 4025]
    assert ys == [-25, 25, 2975, 3025]


def test_닫힌_벽망에는_끝단_마감선이_없다():
    """마감선은 막다른 끝에만 필요하다. 다 이어져 있으면 하나도 없어야 한다."""
    walls = build_walls([RoomShape("1", "방", "D", _box(0, 0, 4000, 3000))])
    assert not [s for s, kind in wall_faces(walls) if kind == "cap"]


def test_벽_두께를_설정으로_바꿀_수_있다(tmp_path):
    """50 은 실측 최빈값이지 상수가 아니다. 프로젝트마다 발주처가 준다."""
    walls = build_walls([RoomShape("1", "방", "D", _box(0, 0, 4000, 3000))],
                        thickness_mm=200.0)
    ys = sorted({round(p[1]) for seg, k in wall_faces(walls) if k == "face"
                 for p in seg if abs(p[1]) < 300})
    assert ys == [-100, 100]


def test_외벽만_두껍게_할_수_있다():
    """조적·RC 외벽 200 을 봤다. **기본값은 두지 않는다** - 안 주면 내벽과 같다."""
    rooms = [RoomShape("A", "방1", "D", _box(0, 0, 6000, 5000)),
             RoomShape("B", "방2", "D", _box(6000, 0, 5000, 5000))]
    walls = build_walls(rooms, exterior_mm=200.0)
    assert {w.thickness for w in walls if w.shared} == {50.0}
    assert {w.thickness for w in walls if not w.shared} == {200.0}
    assert {w.thickness for w in build_walls(rooms)} == {50.0}


# ═══════════════════════════════ 문 ═══════════════════════════════
def _door(**kw):
    base = dict(door_no="D001", a="A", b="B", x=6000, y=2500,
                width_mm=900, horizontal=False)
    base.update(kw)
    return Door(**base)


TWO = [RoomShape("A", "방1", "D", _box(0, 0, 6000, 5000)),
       RoomShape("B", "복도", "CNC", _box(6000, 0, 2000, 5000))]


def test_문_자리에서_벽선이_끊긴다():
    """시설 5곳 중 3곳(A·B·E)이 실제로 벽을 뚫는다. 우리는 뚫는 쪽을 따른다."""
    walls, ops = split_walls_at_doors(build_walls(TWO), [_door()])
    assert len(ops) == 1
    # 개구부 폭이 문 폭과 같다
    a, b = ops[0].a, ops[0].b
    assert round(abs(b[1] - a[1])) == 900
    # x=6000 벽이 둘로 쪼개졌고 개구부 구간을 덮는 벽이 없다
    vert = [w for w in walls if w.a[0] == 6000 == w.b[0]]
    assert len(vert) == 2
    for w in vert:
        lo, hi = sorted((w.a[1], w.b[1]))
        assert not (lo < 2500 < hi)


def test_뚫린_끝에는_마감선을_긋지_않는다():
    """문틀 조각의 첫 변이 벽 두께를 가로지르는 끝단 마감선이다(실측 ②-2).

    우리가 또 그으면 선이 겹친다. 반대로 막다른 벽 끝에는 그어야 한다.
    """
    walls, _ = split_walls_at_doors(build_walls(TWO), [_door()])
    caps = [s for s, kind in wall_faces(walls) if kind == "cap"]
    assert caps == []


def test_문이_없으면_벽을_안_뚫는다():
    """없는 문을 지어내지 않는다."""
    walls, ops = split_walls_at_doors(build_walls(TWO), [])
    assert ops == []
    assert len(walls) == len(build_walls(TWO))


def test_편개는_폴리라인3_호1_양개는_폴리라인4_호2(tmp_path):
    """실측 블록 7종의 조각 수가 그렇다.

        편개 {'LWPOLYLINE': 3, 'ARC': 1}   문틀2 + 문짝1 + 호1
        양개 {'LWPOLYLINE': 4, 'ARC': 2}   문틀2 + 문짝2 + 호2
    """
    for width, npoly, narc in ((900, 3, 1), (2000, 4, 2)):
        doc = build_cleanliness_sheet(
            TWO, SheetSpec(doors=[_door(width_mm=width)]))
        kinds = [e.dxftype() for e in doc.modelspace()
                 if e.dxf.layer == "DOR"]
        assert kinds.count("LWPOLYLINE") == npoly, width
        assert kinds.count("ARC") == narc, width


def test_문짝_길이_합은_항상_W빼기60():
    """실측 6종 전수 검산. 경첩이 개구부 끝에서 30 안쪽이라 그렇다."""
    for w, expect in ((900, [840]), (1000, [940]), (1300, [970, 270]),
                      (1500, [970, 470]), (1800, [870, 870]),
                      (2000, [970, 970])):
        got = door_leaves(w)
        assert [round(x) for x in got] == expect, w
        assert round(sum(got)) == w - 60


def test_호_반지름이_문짝_길이다(tmp_path):
    """호 반지름 = 그 문짝 길이. 실측 규칙이다."""
    doc = build_cleanliness_sheet(TWO, SheetSpec(doors=[_door(width_mm=1000)]))
    arcs = [e for e in doc.modelspace() if e.dxftype() == "ARC"]
    assert len(arcs) == 1
    assert round(arcs[0].dxf.radius) == 940


def test_복도_연속은_벽만_없애고_문짝을_안_그린다():
    """`leaf=False` 는 **문이 아니라 이어진 공간**이다(`doors.py`).

    거기에 문짝을 그리면 없는 문을 지어내는 것이 된다.
    """
    d = _door(width_mm=5000, y=2500)
    d.leaf = False
    doc = build_cleanliness_sheet(TWO, SheetSpec(doors=[d]))
    assert not [e for e in doc.modelspace() if e.dxf.layer == "DOR"]
    walls, _ = split_walls_at_doors(build_walls(TWO), [d])
    assert not [w for w in walls if w.a[0] == 6000 == w.b[0]]


# ═══════════════════════════════ 축척·라벨 ═══════════════════════════════
def test_축척을_바꾸면_글자_높이가_따라_바뀐다():
    """**이걸 안 하면 어떤 축척에서도 글자가 안 맞는다.**

    예건 CAD 표준표: 실명 = S x 1.8~2.0, 일반문자 = S x 1.5, 타이틀 = S x 3.
    """
    a, b = SheetSpec(scale_denominator=200), SheetSpec(scale_denominator=100)
    assert a.text_height_mm == 360 and b.text_height_mm == 180
    assert a.grade_text_height_mm == 300 and b.grade_text_height_mm == 150
    assert a.title_height_mm == 600 and b.title_height_mm == 300
    assert a.line_gap_mm == 720 and b.line_gap_mm == 360


def test_글자_높이를_직접_주면_그것이_이긴다():
    """예건 표는 설계사 하나의 표다. B·C·D 는 안 맞는다."""
    sp = SheetSpec(scale_denominator=200, text_height_mm=375)
    assert sp.text_height_mm == 375
    assert sp.line_gap_mm == 750


def test_그린_글자가_축척을_따라간다(tmp_path):
    doc = build_cleanliness_sheet(
        [RoomShape("1", "타정실", "D", _box(0, 0, 6000, 6000))],
        SheetSpec(scale_denominator=100))
    hs = {round(e.dxf.height) for e in doc.modelspace()
          if e.dxftype() == "TEXT" and e.dxf.text == "타정실"}
    assert hs == {180}


def test_실명이_위_실번호가_아래_줄간격은_두_배():
    """예건 표준표. 견본 실측 줄간격 비 1.98 / 1.98 / 2.0."""
    doc = build_cleanliness_sheet(
        [RoomShape("3101", "타정실", "D", _box(0, 0, 6000, 6000))])
    pos = {e.dxf.text: e.get_placement()[1]
           for e in doc.modelspace() if e.dxftype() == "TEXT"}
    assert pos["타정실"].y > pos["3101"].y > pos["(Grade D)"].y
    assert round(pos["타정실"].y - pos["3101"].y) == 720      # 360 x 2.0


def test_방_라벨에_면적을_쓰지_않는다():
    """5개 시설 어디에도 방 라벨에 면적이 없다. 면적은 별도 시트가 다룬다."""
    doc = build_cleanliness_sheet(
        [RoomShape("3101", "타정실", "D", _box(0, 0, 6000, 6000))])
    texts = [e.dxf.text for e in doc.modelspace() if e.dxftype() == "TEXT"]
    assert not [t for t in texts if "㎡" in t or "m2" in t.lower()]


def test_이름과_번호가_같으면_두_번_안_쓴다():
    doc = build_cleanliness_sheet(
        [RoomShape("001", "001", "D", _box(0, 0, 6000, 6000))])
    texts = [e.dxf.text for e in doc.modelspace() if e.dxftype() == "TEXT"]
    assert texts.count("001") == 1


# ═══════════════════════════════ 채움 ═══════════════════════════════
def test_등급_채움이_벽_안쪽_면에서_멈춘다():
    """방 폴리곤은 **벽 중심선**이다. 거기까지 칠하면 벽의 절반이 색에 묻힌다."""
    doc = build_cleanliness_sheet(
        [RoomShape("1", "타정실", "D", _box(0, 0, 6000, 5000))])
    h = [e for e in doc.modelspace()
         if e.dxftype() == "HATCH" and e.dxf.layer == "청정도"][0]
    v = [(round(p[0]), round(p[1])) for p in h.paths[0].vertices]
    assert set(v) == {(25, 25), (5975, 25), (5975, 4975), (25, 4975)}


def test_L자_방도_안쪽으로_줄인다():
    poly = [(0, 0), (6000, 0), (6000, 2000), (2000, 2000),
            (2000, 6000), (0, 6000)]
    got = inset_polygon(poly, 25)
    assert len(got) == len(poly)
    assert (round(got[2][0]), round(got[2][1])) == (5975, 1975)
    # 오목한 꼭짓점은 **안쪽(원점 쪽)으로** 온다. 두 면이 다 방 안으로 밀리니
    #   ㄴ 자의 파인 부분이 그만큼 커진다
    assert (round(got[3][0]), round(got[3][1])) == (1975, 1975)


def test_벽보다_얇은_방은_원래_폴리곤으로_물러난다():
    """뒤집힌 채움을 그리면 도면에 없는 모양이 생긴다.

    30mm 방을 25mm 줄이면 x·y 가 같이 뒤집혀 **부호면적은 그대로 양수**다.
    겉보기 멀쩡한 20mm 사각형이 나온다. 변 방향으로 봐야 잡힌다.
    """
    tiny = _box(0, 0, 30, 30)
    assert inset_polygon(tiny, 25) == list(tiny)


# ─────────────────────────────────────────────────────────────────────
# 2026-07-31. **한글 글꼴 스타일.** 대표님이 `HY울릉도L.ttf` 로 정하셨다.
#
# 스타일을 안 만들면 AutoCAD 기본 `txt.shx` 로 열려 방 이름이 네모가 된다.
# **DXF 안 문자열은 멀쩡하다** - 그래서 문자열만 보는 시험은 초록으로 지나간다.
# 파일을 열어 보기 전에는 모른다.
# ─────────────────────────────────────────────────────────────────────

def test_텍스트_스타일이_만들어진다():
    from gxpai.generate.dxf_writer import SheetSpec, build_cleanliness_sheet
    rooms = [RoomShape("101", "충전실", "C", _box(0, 0, 4000, 3000))]
    doc = build_cleanliness_sheet(rooms, SheetSpec())
    assert "GXPAI" in doc.styles
    assert doc.styles.get("GXPAI").dxf.font == "HY울릉도L.ttf"


def test_모든_글자가_그_스타일을_쓴다():
    """하나라도 빠지면 그 글자만 네모가 된다. **눈으로만 잡히는 결함이다.**"""
    from gxpai.generate.dxf_writer import SheetSpec, build_cleanliness_sheet
    rooms = [RoomShape("101", "충전실", "C", _box(0, 0, 4000, 3000)),
             RoomShape("102", "복도", "D", _box(0, 3000, 4000, 2000))]
    doc = build_cleanliness_sheet(rooms, SheetSpec())
    texts = list(doc.modelspace().query("TEXT"))
    assert texts, "글자가 하나도 없다"
    bad = [t.dxf.text for t in texts if t.dxf.style != "GXPAI"]
    assert not bad, f"스타일이 안 붙은 글자: {bad}"


def test_글꼴을_바꿔_줄_수_있다():
    """검수자 PC 에 그 글꼴이 없을 수 있다. 프로파일이 덮어쓸 수 있어야 한다."""
    from gxpai.generate.dxf_writer import SheetSpec, build_cleanliness_sheet
    rooms = [RoomShape("101", "충전실", "C", _box(0, 0, 4000, 3000))]
    sp = SheetSpec(font_file="malgun.ttf", text_style="MYSTYLE")
    doc = build_cleanliness_sheet(rooms, sp)
    assert doc.styles.get("MYSTYLE").dxf.font == "malgun.ttf"
    assert all(t.dxf.style == "MYSTYLE" for t in doc.modelspace().query("TEXT"))
