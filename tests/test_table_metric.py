"""GriTS. **표를 얼마나 잘 읽었나를 숫자로.** 지금까지는 통과/실패뿐이었다."""
from __future__ import annotations

import zipfile

import pytest

from gxpai.ingest import office
from gxpai.ingest.table_metric import (
    Cell,
    from_office_grid,
    from_rows,
    grits,
    spans_to_grid,
)

HEADER = [("공정", 1, 1), ("실명", 1, 1), ("청정도", 1, 1)]


def _truth():
    return spans_to_grid([
        [("포장 공정", 1, 3)],
        HEADER,
        [("칭량", 2, 1), ("칭량실", 1, 1), ("D", 1, 1)],
        [("칭량전 보관실", 1, 1), ("D", 1, 1)],
    ])


def test_자기자신은_만점():
    r = grits(_truth(), _truth())
    assert r.top == 1.0 and r.con == 1.0
    assert r.mismatches == []


def test_병합을_안_펴면_점수가_떨어진다():
    """`gridSpan` 을 한 칸으로 세면 그 줄만 칸이 밀린다. **그게 점수로 보인다.**"""
    bad = from_rows([["포장 공정"], ["공정", "실명", "청정도"],
                     ["칭량", "칭량실", "D"], ["", "칭량전 보관실", "D"]])
    r = grits(_truth(), bad)
    assert 0.0 < r.top < 1.0
    assert r.mismatches                      # 어디가 틀렸는지 같이 낸다
    # 병합 정보가 어긋난 칸이 진단에 나온다
    assert any(m["정답 병합"] != m["읽은 병합"] for m in r.mismatches)


def test_한_칸만_틀리면_뒤가_통째로_틀리지_않는다():
    """**논문이 짚은 실패 방식이다.** 절대 위치로 비교하면 한 번 밀린 뒤가 다 틀린다.

    GriTS 는 2차원 순서를 지키며 가장 비슷한 부분구조를 맞춰서 이걸 피한다.
    한 칸 오타의 벌점이 표 전체를 무너뜨리면 안 된다.
    """
    truth = spans_to_grid([[("a", 1, 1), ("b", 1, 1), ("c", 1, 1)],
                           [("d", 1, 1), ("e", 1, 1), ("f", 1, 1)]])
    one_off = spans_to_grid([[("a", 1, 1), ("X", 1, 1), ("c", 1, 1)],
                             [("d", 1, 1), ("e", 1, 1), ("f", 1, 1)]])
    r = grits(truth, one_off)
    assert r.top == 1.0                      # 배치는 그대로다
    assert r.con > 0.75                       # 내용은 한 칸만 깎인다


def test_자리가_달라도_같은_점수다():
    """논문 속성 5. 맞게 읽은 칸은 **표 어디에 있든 같은 점수**를 받는다."""
    a = spans_to_grid([[("x", 1, 2), ("y", 1, 1)]])
    b = spans_to_grid([[("y", 1, 1), ("x", 1, 2)]])
    assert grits(a, a).top == grits(b, b).top == 1.0


def test_행과_열을_바꿔도_같다():
    """논문 속성 4. 행과 열은 **똑같이 중요하다.**"""
    truth = spans_to_grid([[("a", 1, 1), ("b", 1, 1)], [("c", 1, 1), ("d", 1, 1)]])
    pred = spans_to_grid([[("a", 1, 1), ("b", 1, 1)], [("c", 1, 1), ("X", 1, 1)]])
    r1 = grits(truth, pred)
    tt = [list(c) for c in zip(*truth, strict=True)]
    pp = [list(c) for c in zip(*pred, strict=True)]
    r2 = grits(tt, pp)
    assert abs(r1.con - r2.con) < 1e-9


def test_빈_표():
    assert grits([], []).top == 1.0
    assert grits(_truth(), []).top == 0.0


def test_근사_두_방향이_벌어지면_적어준다():
    """2D-LCS 는 NP-hard 라 근사다. **근사라는 것을 산출물이 말해야 한다.**"""
    r = grits(_truth(), _truth())
    lo, hi = r.top_bounds
    assert lo == hi == 1.0                    # 같으면 조용하다


def test_줄마다_칸수가_달라도_안_버린다():
    """짧은 줄을 버리면 그 줄이 사라져 **점수가 좋아 보인다.**"""
    g = from_rows([["a", "b", "c"], ["d"]])
    assert len(g) == 2 and len(g[0]) == len(g[1]) == 3


# --- 실제 docx 파서 점수 ---------------------------------------------------

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def _tc(text, span=0, vmerge=""):
    pr = ""
    if span:
        pr += f'<w:gridSpan w:val="{span}"/>'
    if vmerge:
        pr += ("<w:vMerge/>" if vmerge == "continue"
               else '<w:vMerge w:val="restart"/>')
    pr = f"<w:tcPr>{pr}</w:tcPr>" if pr else ""
    return f"<w:tc>{pr}<w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:tc>"


def _docx(path, body):
    xml = f'<?xml version="1.0"?><w:document {W}><w:body>{body}</w:body></w:document>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", xml)
    return str(path)


def test_docx_파서_점수를_잰다(tmp_path):
    """**통과/실패가 아니라 점수로 말한다.** 파서를 고쳤을 때 나아졌는지 알 수 있다."""
    body = ("<w:tbl>"
            "<w:tr>" + _tc("포장 공정", span=3) + "</w:tr>"
            "<w:tr>" + _tc("공정") + _tc("실명") + _tc("청정도") + "</w:tr>"
            "<w:tr>" + _tc("칭량", vmerge="restart") + _tc("칭량실") + _tc("D")
            + "</w:tr>"
            "<w:tr>" + _tc("", vmerge="continue") + _tc("칭량전 보관실") + _tc("D")
            + "</w:tr></w:tbl>")
    grids = office.read_grids(_docx(tmp_path / "q.docx", body))
    assert len(grids) == 1

    # 정답은 **세로 병합을 편 뒤**의 모습이다. `office.py` 가 위에서 물려받으므로
    #   `칭량` 이 두 줄에 다 있어야 맞다. 가로 병합은 원래 폭이 남아 있어야 한다
    truth = spans_to_grid([
        [("포장 공정", 1, 3)],
        HEADER,
        [("칭량", 1, 1), ("칭량실", 1, 1), ("D", 1, 1)],
        [("칭량", 1, 1), ("칭량전 보관실", 1, 1), ("D", 1, 1)],
    ])
    r = grits(truth, from_office_grid(grids[0]))
    assert r.top == 1.0, r.note
    assert r.con == pytest.approx(1.0), r.mismatches


def test_병합을_안_편_파서였다면_점수가_낮았을_것(tmp_path):
    """회귀 방지. **지금 점수가 1.0 인 것이 우연이 아님을 보인다.**"""
    truth = spans_to_grid([
        [("포장 공정", 1, 3)],
        HEADER,
        [("칭량", 1, 1), ("칭량실", 1, 1), ("D", 1, 1)],
        [("칭량", 1, 1), ("칭량전 보관실", 1, 1), ("D", 1, 1)],
    ])
    naive = from_rows([["포장 공정"], ["공정", "실명", "청정도"],
                       ["칭량", "칭량실", "D"], ["", "칭량전 보관실", "D"]])
    assert grits(truth, naive).top < 0.85


def _cells(spec):
    return [[Cell(*c) for c in row] for row in spec]


def test_상대좌표를_쓴다_절대좌표가_아니다():
    """같은 병합 모양이면 표 어디에 있어도 같다. 절대 위치를 쓰면 이게 깨진다."""
    a = _cells([[(0, 0, 2, 1, "x")], [(-1, 0, 2, 1, "x")]])
    b = _cells([[(0, 0, 2, 1, "y")], [(-1, 0, 2, 1, "y")]])
    assert grits(a, b).top == 1.0            # 배치는 같다
    assert grits(a, b).con < 1.0             # 글자는 다르다


# ─────────────────────────────────────────────────────────────────────
# 2026-07-31. **빈 칸을 전부 물려받으면 없는 값을 지어낸다.**
#
# 실제 질의서에서 `냉동 보관실` 온도 칸이 비어 있는데 바로 위 `냉장 보관실`
# 의 `2~8` 을 물려받아 **냉동실이 영상 2~8도**가 됐다.
# 그 문서 하나에서 `빈 칸인데 위에 값이 있는` 칸 52개 중 17개가 vMerge 표시가
# 없었다. 3분의 1이 지어낸 값이었다.
# ─────────────────────────────────────────────────────────────────────

def test_vMerge_표시가_있어야_물려받는다(tmp_path):
    """표시 있는 칸은 물려받고, 없는 빈칸은 **빈칸으로 둔다.**"""
    body = ("<w:tbl>"
            "<w:tr>" + _tc("보관소명") + _tc("온도") + _tc("비고") + "</w:tr>"
            "<w:tr>" + _tc("냉장 보관실") + _tc("2~8") + _tc("챔버", vmerge="restart")
            + "</w:tr>"
            # 냉동실: 이름은 있고 온도는 **빈칸**(vMerge 없음), 비고는 vMerge continue
            "<w:tr>" + _tc("냉동 보관실") + _tc("") + _tc("", vmerge="continue")
            + "</w:tr></w:tbl>")
    g = office.read_grids(_docx(tmp_path / "q.docx", body))[0]
    last = [c[0] for c in g[-1]]
    assert last[0] == "냉동 보관실"
    assert last[1] == "", "vMerge 가 없는 빈칸을 위 값(2~8)으로 채우면 안 된다"
    assert last[2] == "챔버", "vMerge continue 는 물려받아야 한다"


def test_방목록의_세로병합은_그대로_물려받는다(tmp_path):
    """질의서 `공정` 칸은 진짜 vMerge 다. 고침이 이걸 깨면 안 된다."""
    body = ("<w:tbl>"
            "<w:tr>" + _tc("공정") + _tc("실명") + "</w:tr>"
            "<w:tr>" + _tc("칭량", vmerge="restart") + _tc("칭량실") + "</w:tr>"
            "<w:tr>" + _tc("", vmerge="continue") + _tc("칭량전 보관실") + "</w:tr>"
            "<w:tr>" + _tc("", vmerge="continue") + _tc("칭량후 보관실")
            + "</w:tr></w:tbl>")
    g = office.read_grids(_docx(tmp_path / "q.docx", body))[0]
    assert [r[0][0] for r in g[1:]] == ["칭량", "칭량", "칭량"]
