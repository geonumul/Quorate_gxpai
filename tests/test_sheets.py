"""시트 종류 확장 시험 - 차압도·환기횟수도·공조구분도.

**왕복 검증을 한다.** 쓴 값을 다시 읽어서 같은 값인지 본다.
쓰기만 확인하면 ezdxf 가 삼킨 것을 못 본다(오늘 그 함정을 밟았다).
"""
from __future__ import annotations

import ezdxf
import pytest

from gxpai.generate.assign import assign
from gxpai.generate.dxf_writer import RoomShape, save
from gxpai.generate.sheets import KINDS, build_sheet


def _rooms():
    def sq(x, y, w=3000, h=3000):
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    return [
        RoomShape("001", "탈의실", "CNC", sq(0, 0)),
        RoomShape("002", "갱의실", "D", sq(3000, 0)),
        RoomShape("003", "충전실", "B", sq(6000, 0)),
        RoomShape("004", "복도", "C", sq(9000, 0)),
        RoomShape("005", "사무실", None, sq(12000, 0)),  # 등급 없음
    ]


def _texts(doc):
    return [e.dxf.text for e in doc.modelspace() if e.dxftype() == "TEXT"]


def _roundtrip(tmp_path, kind):
    rooms = _rooms()
    doc = build_sheet(rooms, assign(rooms), kind)
    p = tmp_path / f"{kind}.dxf"
    save(doc, p)
    return ezdxf.readfile(str(p))


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_네_종류가_모두_열린다(tmp_path, kind):
    back = _roundtrip(tmp_path, kind)
    assert any(e.dxftype() == "LWPOLYLINE" for e in back.modelspace())


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_방은_다_그린다_등급이_없어도(tmp_path, kind):
    """등급을 모르는 방도 **평면에는 있다.** 안 그리면 방이 사라진 도면이 된다."""
    back = _roundtrip(tmp_path, kind)
    assert "사무실" in _texts(back)


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_등급이_없으면_칠하지도_라벨하지도_않는다(tmp_path, kind):
    """모르는 방을 칠하면 **값이 있다고 말하는 것**이 된다."""
    rooms = [RoomShape("001", "사무실", None,
                       [(0, 0), (1000, 0), (1000, 1000), (0, 1000)])]
    doc = build_sheet(rooms, assign(rooms), kind)
    p = tmp_path / "x.dxf"
    save(doc, p)
    back = ezdxf.readfile(str(p))
    assert not [e for e in back.modelspace() if e.dxftype() == "HATCH"]


def test_차압도가_방마다_Pa_를_쓴다(tmp_path):
    t = _texts(_roundtrip(tmp_path, "pressure"))
    # 979 계단: CNC 0 / D 7.5 / C 20 / B 32.5 (이 시설에 쓰인 등급만)
    assert "0Pa" in t and "7.5Pa" in t and "20Pa" in t and "32.5Pa" in t


def test_환기횟수도가_설계요구값을_쓴다(tmp_path):
    t = _texts(_roundtrip(tmp_path, "ach"))
    assert "45회/hr 이상" in t          # Grade B Design
    assert "22회/hr 이상" in t          # Grade D Design
    assert "40회/hr 이상" not in t      # 공정요구값은 쓰지 않는다


def test_공조구분도가_무균을_따로_뽑는다(tmp_path):
    t = _texts(_roundtrip(tmp_path, "hvac"))
    assert any(x.startswith("AHU-") for x in t)
    assert len({x for x in t if x.startswith("AHU-")}) == 2


def test_계통_색이_실행마다_바뀌지_않는다():
    """`hash()` 를 쓰면 PYTHONHASHSEED 때문에 같은 도면이 다른 색으로 나온다."""
    color = KINDS["hvac"].color_of
    assert color("AHU-P-B") == color("AHU-P-B")
    assert color("AHU-P-B") != color("AHU-P-G")


def test_배정값임을_도면에_적는다(tmp_path):
    """**도면이 스스로 출처를 밝히지 않으면 확정값으로 읽힌다.**"""
    t = "\n".join(_texts(_roundtrip(tmp_path, "pressure")))
    assert "제안" in t or "배정" in t
    a = "\n".join(_texts(_roundtrip(tmp_path, "ach")))
    assert "설계요구값" in a


def test_청정도_구분도는_등급을_그대로_쓴다(tmp_path):
    t = _texts(_roundtrip(tmp_path, "cleanliness"))
    assert "(Grade B)" in t and "(Grade D)" in t


def test_범례에_쓰인_값만_나온다(tmp_path):
    """시설에 A 가 없는데 범례에 A 가 있으면 없는 구역을 있다고 말하는 것이다."""
    t = _texts(_roundtrip(tmp_path, "cleanliness"))
    assert "(Grade A)" not in t


def test_빈_방_목록도_터지지_않는다(tmp_path):
    for kind in KINDS:
        doc = build_sheet([], [], kind)
        save(doc, tmp_path / f"empty_{kind}.dxf")


# ───────────────────────────── 높이표시도
def test_천장고는_배정하지_않는다():
    """**등급으로 천장고를 정할 수 없다.**

    같은 Grade D 라도 타정기가 들어가면 4.5m, 갱의실은 2.4m 다.
    장비 높이가 정하는 값이라 우리가 고르면 지어내는 것이 된다.
    질의서가 준 방만 칠하고 나머지는 비운다.
    """
    rooms = _rooms()
    rooms[1].ceiling_h_m = 2.7          # 갱의실만 값이 있다
    doc = build_sheet(rooms, assign(rooms), "height")
    txt = [e.dxf.text for e in doc.modelspace() if e.dxftype() == "TEXT"]
    assert "H=2.7m" in txt
    # 값이 하나뿐이다(방 하나 + 범례 하나). **나머지 방은 라벨이 없다**
    assert {t for t in txt if t.startswith("H=")} == {"H=2.7m"}
    assert "질의서가 준 값" in KINDS["height"].note


def test_천장고가_하나도_없으면_안_칠한다(tmp_path):
    """빈 시트를 '냈다'로 세면 안 된다."""
    rooms = _rooms()
    doc = build_sheet(rooms, assign(rooms), "height")
    save(doc, tmp_path / "h.dxf")
    back = ezdxf.readfile(str(tmp_path / "h.dxf"))
    assert not [e for e in back.modelspace() if e.dxftype() == "HATCH"]


# ═══════════════════════════ 새 작도법 (2026-08-01) ═══════════════════════════
# 전 시트를 `dxf_writer` 의 벽·문 작도법으로 갈아 끼웠다. 아래 시험은
# **되살아나면 잡히도록** 붙인 것이다 - 눈으로만 보이던 결함들이다.

def _door(no, a, b, x, y, w=900.0, horizontal=True, toward=None,
          basis="pressure"):
    from gxpai.generate.doors import Door

    return Door(door_no=no, a=a, b=b, x=x, y=y, width_mm=w,
                horizontal=horizontal, swing_toward=toward, swing_basis=basis)


def _two_rooms():
    """벽 하나를 공유하는 방 둘. 공유벽은 x=6000 세로벽이다."""
    return [
        RoomShape("001", "칭량실", "D",
                  [(0, 0), (6000, 0), (6000, 6000), (0, 6000)]),
        RoomShape("002", "타정실", "D",
                  [(6000, 0), (12000, 0), (12000, 6000), (6000, 6000)]),
    ]


def _on(doc, layer):
    return [e for e in doc.modelspace() if e.dxf.layer == layer]


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_모든_시트가_벽을_실체로_그린다(kind):
    """**방마다 폴리라인 한 줄**로 돌아가면 여기서 잡힌다.

    붙은 두 방은 벽 하나를 공유한다. 옛 방식은 방마다 닫힌 폴리라인을 그어
    공유벽 자리에 선이 두 번 그어졌다. 새 방식은 벽 목록을 만들고 **면선
    두 줄**을 긋는다. 그래서 벽 레이어 엔티티 수가 `wall_faces` 와 같아야 한다.
    """
    from gxpai.generate.dxf_writer import build_walls, wall_faces

    rooms = _two_rooms()
    doc = build_sheet(rooms, assign(rooms), kind)
    faces = wall_faces(build_walls(rooms))
    ents = _on(doc, "크린판넬")
    assert len(ents) == len(faces)
    # 옛 방식의 흔적: 방 폴리곤과 똑같은 닫힌 폴리라인
    for e in ents:
        pts = [(round(p[0]), round(p[1])) for p in e.get_points("xy")]
        assert len(pts) == 2, pts          # 면선은 두 점짜리다
        for r in rooms:
            assert pts != [(round(x), round(y)) for x, y in r.polygon]


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_모든_시트에서_문이_벽을_뚫는다(kind):
    """문 자리에서 벽이 끊겨야 한다. **선 위에 문 기호만 얹으면 안 된다.**

    벽면선 길이의 합이 문 폭 x 2(양쪽 면) 만큼 줄어드는 것으로 잰다.
    엔티티 수만 세면 벽이 둘로 쪼개져 수가 늘어나는 것과 구별이 안 된다.
    """
    import math

    rooms = _two_rooms()
    d = _door("D01", "001", "002", 6000, 3000, 1000.0, horizontal=False,
              toward="001")

    def wall_len(doc):
        s = 0.0
        for e in _on(doc, "크린판넬"):
            p = [(x, y) for x, y in e.get_points("xy")]
            s += sum(math.dist(p[i], p[i + 1]) for i in range(len(p) - 1))
        return s

    plain = build_sheet(rooms, assign(rooms), kind)
    holed = build_sheet(rooms, assign(rooms), kind, doors=[d])
    assert wall_len(plain) - wall_len(holed) == pytest.approx(2000.0, abs=1.0)
    assert _on(holed, "DOR"), "문을 안 그렸다"


def test_열림_방향을_모르면_문짝도_호도_안_그린다():
    """`doors.py` 가 '정하지 않았다'고 한 것을 그림이 정하면 안 된다.

    **시공사는 도면대로 단다.** 짐작으로 그린 호가 곧 지시가 된다.
    """
    rooms = _two_rooms()
    unknown = _door("D01", "001", "002", 6000, 3000, 1000.0, horizontal=False,
                    toward=None, basis="unknown")
    doc = build_sheet(rooms, assign(rooms), "cleanliness", doors=[unknown])
    assert not [e for e in _on(doc, "DOR") if e.dxftype() == "ARC"]
    # 그래도 개구부는 막아야 한다. 문설주 마감선 2개
    lines = [e for e in _on(doc, "DOR") if e.dxftype() == "LWPOLYLINE"]
    assert len(lines) == 2


def test_열림_방향은_doors_가_정한_방으로_난다():
    """`draw_door` 는 +법선 쪽으로만 연다. 개구부를 뒤집어 방향을 맞춘다.

    공유벽이 x=6000 이니 문짝과 호는 `swing_toward` 쪽 방 안으로 들어가야 한다.
    벽 두께(50)의 절반은 문틀이라 그 밖으로 나간 것만 문짝으로 본다.
    """
    rooms = _two_rooms()
    for toward, inside in (("001", -1), ("002", +1)):
        d = _door("D01", "001", "002", 6000, 3000, 1000.0, horizontal=False,
                  toward=toward)
        doc = build_sheet(rooms, assign(rooms), "cleanliness", doors=[d])
        arcs = [e for e in _on(doc, "DOR") if e.dxftype() == "ARC"]
        assert arcs, toward
        # 경첩(호의 중심)은 **열리는 쪽 벽면 위**에 있다. 벽 두께 50 의 절반
        for a in arcs:
            assert a.dxf.center.x - 6000 == pytest.approx(inside * 25.0)
        # 문짝(폴리라인)은 그 방 안으로 들어가고 반대쪽으로는 문틀만 나온다.
        #   호는 사분원이라 `중심 ± 반지름` 이 실제 범위가 아니다 - 빼고 잰다
        xs = [p[0] for e in _on(doc, "DOR") if e.dxftype() == "LWPOLYLINE"
              for p in e.get_points("xy")]
        deep = (min(xs) if inside < 0 else max(xs)) - 6000
        shallow = (max(xs) if inside < 0 else min(xs)) - 6000
        assert deep * inside > 500, (toward, min(xs), max(xs))
        assert abs(shallow) <= 26.0, (toward, shallow)


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_모든_글자에_스타일이_붙는다(tmp_path, kind):
    """**하나라도 빠지면 그 글자만 네모가 된다.** 문자열은 멀쩡해 눈으로만 보인다.

    도곽(`sheet_frame`)은 이 시험 밖이다 - 그 파일이 스타일을 안 붙인다.
    여기서 보는 것은 `sheets.py` 가 놓은 글자 전부다.
    """
    rooms = _rooms()
    doc = build_sheet(rooms, assign(rooms), kind,
                      doors=[_door("D01", "001", "002", 3000, 1500,
                                   horizontal=False, toward="001")])
    save(doc, tmp_path / "s.dxf")
    back = ezdxf.readfile(str(tmp_path / "s.dxf"))
    bad = [e.dxf.text for e in back.modelspace()
           if e.dxftype() == "TEXT" and e.dxf.style != "GXPAI"]
    assert not bad, bad


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_범례_제목이_시트_이름과_같다(kind):
    """한 파일 안에서 시트 제목이 둘이면 안 된다(도곽 != 범례)."""
    from gxpai.generate.dxf_writer import SheetSpec

    rooms = _rooms()
    sp = SheetSpec(title="제조소 평면도")
    doc = build_sheet(rooms, assign(rooms), kind, sp)
    texts = [e.dxf.text for e in _on(doc, "범례") if e.dxftype() == "TEXT"]
    assert texts[0] == "제조소 평면도"


def test_범례가_평면_폭을_넘지_않는다():
    """범례가 옆으로 뻗으면 **도곽이 커지고 도면이 작아진다.**

    실제로 `중요도 구분도` 한 장만 1/250 으로 떨어졌다 - 출처 주기 한 줄이
    32m(실척)짜리 TEXT 하나였다.
    """
    from gxpai.generate.sheet_frame import _est_width

    rooms = _rooms()
    x0 = min(p[0] for r in rooms for p in r.polygon)
    x1 = max(p[0] for r in rooms for p in r.polygon)
    for kind in KINDS:
        doc = build_sheet(rooms, assign(rooms), kind)
        for e in _on(doc, "범례"):
            if e.dxftype() == "TEXT":
                right = e.dxf.insert.x + _est_width(e.dxf.text, e.dxf.height)
            elif e.dxftype() == "LWPOLYLINE":
                right = max(p[0] for p in e.get_points("xy"))
            else:
                continue                    # 견본 채움(HATCH)은 상자와 같은 자리
            # 평면이 좁으면 주기 최저 폭(일반문자 x 40)까지는 허용한다
            assert right <= max(x1, x0 + 300 * 40) + 1.0, (kind, e.dxftype())


def test_주기가_한_줄이_아니라_여러_줄이다():
    """줄바꿈이 없으면 종이를 넘긴다. **가장 긴 주기**로 확인한다."""
    rooms = _rooms()
    for i, r in enumerate(rooms):
        r.importance_level = i % 5 + 1      # 값이 없으면 주기를 안 적는다
    doc = build_sheet(rooms, assign(rooms), "importance")
    notes = [e.dxf.text for e in _on(doc, "범례")
             if e.dxftype() == "TEXT" and e.dxf.text.startswith("※")]
    assert len(notes) == 1                      # 첫 줄만 ※ 로 시작한다
    lines = [e.dxf.text for e in _on(doc, "범례") if e.dxftype() == "TEXT"]
    assert len(lines) >= 5                      # 제목 + 범례 + 주기 여러 줄
    assert not [t for t in lines if "**" in t]  # 도면에 마크다운을 적지 않는다


def test_주기가_용지를_안_넘는다(tmp_path):
    """**끝까지 본다** - 시트를 만들고 도곽까지 씌운 뒤 종이 밖을 잰다.

    범례가 도곽 폭을 못 늘리므로 종이 안에 들어와야 한다.
    이전 판은 `중요도 구분도` 주기가 종이 오른쪽 끝을 125mm 넘겼다.
    """
    from gxpai.generate.sheet_frame import (
        A1_W,
        TitleBlock,
        _est_width,
        draw_frame,
    )

    rooms = _rooms()
    for kind in KINDS:
        doc = build_sheet(rooms, assign(rooms), kind)
        draw_frame(doc, [r.polygon for r in rooms],
                   TitleBlock(drawing_title=KINDS[kind].title, paper="A1"))
        # 도곽 레이어에서 종이 사각형을 찾아 오른쪽 끝을 잰다
        edge = max(max(p[0] for p in e.get_points("xy"))
                   for e in _on(doc, "도곽") if e.dxftype() == "LWPOLYLINE")
        u = None
        for e in _on(doc, "도곽"):
            if e.dxftype() != "LWPOLYLINE":
                continue
            xs = [p[0] for p in e.get_points("xy")]
            u = max(u or 0.0, (max(xs) - min(xs)) / A1_W)
        for e in doc.modelspace():
            if e.dxftype() != "TEXT" or e.dxf.layer == "도곽":
                continue
            over = (e.dxf.insert.x + _est_width(e.dxf.text, e.dxf.height)
                    - edge) / u
            assert over <= 0.0, (kind, e.dxf.text[:20], f"{over:.1f}mm")


def test_범례가_제목란_띠를_밟지_않는다():
    """제목란이 **우측 전체 세로 띠**(80x558)로 바뀌면서 생긴 결함이다."""
    from gxpai.generate.sheet_frame import (
        A1_TITLE,
        A1_W,
        TitleBlock,
        draw_frame,
    )

    rooms = _rooms()
    for kind in KINDS:
        doc = build_sheet(rooms, assign(rooms), kind)
        draw_frame(doc, [r.polygon for r in rooms],
                   TitleBlock(drawing_title=KINDS[kind].title, paper="A1"))
        paper = max((e for e in _on(doc, "도곽")
                     if e.dxftype() == "LWPOLYLINE"),
                    key=lambda e: max(p[0] for p in e.get_points("xy")))
        xs = [p[0] for p in paper.get_points("xy")]
        u = (max(xs) - min(xs)) / A1_W
        band = min(xs) + A1_TITLE[0] * u
        for e in _on(doc, "범례"):
            if e.dxftype() == "TEXT":
                x = e.dxf.insert.x
            elif e.dxftype() == "LWPOLYLINE":
                x = max(p[0] for p in e.get_points("xy"))
            else:
                continue
            assert x < band, (kind, e.dxftype())


def test_축척을_바꾸면_범례도_따라_커진다():
    """박아 놓은 상수(800/1600/3000)를 걷어냈는지 본다."""
    from gxpai.generate.dxf_writer import SheetSpec

    rooms = _rooms()

    def sizes(S):
        doc = build_sheet(rooms, assign(rooms), "cleanliness",
                          SheetSpec(title="청정도 구분도",
                                    scale_denominator=S))
        box = [e for e in _on(doc, "범례") if e.dxftype() == "LWPOLYLINE"][0]
        xs = [p[0] for p in box.get_points("xy")]
        txt = [e.dxf.height for e in _on(doc, "범례")
               if e.dxftype() == "TEXT"]
        return max(xs) - min(xs), max(txt)

    a, b = sizes(200.0), sizes(400.0)
    assert b[0] == pytest.approx(a[0] * 2)
    assert b[1] == pytest.approx(a[1] * 2)


def test_채움이_벽_안쪽_면에서_멈춘다():
    """방 폴리곤은 **벽 중심선**이다. 거기까지 칠하면 벽선이 색에 묻힌다."""
    rooms = _two_rooms()
    doc = build_sheet(rooms, assign(rooms), "cleanliness")
    hs = [e for e in _on(doc, "청정도") if e.dxftype() == "HATCH"]
    assert hs
    for h in hs:
        pts = [(p[0], p[1]) for p in h.paths[0].vertices]
        xs = [p[0] for p in pts]
        # 벽 두께 50 의 절반씩 안으로 들어와 있어야 한다
        assert min(xs) % 6000 == pytest.approx(25.0, abs=0.5)


def _wide_plan():
    """옆으로 긴 평면. 도면영역(713:558)보다 납작하다 - **가로가 빠듯하다.**"""
    return [RoomShape(f"{i + 1:03d}", f"방{i + 1}", "D",
                      [(i * 9000, 0), (i * 9000 + 9000, 0),
                       (i * 9000 + 9000, 30000), (i * 9000, 30000)])
            for i in range(8)]


def _tall_plan():
    """위아래로 긴 평면. **세로가 빠듯하다.**"""
    return [RoomShape(f"{i + 1:03d}", f"방{i + 1}", "D",
                      [(0, i * 9000), (30000, i * 9000),
                       (30000, i * 9000 + 9000), (0, i * 9000 + 9000)])
            for i in range(8)]


@pytest.mark.parametrize("plan", ["wide", "tall"])
def test_범례가_축척을_깎지_않는다(plan):
    """**이것이 범례 자리의 목적이다.**

    도곽은 모델공간에 그려진 것 전부를 감싼다. 범례를 빠듯한 쪽에 붙이면
    도곽이 커지고 축척이 한 단 떨어진다 - 같은 벌인데 한 장만 1/250 이면
    검수자가 도면을 겹쳐 볼 수 없다. 평면만 놓았을 때와 **같은 축척**이라야 한다.
    """
    from gxpai.generate.sheet_frame import bbox, content_bbox, fit_scale

    rooms = _wide_plan() if plan == "wide" else _tall_plan()
    for kind in KINDS:
        doc = build_sheet(rooms, assign(rooms), kind)
        bare = bbox([r.polygon for r in rooms])
        full = content_bbox(doc.modelspace())
        want = fit_scale(bare[2] - bare[0], bare[3] - bare[1], "A1")
        got = fit_scale(full[2] - full[0], full[3] - full[1], "A1")
        assert got == want, (plan, kind, want, got)


def test_주기_줄바꿈은_낱말이_길어도_자른다():
    """한글은 띄어쓰기가 드물다. 낱말 단위로만 자르면 한 줄이 폭을 넘는다."""
    from gxpai.generate.sheet_frame import _est_width
    from gxpai.generate.sheets import _wrap

    long = "가" * 200
    lines = _wrap(long, 100.0, 2000.0)
    assert len(lines) > 1
    assert "".join(lines) == long
    for ln in lines:
        assert _est_width(ln, 100.0) <= 2000.0


def test_넘치면_경고를_남긴다():
    """**아무도 안 알리는 것이 가장 나쁘다.**

    발주처가 긴 계통 이름을 주면 범례 항목이 폭을 넘는다. 그래도 그린다 -
    안 그리면 계통이 사라진다. 대신 **넘쳤다고 남긴다.**
    """
    from gxpai.generate.assign import Assignment
    from gxpai.generate.sheets import sheet_warnings

    rooms = [RoomShape("001", "방", "D",
                       [(0, 0), (3000, 0), (3000, 3000), (0, 3000)])]
    long_ahu = "AHU-" + "정제공정_1층_무균구역_전용계통" * 3
    doc = build_sheet(rooms, [Assignment("001", grade="D", ahu=long_ahu)],
                      "hvac")
    w = sheet_warnings(doc)
    assert w and "범례" in w[0]
