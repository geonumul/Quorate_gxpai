"""도곽·그리드·표제란 시험.

## 2026-07-31 - 칸 이름을 바꾸면서 시험 셋을 깼다

깬 것: `test_도곽과_표제란이_그려진다`, `test_표제란_값을_만들어_넣지_않는다`,
`test_개정이력을_아래에서_위로_쌓는다`.

**왜 깼나.** 예전 칸 이름(`Project Title:` `Rev.No.` `Revision Description`)은
979 병원 도면 **한 장**에서 읽은 것이다. 그 뒤 발주처(예건사) DXF 98개에서
제목란 **274벌**을 전수 조사했고 274벌이 전부 같은 서식이었다.
한 장보다 274벌이 낫다. 그래서 `공사명 / PROJECT TITLE`,
`NO. / DATE / REVISION` 으로 옮겼고 시험도 같이 옮겼다.

**깨지 않은 것.** 값을 만들어 넣지 않는다는 판단, 개정이 아래에서 위로 쌓인다는
것, 축척을 계산해서 넣는다는 것, 평면이 넘치면 알린다는 것. 전부 그대로다.
"""
from __future__ import annotations

import ezdxf

from gxpai.generate.dxf_writer import RoomShape, build_cleanliness_sheet, save
from gxpai.generate.sheet_frame import (
    A1_AREA,
    A1_H,
    A1_TITLE,
    A1_W,
    PAPER,
    SCALES,
    GridSpec,
    Revision,
    SheetFrameSpec,
    TitleBlock,
    bbox,
    draw_frame,
    drawing_area_mm,
    fit_scale,
    load_template_frame,
    paper_factor,
    scale_rows,
    text_heights,
)


def _box(x0, y0, w, h):
    return [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]


ROOMS = [RoomShape("1", "타정1실", "D", _box(0, 0, 12_000, 8_000)),
         RoomShape("2", "복도", "CNC", _box(0, 8_000, 12_000, 2_500))]


def _texts(doc):
    return {e.dxf.text for e in doc.modelspace() if e.dxftype() == "TEXT"}


# ───────────────────────────── 축척
def test_축척은_계산해서_넣는다():
    """`1/100` 이라 적고 1/80 로 그리면 도면이 거짓말을 한다."""
    # A3 도면 영역 356 x 279 (A1 713x558 의 0.4994배)
    # 12m x 10.5m -> 1/50 이면 240x210 (들어간다)
    assert fit_scale(12_000, 10_500, "A3") == 50


def test_더_큰_평면은_더_작은_축척을_고른다():
    s1 = fit_scale(12_000, 10_500, "A3")
    s2 = fit_scale(60_000, 40_000, "A3")
    assert s2 > s1


def test_표준_축척만_쓴다():
    """임의의 수를 만들지 않는다. 도면이 쓰는 값 중에서 고른다."""
    for w in (5_000, 20_000, 50_000, 100_000):
        s = fit_scale(w, w * 0.7, "A3")
        assert s is None or s in SCALES


def test_안_들어가면_None_이다():
    assert fit_scale(5_000_000, 5_000_000, "A4") is None


def test_큰_용지는_더_큰_축척을_허용한다():
    assert fit_scale(60_000, 40_000, "A0") <= fit_scale(60_000, 40_000, "A3")


def test_도면에서_실제로_본_축척이_목록에_있다():
    """274벌 실측에 나온 값이다. 75/125/600/1000 이 빠져 있었다."""
    for s in (75, 125, 600, 1000):
        assert s in SCALES


# ───────────────────────────── A3 는 A1 의 0.5배
def test_A3판은_A1판의_절반이다():
    """조사에서 두 판을 겹쳐 보니 0.4994 배로 포개졌다. 420/841 이 그 값이다.

    그래서 도곽 정의는 **A1 한 벌만** 있으면 된다.
    """
    k = paper_factor("A3")
    assert abs(k - 420.0 / 841.0) < 1e-12
    assert abs(k - 0.4994) < 0.0005
    assert paper_factor("A1") == 1.0


def test_A3_도면영역은_A1_도면영역의_절반이다():
    a1w, a1h = drawing_area_mm("A1")
    a3w, a3h = drawing_area_mm("A3")
    assert abs(a1w - 713.0) < 1e-9 and abs(a1h - 558.0) < 1e-9
    assert abs(a3w / a1w - paper_factor("A3")) < 1e-12
    assert abs(a3h / a1h - paper_factor("A3")) < 1e-12


def test_여백은_왼쪽_30_나머지_18_이다():
    """왼쪽이 넓은 것은 **제본 여유**다. 예전엔 사방 10 균일이었다."""
    x0, y0, x1, y1 = A1_AREA
    assert (x0, y0) == (30.0, 18.0)
    assert A1_H - y1 == 18.0                 # 위
    tx0, _, tx1, _ = A1_TITLE
    assert A1_W - tx1 == 18.0                # 오른쪽(제목란 바깥)
    assert tx0 == x1                         # 제목란이 도면 영역에 붙는다
    assert tx1 - tx0 == 80.0                 # 제목란 띠 폭
    assert y1 - y0 == 558.0                  # 제목란 높이와 같다


# ───────────────────────────── 축척에서 글자 높이를 파생시킨다
def test_축척을_바꾸면_글자_높이가_따라_바뀐다():
    """설계사 사내 CAD 표준표: 실명 = S x 1.8~2.0, 일반문자 = S x 1.5."""
    a = text_heights(100)
    b = text_heights(200)
    assert b.room_name == a.room_name * 2
    assert b.general == a.general * 2
    assert b.drawing_title == a.drawing_title * 2
    # 1/100 도면에서 실명 190mm -> 종이 위 1.9mm
    assert 1.8 <= a.room_name / 100 <= 2.0
    assert a.general / 100 == 1.5
    assert a.drawing_title / 100 == 3.0


def test_줄간격은_글자높이의_두_배다():
    th = text_heights(150)
    assert th.spacing(th.room_name) == th.room_name * 2.0


def test_그리드_글자도_축척에서_나온다(tmp_path):
    """예전엔 `3.0 * s` 를 박아 뒀다. 표준표로 옮겼다."""
    heights = {}
    for s in (100, 200):
        doc = build_cleanliness_sheet(ROOMS)
        draw_frame(doc, [r.polygon for r in ROOMS],
                   TitleBlock(paper="A1", scale_denom=s),
                   GridSpec(x_spans=[6_000]))
        heights[s] = next(e.dxf.height for e in doc.modelspace()
                          if e.dxftype() == "TEXT" and e.dxf.text == "X1")
    assert heights[200] == heights[100] * 2


# ───────────────────────────── 도곽
def test_도곽과_표제란이_그려진다(tmp_path):
    doc = build_cleanliness_sheet(ROOMS)
    info = draw_frame(doc, [r.polygon for r in ROOMS],
                      TitleBlock(project_title="테스트 공장",
                                 drawing_title="청정도 구분도",
                                 drawing_no="GX-CD-001"))
    p = tmp_path / "a.dxf"
    save(doc, p)
    back = ezdxf.readfile(p)
    assert "도곽" in back.layers
    texts = _texts(back)
    assert "테스트 공장" in texts
    assert "청정도 구분도" in texts
    assert "GX-CD-001" in texts
    assert info["scale_denom"] in (50, 75, 80, 100)
    assert info["warnings"] == []
    assert info["template"] is False


def test_칸_이름이_한글_위_영문_아래_두_줄이다(tmp_path):
    """예전엔 영문만 썼다. 예건사 서식은 두 줄이다."""
    doc = ezdxf.new(setup=True)
    draw_frame(doc, [r.polygon for r in ROOMS], TitleBlock())
    texts = _texts(doc)
    for ko, en in (("공사명", "PROJECT TITLE"), ("주석", "NOTE"),
                   ("협동설계", "CONSULTANT"), ("도면명", "DRAWING TITLE"),
                   ("제도", "DRAWN BY"), ("심사", "CHECKED BY"),
                   ("승인", "APPROVED BY"), ("축척", "SCALE"),
                   ("날짜", "DATE"), ("도면번호", "DRAWING NO.")):
        assert ko in texts, ko
        assert en in texts, en
    # 한글이 위, 영문이 아래
    pos = {e.dxf.text: e.dxf.insert.y for e in doc.modelspace()
           if e.dxftype() == "TEXT"}
    assert pos["공사명"] > pos["PROJECT TITLE"]
    assert pos["도면번호"] > pos["DRAWING NO."]


def test_예전에_빠뜨린_칸이_생겼다(tmp_path):
    """승인·날짜·협동설계·주석·개정표. 조사 6.1 에서 우리가 빠뜨렸다고 적힌 것들."""
    doc = ezdxf.new(setup=True)
    draw_frame(doc, [r.polygon for r in ROOMS], TitleBlock())
    texts = _texts(doc)
    assert {"승인", "APPROVED BY", "날짜", "협동설계", "CONSULTANT",
            "주석", "NOTE", "NO.", "REVISION"} <= texts


def test_중심표시와_개정_삼각형을_그린다():
    """가장자리 눈금 상3 하3 좌3 = 9개. 개정 삼각형 3개."""
    doc = ezdxf.new(setup=True)
    draw_frame(doc, [r.polygon for r in ROOMS], TitleBlock())
    msp = doc.modelspace()
    # 삼각형 = 꼭짓점 3개짜리 닫힌 폴리라인
    tri = [e for e in msp if e.dxftype() == "LWPOLYLINE"
           and len(e) == 3 and e.closed]
    assert len(tri) == 3
    # 중심 표시는 끄면 사라진다
    doc2 = ezdxf.new(setup=True)
    draw_frame(doc2, [r.polygon for r in ROOMS], TitleBlock(),
               frame=SheetFrameSpec(center_marks=False))
    n1 = sum(1 for e in doc.modelspace() if e.dxftype() == "LINE")
    n2 = sum(1 for e in doc2.modelspace() if e.dxftype() == "LINE")
    assert n1 - n2 == 9


def test_평면이_도곽을_넘으면_알린다():
    """도곽을 늘리지 않는다. 실제 설계는 축척을 바꾸거나 도면을 나눈다."""
    huge = [_box(0, 0, 3_000_000, 2_000_000)]
    doc = ezdxf.new(setup=True)
    info = draw_frame(doc, huge, TitleBlock(paper="A4"))
    assert info["warnings"]
    assert "들어가지 않는다" in info["warnings"][0]


def test_평면은_가로로_왼쪽에_붙고_세로로_가운데다():
    """가로도 가운데로 놓았다가 **범례가 제목란을 덮었다.**

    `dxf_writer` 의 범례가 평면 오른쪽 끝 + 60mm 부터 약 90mm 폭으로 붙는다.
    평면을 가운데로 밀면 그 자리가 좁아진다. 렌더해서 눈으로 보고 알았다.
    """
    doc = ezdxf.new(setup=True)
    polys = [_box(0, 0, 12_000, 8_000)]
    info = draw_frame(doc, polys, TitleBlock(paper="A1", scale_denom=100))
    u = 100.0                                    # A1 이라 paper_factor = 1
    edge = next(e for e in doc.modelspace() if e.dxftype() == "LWPOLYLINE"
                and len(e) == 4 and e.closed)
    pts = edge.get_points("xy")
    ox, oy = min(p[0] for p in pts), min(p[1] for p in pts)
    ax0, ay0, _, ay1 = A1_AREA
    assert abs((ox + ax0 * u) - 0) < 1.0                      # 왼쪽에 붙는다
    below = 0 - (oy + ay0 * u)
    above = (oy + ay1 * u) - 8_000
    assert abs(below - above) < 1.0                           # 위아래 가운데
    assert info["scale_denom"] == 100


def _frame_origin(doc):
    """종이 가장자리 사각형에서 도곽 원점을 되찾는다."""
    edge = next(e for e in doc.modelspace() if e.dxftype() == "LWPOLYLINE"
                and e.dxf.layer == "도곽" and len(e) == 4 and e.closed)
    pts = edge.get_points("xy")
    return min(p[0] for p in pts), min(p[1] for p in pts)


def test_도곽은_평면이_아니라_그려진_것_전부를_감싼다():
    """**범례가 제목란 띠를 덮었다.** 평면만 보고 도곽을 맞춘 탓이다.

    `dxf_writer` 의 범례가 평면 오른쪽에 7,200mm(실척) 붙는다.
    제목란이 우측 전체 세로 띠로 바뀌면서 그 자리를 잃었다.
    렌더해서 눈으로 보고 알았다 - 시험은 못 잡았다.
    """
    rs = [RoomShape("1", "가타정실", "D", _box(0, 0, 30_000, 14_400)),
          RoomShape("2", "가충전실", "B", _box(0, 0, 100, 100))]
    doc = build_cleanliness_sheet(rs)
    info = draw_frame(doc, [r.polygon for r in rs], TitleBlock(paper="A1"))
    s = info["scale_denom"]
    ox, _ = _frame_origin(doc)
    right = max(e.dxf.insert.x + len(e.dxf.text) * e.dxf.height
                for e in doc.modelspace()
                if e.dxftype() == "TEXT" and e.dxf.layer == "범례")
    assert (right - ox) / s <= A1_TITLE[0]       # 제목란 띠를 안 넘는다


def test_그리드가_도곽_밖으로_새지_않는다():
    """축선은 평면 밖으로 6mm 나가고 축 이름 원이 더 나간다. 자리를 빼 둔다."""
    rs = [RoomShape("1", "가타정실", "D", _box(0, 0, 30_000, 14_400))]
    doc = build_cleanliness_sheet(rs)
    info = draw_frame(doc, [r.polygon for r in rs], TitleBlock(paper="A1"),
                      GridSpec(x_spans=[10_000] * 3, y_spans=[14_400]))
    s = info["scale_denom"]
    ox, oy = _frame_origin(doc)
    ax0, ay0, ax1, ay1 = A1_AREA
    for e in doc.modelspace():
        if e.dxftype() != "CIRCLE" or e.dxf.layer != "도곽":
            continue
        c, r = e.dxf.center, e.dxf.radius
        assert (c.x - r - ox) / s >= ax0 - 0.5
        assert (c.y - r - oy) / s >= ay0 - 0.5
        assert (c.y + r - oy) / s <= ay1 + 0.5


# ───────────────────────────── 값을 만들어 넣지 않는다
def test_표제란_값을_만들어_넣지_않는다(tmp_path):
    """`NO.` 를 0 으로 채우면 승인본이라고 말하는 것이 된다."""
    doc = build_cleanliness_sheet(ROOMS)
    draw_frame(doc, [r.polygon for r in ROOMS], TitleBlock())
    p = tmp_path / "a.dxf"
    save(doc, p)
    texts = [e.dxf.text for e in ezdxf.readfile(p).modelspace()
             if e.dxftype() == "TEXT"]
    # 칸 이름은 있고 값은 없다
    assert "공사명" in texts and "PROJECT TITLE" in texts
    assert "0" not in texts
    assert "" not in texts


def test_축척은_지어낸_값이_아니라_계산한_값이다():
    """빈 표제란에도 축척은 들어간다. 우리가 실제로 그린 배율이기 때문이다."""
    doc = ezdxf.new(setup=True)
    draw_frame(doc, [r.polygon for r in ROOMS],
               TitleBlock(paper="A1", scale_denom=150))
    assert {"1/150", "1/300"} <= _texts(doc)


# ───────────────────────────── 축척 두 줄
def test_축척을_A1_A3_두_줄로_적는다():
    """원도는 A1 로 그리고 A3 로 축소 출력한다. 같은 도면의 축척이 둘이다.

    `18. 연구소 A-311 정면도  A1 : 1/75  A3 : 1/150`
    """
    doc = ezdxf.new(setup=True)
    draw_frame(doc, [r.polygon for r in ROOMS],
               TitleBlock(paper="A1", scale_denom=75))
    texts = _texts(doc)
    assert "A1 :" in texts and "A3 :" in texts
    assert "1/75" in texts and "1/150" in texts


def test_A3로_그리면_A1_줄이_절반이_된다():
    assert scale_rows("A1", 200) == ("1/200", "1/400")
    assert scale_rows("A3", 200) == ("1/100", "1/200")


def test_예건사_서식에_없는_용지는_축척칸을_비운다():
    """274벌 전수에서 A0·A2·A4 는 한 벌도 없었다. 지어내지 않는다."""
    assert scale_rows("A2", 100) == ("", "")
    doc = ezdxf.new(setup=True)
    info = draw_frame(doc, [r.polygon for r in ROOMS],
                      TitleBlock(paper="A2", scale_denom=100))
    assert any("A1/A3 뿐이다" in w for w in info["warnings"])


# ───────────────────────────── 개정 이력
def test_개정이력을_아래에서_위로_쌓는다(tmp_path):
    """서식이 그렇게 생겼다. 머리글이 맨 아래(y 234~243), 개정 3줄이 그 위로."""
    revs = [Revision("0", "2023-03-10", "For Approval", "J.W.Moon", "CLIENT"),
            Revision("A", "2022-09-23", "For Review", "J.K Park", "CLIENT")]
    doc = build_cleanliness_sheet(ROOMS)
    draw_frame(doc, [r.polygon for r in ROOMS], TitleBlock(revisions=revs))
    p = tmp_path / "a.dxf"
    save(doc, p)
    msp = ezdxf.readfile(p).modelspace()
    pos = {e.dxf.text: e.dxf.insert.y for e in msp if e.dxftype() == "TEXT"}
    assert "For Approval" in pos and "For Review" in pos
    # 머리글이 두 개정보다 아래에 있다
    assert pos["NO."] < pos["For Approval"]
    assert pos["For Approval"] < pos["For Review"]   # 최신이 아래->위로 첫 줄


def test_개정이_세_줄을_넘으면_알린다():
    """서식에 칸이 3줄뿐이다. **서식을 늘리지 않는다.**"""
    revs = [Revision(str(i), "2023-01-01", f"rev{i}") for i in range(4)]
    doc = ezdxf.new(setup=True)
    info = draw_frame(doc, [r.polygon for r in ROOMS],
                      TitleBlock(paper="A1", revisions=revs))
    assert any("칸이" in w and "3줄뿐" in w for w in info["warnings"])


# ───────────────────────────── 주석 칸
def test_주석은_제일_큰_칸에_여러_줄로_들어간다():
    lines = [f"- 주기 {i}" for i in range(8)]
    doc = ezdxf.new(setup=True)
    info = draw_frame(doc, [r.polygon for r in ROOMS],
                      TitleBlock(paper="A1", note=lines))
    assert set(lines) <= _texts(doc)
    assert info["warnings"] == []


def test_주석이_칸을_넘치면_알린다():
    doc = ezdxf.new(setup=True)
    info = draw_frame(doc, [r.polygon for r in ROOMS],
                      TitleBlock(paper="A1", note=[f"줄{i}" for i in range(200)]))
    assert any("못 그렸다" in w for w in info["warnings"])


def test_글자_폭을_어림하지_않고_잰다():
    """어림하면 넘치는 것을 못 잡는다. 이 공사명이 실제로 삐져나왔다.

    칸 안폭 76mm. 어림(한글 1.0h / 아스키 0.6h)은 55.3mm 로 통과시킨다.
    """
    from gxpai.generate.sheet_frame import _est_width
    long = "OO제약 내용고형제 GMP 신축공사"
    assert _est_width(long, 3.5) > 76.0
    assert _est_width("", 3.5) == 0.0
    # 길수록 넓다
    assert _est_width("가나다", 3.5) > _est_width("가나", 3.5)
    # 높이에 비례한다
    assert abs(_est_width(long, 7.0) - _est_width(long, 3.5) * 2) < 0.5


def test_긴_공사명이_제목란을_넘치면_알린다():
    doc = ezdxf.new(setup=True)
    info = draw_frame(doc, [r.polygon for r in ROOMS],
                      TitleBlock(paper="A1", scale_denom=100,
                                 project_title="OO제약 내용고형제 GMP 신축공사"))
    assert any("공사명" in w and "넘친다" in w for w in info["warnings"])


def test_값이_칸을_넘치면_알린다():
    doc = ezdxf.new(setup=True)
    info = draw_frame(doc, [r.polygon for r in ROOMS],
                      TitleBlock(paper="A1", scale_denom=100,
                                 drawing_title="가" * 60))
    assert any("넘친다" in w for w in info["warnings"])


def test_발주처명_칸은_확정하지_못했다고_적는다():
    """예건사 서식에 발주처명 칸이 없다. 로고 자리로 **추정**한 칸에 넣는다."""
    doc = ezdxf.new(setup=True)
    info = draw_frame(doc, [r.polygon for r in ROOMS],
                      TitleBlock(paper="A1", project_owner="OO제약"))
    assert "OO제약" in _texts(doc)
    assert any("확인 필요" in n for n in info["notes"])


# ───────────────────────────── 템플릿 DXF
def _make_template(path, block_name: str, junk: bool = True):
    """도곽을 **블록 안에** 넣은 템플릿 DXF 를 만든다.

    저장소에 고객 DXF 를 넣지 않으려고 우리 서식으로 만들어 쓴다.
    블록 이름은 일부러 이상하게 준다 - 이름으로 찾으면 안 되기 때문이다.
    """
    from gxpai.generate.sheet_frame import _draw_form

    doc = ezdxf.new(setup=True)
    doc.layers.add("도곽")
    doc.layers.add("도곽-발주처값")
    blk = doc.blocks.new(name=block_name)
    _draw_form(blk, 0.0, 0.0, 1.0, "도곽", SheetFrameSpec())
    if junk:
        # 발주처가 채운 값. 가져오면 안 된다.
        blk.add_text("2020.07.", height=3.5,
                     dxfattribs={"layer": "도곽-발주처값"}
                     ).set_placement((795.0, 40.0))
    msp = doc.modelspace()
    msp.add_blockref(block_name, (0, 0),
                     dxfattribs={"xscale": 100, "yscale": 100})
    if junk:
        # 모델스페이스에 평면이 있다. bbox 가 도곽보다 훨씬 크다.
        msp.add_lwpolyline([(0, 0), (500_000, 0), (500_000, 300_000),
                            (0, 300_000)], close=True)
    doc.saveas(path)
    return path


def test_템플릿_없이도_도곽이_그려진다():
    """**직접 그리는 쪽이 기본이다.** 템플릿이 없어도 도면이 나와야 한다."""
    doc = ezdxf.new(setup=True)
    info = draw_frame(doc, [r.polygon for r in ROOMS], TitleBlock(paper="A1"))
    assert info["template"] is False
    assert info["warnings"] == []
    assert {"공사명", "도면번호", "A1 :"} <= _texts(doc)
    assert sum(1 for e in doc.modelspace() if e.dxftype() == "LINE") > 20


def test_템플릿을_블록_이름이_아니라_칸으로_찾는다(tmp_path):
    """`x-form` `X_FORM` `MAIN_FORM` `종근당 sheet` 로 제각각이다.

    이름으로 거르다가 두 파일을 통째로 놓친 이력이 있다.
    """
    for name in ("x-form", "X_FORM", "MAIN_FORM", "종근당 sheet", "zzz"):
        p = _make_template(tmp_path / f"{abs(hash(name))}.dxf", name)
        ents, warn = load_template_frame(p)
        assert ents, name
        assert any(name in w for w in warn), name


def test_템플릿에서_도곽만_떼어_온다(tmp_path):
    """모델스페이스에 평면이 같이 있어도 **넓이가 작은 도곽 블록**을 고른다."""
    p = _make_template(tmp_path / "t.dxf", "x-form")
    ents, _ = load_template_frame(p)
    xs = [c for r in ents for c in (
        (r["p"][0], r["p"][2]) if r["t"] == "line"
        else [x for x, _ in r["pts"]] if r["t"] == "poly" else (r["p"][0],))]
    # A1 용지 mm 로 정규화돼 돌아온다. 500m 짜리 평면이 섞이면 안 된다
    assert max(xs) <= A1_W + 0.5


def test_템플릿의_발주처_값은_안_가져온다(tmp_path):
    """조사에 `쓰기 전에 지워라` 라고 적힌 그 값이다."""
    p = _make_template(tmp_path / "t.dxf", "x-form")
    ents, _ = load_template_frame(p)
    assert "2020.07." not in {r.get("s") for r in ents}


def test_템플릿을_주면_그걸로_그린다(tmp_path):
    p = _make_template(tmp_path / "t.dxf", "x-form")
    doc = ezdxf.new(setup=True)
    info = draw_frame(doc, [r.polygon for r in ROOMS],
                      TitleBlock(paper="A1", scale_denom=100,
                                 drawing_title="청정도 구분도"),
                      frame=SheetFrameSpec(template_dxf=str(p)))
    assert info["template"] is True
    texts = _texts(doc)
    assert "공사명" in texts               # 서식은 템플릿에서 왔다
    assert "청정도 구분도" in texts        # 값은 우리가 얹는다
    assert any("템플릿" in n for n in info["notes"])


def test_템플릿에_도곽이_없으면_직접_그린다(tmp_path):
    """조용히 빈 도면을 내지 않는다. 알리고 좌표로 그린다."""
    doc0 = ezdxf.new(setup=True)
    doc0.modelspace().add_line((0, 0), (100, 100))
    p = tmp_path / "empty.dxf"
    doc0.saveas(p)

    doc = ezdxf.new(setup=True)
    info = draw_frame(doc, [r.polygon for r in ROOMS],
                      TitleBlock(paper="A1"),
                      frame=SheetFrameSpec(template_dxf=str(p)))
    assert info["template"] is False
    assert any("못 찾았다" in w for w in info["warnings"])
    assert "공사명" in _texts(doc)          # 그래도 도곽은 나왔다


def test_템플릿_경로가_틀리면_알리고_직접_그린다(tmp_path):
    doc = ezdxf.new(setup=True)
    info = draw_frame(doc, [r.polygon for r in ROOMS], TitleBlock(paper="A1"),
                      frame=SheetFrameSpec(
                          template_dxf=str(tmp_path / "없는파일.dxf")))
    assert info["template"] is False
    assert info["warnings"]
    assert "공사명" in _texts(doc)


# ───────────────────────────── 그리드
def test_그리드_축선과_이름이_그려진다(tmp_path):
    doc = build_cleanliness_sheet(ROOMS)
    info = draw_frame(doc, [r.polygon for r in ROOMS], TitleBlock(),
                      GridSpec(x_spans=[6_000, 6_000],
                               y_spans=[8_000, 2_500]))
    p = tmp_path / "a.dxf"
    save(doc, p)
    texts = _texts(ezdxf.readfile(p))
    # 스팬 2개 -> 축선 3개
    for n in ("X1", "X2", "X3", "Y1", "Y2", "Y3"):
        assert n in texts
    assert info["axes"] == 6


def test_스팬_치수를_적는다(tmp_path):
    doc = build_cleanliness_sheet(ROOMS)
    draw_frame(doc, [r.polygon for r in ROOMS], TitleBlock(),
               GridSpec(x_spans=[18_000, 6_000]))
    p = tmp_path / "a.dxf"
    save(doc, p)
    texts = _texts(ezdxf.readfile(p))
    assert "18,000" in texts
    assert "6,000" in texts


def test_그리드를_안_주면_안_그린다(tmp_path):
    doc = build_cleanliness_sheet(ROOMS)
    info = draw_frame(doc, [r.polygon for r in ROOMS], TitleBlock())
    assert info["axes"] == 0


def test_축_이름_접두를_바꿀_수_있다(tmp_path):
    """도면마다 다르다. A~ / 1~ 을 쓰는 곳도 있다."""
    doc = build_cleanliness_sheet(ROOMS)
    draw_frame(doc, [r.polygon for r in ROOMS], TitleBlock(),
               GridSpec(x_spans=[6_000], y_spans=[6_000],
                        x_prefix="A", y_prefix="1-"))
    texts = _texts(doc)
    assert "A1" in texts and "1-1" in texts


def test_bbox_는_없으면_None():
    assert bbox([]) is None
    assert bbox([_box(0, 0, 10, 10)]) == (0, 0, 10, 10)


def test_용지_목록에_A0까지_있다():
    for k in ("A4", "A3", "A2", "A1", "A0"):
        assert k in PAPER
