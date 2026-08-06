# -*- coding: utf-8 -*-
"""`read_blocks` - **표 밖에 값이 있을 때** 문서 순서를 지켜 읽는다.

발주처 IOQ `부유입자 검증` 서식이 이렇게 생겼다.

    [문단] 갱의실(P107)              <- 방 이름이 여기 있다
    [표]   ... 허용기준 ≤3,520,000 ...
    [문단] 복도-2(P114)
    [표]   ... 허용기준 ≤352,000 ...

`read_grids` 는 표만 주니 **어느 방의 값인지 모른다.**
`read()` 는 다 이어 붙여서 표와 문단의 짝을 잃는다.
"""
from __future__ import annotations

import zipfile

from gxpai.ingest import office

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def _p(t):
    return f"<w:p><w:r><w:t>{t}</w:t></w:r></w:p>"


def _tc(t):
    return f"<w:tc><w:p><w:r><w:t>{t}</w:t></w:r></w:p></w:tc>"


def _tbl(*rows):
    return "<w:tbl>" + "".join(
        "<w:tr>" + "".join(_tc(c) for c in r) + "</w:tr>" for r in rows) + "</w:tbl>"


def _docx(path, body):
    xml = f'<?xml version="1.0"?><w:document {W}><w:body>{body}</w:body></w:document>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", xml)
    return str(path)


BODY = (_p("시험 결과")
        + _p("갱의실(P107)") + _tbl(["허용기준", "≤3,520,000"])
        + _p("복도-2(P114)") + _tbl(["허용기준", "≤352,000"]))


def test_문단과_표가_문서_순서대로_나온다(tmp_path):
    b = office.read_blocks(_docx(tmp_path / "a.docx", BODY))
    kinds = [k for k, _ in b]
    assert kinds == ["p", "p", "tbl", "p", "tbl"]


def test_표_직전_문단으로_방을_이을_수_있다(tmp_path):
    """이게 이 함수를 만든 이유다. **못 이으면 값이 어느 방 것인지 모른다.**"""
    b = office.read_blocks(_docx(tmp_path / "a.docx", BODY))
    got, title = {}, ""
    for kind, v in b:
        if kind == "p":
            title = v
        elif title:
            got[title] = v[0][1][0]      # 첫 행 둘째 칸
            title = ""
    assert got == {"갱의실(P107)": "≤3,520,000", "복도-2(P114)": "≤352,000"}


def test_격자_모양이_read_grids_와_같다(tmp_path):
    """두 함수가 같은 표를 다르게 읽으면 어느 쪽을 믿을지 모른다."""
    p = _docx(tmp_path / "a.docx", BODY)
    assert [v for k, v in office.read_blocks(p) if k == "tbl"] == office.read_grids(p)


def test_docx_가_아니면_빈_목록(tmp_path):
    f = tmp_path / "a.hwpx"
    f.write_bytes(b"x")
    assert office.read_blocks(f) == []
    assert office.read_blocks(tmp_path / "없는파일.docx") == []


def test_빈_문단을_버리지_않는다(tmp_path):
    """셈이 어긋나면 순서를 못 믿는다. 거르는 건 쓰는 쪽 몫이다."""
    b = office.read_blocks(_docx(tmp_path / "a.docx", _p("") + _p("가") + _p("")))
    assert [v for _k, v in b] == ["", "가", ""]
