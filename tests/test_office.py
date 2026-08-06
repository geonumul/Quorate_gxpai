"""docx/hwpx 읽기. **합성 문서로 시험한다** - 고객 질의서는 저장소에 안 들어간다."""
from __future__ import annotations

import zipfile

import pytest

from gxpai.ingest import office

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
MC = 'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'


def _p(text: str) -> str:
    return f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>"


def _tc(text: str, span: int = 0, vmerge: str = "") -> str:
    pr = ""
    if span:
        pr += f'<w:gridSpan w:val="{span}"/>'
    if vmerge:
        pr += ("<w:vMerge/>" if vmerge == "continue"
               else '<w:vMerge w:val="restart"/>')
    pr = f"<w:tcPr>{pr}</w:tcPr>" if pr else ""
    return f"<w:tc>{pr}{_p(text)}</w:tc>"


def _tr(*cells: str) -> str:
    return "<w:tr>" + "".join(cells) + "</w:tr>"


def _docx(path, body: str) -> str:
    xml = (f'<?xml version="1.0"?><w:document {W} {MC}><w:body>{body}'
           "</w:body></w:document>")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", xml)
    return str(path)


HEADER = _tr(_tc("No"), _tc("공정"), _tc("실명"), _tc("필요"), _tc("확인"),
             _tc("청정도"), _tc("비고"))


def test_표를_파이프로_읽는다(tmp_path):
    body = "<w:tbl>" + HEADER + _tr(
        _tc("1"), _tc("칭량"), _tc("칭량실"), _tc("●"), _tc("●"), _tc("D"),
        _tc("장비수량:1ea")) + "</w:tbl>"
    got = office.read(_docx(tmp_path / "q.docx", body))
    assert got.ok and got.tables == 1
    assert "칭량 | 칭량실 | ● | ● | D" in got.text


def test_가로병합은_칸수만큼_반복한다(tmp_path):
    """`gridSpan` 을 한 칸으로 세면 **그 줄만 칸이 밀려** 등급 자리가 어긋난다."""
    body = ("<w:tbl>" + _tr(_tc("포장 공정", span=7)) + HEADER
            + _tr(_tc("1"), _tc("포장"), _tc("포장실"), _tc("●"), _tc("●"),
                  _tc("D"), _tc("")) + "</w:tbl>")
    got = office.read(_docx(tmp_path / "q.docx", body))
    lines = [ln for ln in got.text.splitlines() if ln.strip()]
    # 병합 줄도 헤더 줄도 칸 수가 같아야 한다
    assert len(lines[0].split("|")) == len(lines[1].split("|")) == 7


def test_세로병합은_위에서_물려받는다(tmp_path):
    """질의서의 `공정` 칸이 여러 줄에 걸쳐 있다. 물려받지 않으면 공정이 빈다."""
    body = ("<w:tbl>" + HEADER
            + _tr(_tc("1"), _tc("칭량", vmerge="restart"), _tc("칭량실"),
                  _tc("●"), _tc("●"), _tc("D"), _tc(""))
            + _tr(_tc("2"), _tc("", vmerge="continue"), _tc("칭량전 보관실"),
                  _tc("●"), _tc("●"), _tc("D"), _tc(""))
            + "</w:tbl>")
    got = office.read(_docx(tmp_path / "q.docx", body))
    assert "칭량 | 칭량전 보관실" in got.text


def test_도형_대체본을_두번_읽지_않는다(tmp_path):
    """`mc:Fallback` 까지 읽으면 **같은 방이 두 번** 나온다."""
    body = ("<w:p><mc:AlternateContent>"
            '<mc:Choice Requires="wps"><w:r><w:t>탈의실은 CNC 로 한다</w:t></w:r>'
            "</mc:Choice>"
            "<mc:Fallback><w:r><w:t>탈의실은 CNC 로 한다</w:t></w:r></mc:Fallback>"
            "</mc:AlternateContent></w:p>")
    got = office.read(_docx(tmp_path / "q.docx", body))
    assert got.text.count("탈의실은 CNC 로 한다") == 1


def test_표가_없으면_말해준다(tmp_path):
    got = office.read(_docx(tmp_path / "q.docx", _p("이 문서엔 표가 없다")))
    assert got.ok and got.tables == 0
    assert any("표가 하나도 없다" in n for n in got.notes)


def test_옛_hwp_는_못읽는다고_말한다(tmp_path):
    """**빈 문자열을 주면 '방이 없는 질의서'가 된다.** 이유와 대처를 적어야 한다."""
    p = tmp_path / "q.hwp"
    p.write_bytes(b"\xd0\xcf\x11\xe0")          # OLE 서명
    got = office.read(p)
    assert not got.ok and "hwpx" in got.error


def test_pdf_는_원본을_요청한다(tmp_path):
    p = tmp_path / "q.pdf"
    p.write_bytes(b"%PDF-1.4")
    got = office.read(p)
    assert not got.ok and "docx" in got.error


def test_없는_파일(tmp_path):
    assert not office.read(tmp_path / "없다.docx").ok


def test_원본에서_방까지_한번에(tmp_path):
    """`read_rooms` 는 표가 읽히면 **LLM 을 안 부른다.**"""
    body = "<w:tbl>" + HEADER + _tr(
        _tc("1"), _tc("칭량"), _tc("칭량실"), _tc("●"), _tc("●"), _tc("D"),
        _tc("장비수량:2ea")) + _tr(
        _tc("2"), _tc("탈의"), _tc("칭량탈의실"), _tc("●"), _tc("●"), _tc("CNC"),
        _tc("")) + "</w:tbl>"
    res = office.read_rooms(_docx(tmp_path / "q.docx", body))
    assert res.source == "table"
    assert [r.name for r in res.rooms] == ["칭량실", "칭량탈의실"]
    assert res.rooms[0].attrs.get("equipment_count") == 2


def test_못읽은_파일은_방이_아니라_이유를_준다(tmp_path):
    p = tmp_path / "q.hwp"
    p.write_bytes(b"\xd0\xcf\x11\xe0")
    res = office.read_rooms(p)
    assert res.source == "none" and res.rooms == [] and res.reason


HP = 'xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph"'


def _hwpx(path, sections: list[str]) -> str:
    with zipfile.ZipFile(path, "w") as z:
        for i, s in enumerate(sections):
            z.writestr(f"Contents/section{i}.xml",
                       f'<?xml version="1.0"?><hp:sec {HP}>{s}</hp:sec>')
    return str(path)


def _hp_tc(text: str, span: int = 0) -> str:
    sp = f'<hp:cellSpan colSpan="{span}" rowSpan="1"/>' if span else ""
    return f"<hp:tc>{sp}<hp:p><hp:run><hp:t>{text}</hp:t></hp:run></hp:p></hp:tc>"


def test_hwpx_표(tmp_path):
    tbl = ("<hp:tbl><hp:tr>" + _hp_tc("공정") + _hp_tc("실명") + _hp_tc("청정도")
           + "</hp:tr><hp:tr>" + _hp_tc("칭량") + _hp_tc("칭량실") + _hp_tc("D")
           + "</hp:tr></hp:tbl>")
    got = office.read(_hwpx(tmp_path / "q.hwpx", [tbl]))
    assert got.ok and got.tables == 1
    assert "칭량 | 칭량실 | D" in got.text


def test_hwpx_는_section_전부를_읽는다(tmp_path):
    """0번만 읽으면 **예외도 0건도 아닌 채로** 뒤쪽 방이 사라진다."""
    t1 = ("<hp:tbl><hp:tr>" + _hp_tc("공정") + _hp_tc("실명") + _hp_tc("청정도")
          + "</hp:tr><hp:tr>" + _hp_tc("칭량") + _hp_tc("칭량실") + _hp_tc("D")
          + "</hp:tr></hp:tbl>")
    t2 = ("<hp:tbl><hp:tr>" + _hp_tc("공정") + _hp_tc("실명") + _hp_tc("청정도")
          + "</hp:tr><hp:tr>" + _hp_tc("포장") + _hp_tc("포장실") + _hp_tc("D")
          + "</hp:tr></hp:tbl>")
    got = office.read(_hwpx(tmp_path / "q.hwpx", [t1, t2]))
    assert got.tables == 2 and "포장실" in got.text
    assert any("section 2개" in n for n in got.notes)


def test_hwpx_가로병합(tmp_path):
    tbl = ("<hp:tbl><hp:tr>" + _hp_tc("포장 공정", span=3) + "</hp:tr><hp:tr>"
           + _hp_tc("공정") + _hp_tc("실명") + _hp_tc("청정도") + "</hp:tr></hp:tbl>")
    got = office.read(_hwpx(tmp_path / "q.hwpx", [tbl]))
    lines = [ln for ln in got.text.splitlines() if ln.strip()]
    assert len(lines[0].split("|")) == len(lines[1].split("|")) == 3


@pytest.mark.parametrize("ext", [".doc", ".xlsx", ".zip"])
def test_모르는_형식은_조용히_넘어가지_않는다(tmp_path, ext):
    p = tmp_path / f"q{ext}"
    p.write_bytes(b"x")
    assert not office.read(p).ok
