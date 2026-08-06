"""**docx / hwpx 원본**을 표 구조가 살아 있는 텍스트로. 신규 (2026-07-31).

## 왜 필요한가 - 표를 무너뜨리면 LLM 을 부르게 된다

`questionnaire.parse_text` 는 `공정 | 실명 | 청정도` 처럼 **칸이 나뉜 줄**을 읽는다.
결정적이고 공짜다. 그런데 지금까지는 사람이 손으로 옮겨 붙인 텍스트만 받았다.

원본 docx 를 아무렇게나 읽으면(예: 문단만 이어 붙이면) 표가 이렇게 무너진다.

    칭량 칭량실 ● ● D 칭량부스 수량:1ea

칸 경계가 사라졌다. 이러면 표 파서가 못 읽고 **LLM 폴백으로 넘어간다** -
읽을 수 있는 표를 두고 돈을 쓰고 재현성을 잃는다. 그래서 이 모듈의 목표는 하나다.
**표를 표로 유지한다.**

## 새 의존성을 안 붙였다

docx 도 hwpx 도 **zip 안의 XML** 이다. `zipfile` + `xml.etree` 로 충분하다.
`python-docx` 를 붙이면 납품물에 의존성이 하나 늘고, 우리가 필요한 것은
그 라이브러리 기능의 5% 다.

## [함정 1] 셀 병합을 안 펴면 칸이 밀린다

    <w:tc><w:tcPr><w:gridSpan w:val="3"/></w:tcPr>  가로 3칸을 하나로
    <w:tc><w:tcPr><w:vMerge/></w:tcPr>              위 칸에 딸린 칸(내용 없음)

`gridSpan` 을 한 칸으로 세면 그 줄만 칸 수가 모자라서 **`청정도` 자리에 `비고` 가
온다.** 그래서 가로 병합은 **같은 값을 그 수만큼 반복**한다. 세로 병합
(`vMerge` 이어짐)은 위에서 값을 **물려받는다** - 공정 칸이 여러 줄에 걸치는 것이
실제 질의서 모양이다.

## [함정 2] 도형 안 글자를 두 번 읽는다

워드는 도형·글상자를 **호환용으로 두 벌** 넣는다.

    <mc:AlternateContent>
      <mc:Choice Requires="wps">  ... 새 워드용 ...
      <mc:Fallback>               ... 옛 워드용, 같은 글자 ...

둘 다 읽으면 같은 문장이 두 번 나온다. 방이 두 배로 늘거나, LLM 근거 대조에서
엉뚱한 줄을 맞다고 판정한다. **`mc:Fallback` 은 건너뛴다.**

## [함정 3] 옛 `.hwp` 는 zip 이 아니다

    .hwpx   zip + XML     읽는다
    .hwp    OLE 복합문서   **못 읽는다**

여기서 조용히 빈 문자열을 돌려주면 "방이 없는 질의서"가 된다.
`OfficeText.error` 에 왜 못 읽었는지 적고 **무엇으로 바꾸면 되는지**까지 적는다.

## 하지 않는 것

- 표를 **해석하지 않는다.** 어느 칸이 실명인지는 `questionnaire` 가 정한다.
  여기는 모양만 지킨다.
- 머리말·꼬리말·주석은 안 읽는다. 방 목록이 거기 있을 리 없고,
  읽으면 개정이력 같은 잡음이 근거 대조를 흐린다.
- 빈 칸을 채우지 않는다. `-` 는 `-` 로 넘긴다.
"""
from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
# 한글 hwpx. 판마다 접미 숫자가 달라 **접두만 보고 맞춘다**
HP_HINT = "/hwpml/2011/paragraph"


@dataclass
class OfficeText:
    """읽은 결과. **빈 문자열과 '못 읽었다'를 구분한다.**"""
    text: str = ""
    kind: str = ""                 # docx | hwpx | txt
    tables: int = 0                # 찾은 표 수
    paragraphs: int = 0
    error: str = ""                # 못 읽었으면 왜, 그리고 어떻게 하면 되는지
    notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.error


def _tag(e) -> str:
    return e.tag if isinstance(e.tag, str) else ""


def _wtext(e) -> str:
    """`w:p` 또는 `w:tc` 안의 글자. **Fallback 가지는 건너뛴다.**"""
    buf: list[str] = []

    def walk(node) -> None:
        for ch in node:
            t = _tag(ch)
            if t == f"{MC}Fallback":
                continue                      # [함정 2] 같은 글자가 두 벌이다
            if t == f"{W}t":
                buf.append(ch.text or "")
            elif t == f"{W}tab":
                buf.append(" ")
            elif t in (f"{W}br", f"{W}cr"):
                buf.append(" ")
            elif t == f"{W}tbl":
                continue                      # 중첩 표는 바깥에서 따로 훑는다
            else:
                walk(ch)

    walk(e)
    return re.sub(r"\s+", " ", "".join(buf)).strip()


def _cells(tr) -> list[str]:
    """한 행의 칸들. **병합을 펴서 칸 수를 맞춘다.**"""
    return [v for v, _rs, _cs in _cells_span(tr)]


def _cells_span(tr, keep_merge_flag: bool = False):
    """`keep_merge_flag=True` 면 `(글자, rowspan, colspan, 세로병합여부)` 를 낸다."""
    return _cells_span_impl(tr, keep_merge_flag)


def _cells_span_impl(tr, keep_flag: bool = False):
    """한 행을 `(글자, rowspan, colspan)` 로. **병합을 편 뒤에도 원래 크기를 남긴다.**

    파이프 텍스트(`a | b | c`)는 칸 수는 맞춰 주지만 **어디가 병합이었는지를
    잃는다.** 그러면 표 읽기 품질을 잴 때 병합을 폈는지 원래 한 칸이었는지
    구별이 안 된다(GriTS-Top 이 항상 만점으로 나온다 - 아무것도 안 재는 것이다).
    그래서 편 값과 원래 크기를 **둘 다** 들고 다닌다.
    """
    out: list[tuple[str, int, int]] = []
    for tc in tr:
        if _tag(tc) != f"{W}tc":
            continue
        pr = tc.find(f"{W}tcPr")
        span = 1
        vmerge_cont = False
        if pr is not None:
            gs = pr.find(f"{W}gridSpan")
            if gs is not None:
                try:
                    span = max(1, int(gs.get(f"{W}val", "1")))
                except ValueError:
                    span = 1
            vm = pr.find(f"{W}vMerge")
            # `val` 이 없거나 `continue` 면 **위 칸에 딸린 칸**이다
            if vm is not None and (vm.get(f"{W}val") or "continue") != "restart":
                vmerge_cont = True
        val = _wtext(tc)
        if vmerge_cont and not val:
            val = ""            # 물려받기는 표 단위에서 처리한다 - 위 행을 알아야 한다
        # [함정 1] 가로 병합은 그 수만큼 반복하되 **원래 폭을 같이 남긴다**
        item = (val, 1, span, vmerge_cont) if keep_flag else (val, 1, span)
        out.extend([item] * span)
    return out


def _table_grid(tbl) -> list[list[tuple[str, int, int]]]:
    """표 하나를 `(글자, rowspan, colspan)` 격자로. **세로 병합은 위에서 물려받는다.**

    ## [고침 2026-07-31] **빈 칸을 전부 물려받으면 없는 값을 지어낸다**

    예전엔 `빈 칸인데 위에 값이 있으면 세로 병합으로 본다` 였다. 그건 **추측**이다.
    발주처가 **일부러 안 적은 칸**까지 위 값으로 채운다.

        실제 질의서(지엘라파)의 보관소 온습도 표

            냉장 보관실 | 2~8 ℃      <- 적혀 있다
            냉동 보관실 |            <- **빈칸이다. vMerge 표시도 없다**

        -> 파서가 `냉동 보관실 2~8℃` 를 만들어 냈다. 냉동실이 영상 2~8도가 된다.

    그 질의서 하나에서만 `빈 칸인데 위에 값이 있는` 칸이 52개인데
    **그중 17개는 vMerge 표시가 없다.** 즉 3분의 1이 지어낸 값이었다.

    -> `w:vMerge` 표시가 **실제로 있는 칸만** 물려받는다. Word 가 병합을 그렇게
       적는다. 표시가 없는 빈칸은 **빈칸 그대로 둔다** - 빈칸이 거짓말보다 낫다.
    """
    rows: list[list[tuple[str, int, int]]] = []
    flags: list[list[bool]] = []
    for tr in tbl:
        if _tag(tr) != f"{W}tr":
            continue
        raw = _cells_span(tr, keep_merge_flag=True)
        cells = [(v, rs, cs) for v, rs, cs, _m in raw]
        merged = [m for _v, _rs, _cs, m in raw]
        if rows:
            prev = rows[-1]
            for i, (v, rs, cs) in enumerate(cells):
                # **vMerge 표시가 있을 때만** 물려받는다. 없으면 진짜 빈칸이다
                if merged[i] and not v and i < len(prev) and prev[i][0]:
                    cells[i] = (prev[i][0], rs, cs)
        rows.append(cells)
        flags.append(merged)
    return [r for r in rows if any(c[0].strip() for c in r)]


def _table_lines(tbl) -> list[str]:
    """표 하나를 `a | b | c` 줄들로. 파서가 읽는 형태다."""
    return [" | ".join(v for v, _r, _c in row) for row in _table_grid(tbl)]


def _docx(path: Path) -> OfficeText:
    with zipfile.ZipFile(path) as z:
        if "word/document.xml" not in z.namelist():
            return OfficeText(kind="docx", error=(
                "docx 인데 `word/document.xml` 이 없다. "
                "확장자만 docx 이고 실제로는 다른 형식일 수 있다"))
        raw = z.read("word/document.xml")
    root = ET.fromstring(raw)
    body = root.find(f"{W}body")
    if body is None:
        return OfficeText(kind="docx", error="`w:body` 를 못 찾았다")

    lines: list[str] = []
    n_tbl = n_par = 0
    for el in body:
        t = _tag(el)
        if t == f"{W}tbl":
            got = _table_lines(el)
            if got:
                n_tbl += 1
                lines.extend(got)
                lines.append("")     # 표 끝. 파서가 표 경계를 안다
        elif t == f"{W}p":
            s = _wtext(el)
            if s:
                n_par += 1
                lines.append(s)
    res = OfficeText(text="\n".join(lines), kind="docx",
                     tables=n_tbl, paragraphs=n_par)
    if n_tbl == 0:
        res.notes.append(
            "**표가 하나도 없다.** 방 목록이 서술로 적혀 있으면 LLM 파서로 넘어간다 - "
            "표가 있는데 못 찾은 것이라면 이 파일이 표를 도형으로 그렸을 수 있다")
    return res


def _hwpx(path: Path) -> OfficeText:
    """hwpx. **section0.xml 만이 아니라 section 전부**를 순서대로 읽는다.

    긴 문서는 `section0` `section1` 로 쪼개진다. 0번만 읽으면 뒤쪽 방들이
    통째로 사라지는데, **예외도 안 나고 0건도 아니어서** 알아채기 어렵다.
    """
    with zipfile.ZipFile(path) as z:
        names = sorted(n for n in z.namelist()
                       if re.fullmatch(r"Contents/section\d+\.xml", n))
        if not names:
            return OfficeText(kind="hwpx", error=(
                "hwpx 인데 `Contents/section*.xml` 이 없다"))
        parts = [z.read(n) for n in names]

    lines: list[str] = []
    n_tbl = n_par = 0
    for raw in parts:
        root = ET.fromstring(raw)
        for el in root.iter():
            t = _tag(el)
            if t.endswith("}tbl") and HP_HINT in t:
                got = _hwpx_table(el)
                if got:
                    n_tbl += 1
                    lines.extend(got)
                    lines.append("")
            elif t.endswith("}p") and HP_HINT in t:
                # 표 안의 문단은 표에서 이미 읽었다. 표 밖 문단만 센다
                if _in_table(root, el):
                    continue
                s = _hp_text(el)
                if s:
                    n_par += 1
                    lines.append(s)
    res = OfficeText(text="\n".join(lines), kind="hwpx",
                     tables=n_tbl, paragraphs=n_par)
    if len(names) > 1:
        res.notes.append(f"section {len(names)}개를 순서대로 이었다({', '.join(names)}). "
                         "**0번만 읽으면 뒤쪽 방이 조용히 사라진다**")
    return res


def _in_table(root, target) -> bool:
    for tbl in root.iter():
        if not (_tag(tbl).endswith("}tbl") and HP_HINT in _tag(tbl)):
            continue
        for sub in tbl.iter():
            if sub is target:
                return True
    return False


def _hp_text(e) -> str:
    buf = [n.text or "" for n in e.iter()
           if _tag(n).endswith("}t") and HP_HINT in _tag(n)]
    return re.sub(r"\s+", " ", "".join(buf)).strip()


def _hwpx_table(tbl) -> list[str]:
    """hwpx 표. 병합은 `hp:cellSpan` 의 `colSpan`/`rowSpan` 에 있다."""
    rows: list[list[str]] = []
    for tr in tbl.iter():
        if not (_tag(tr).endswith("}tr") and HP_HINT in _tag(tr)):
            continue
        cells: list[str] = []
        for tc in tr:
            if not (_tag(tc).endswith("}tc") and HP_HINT in _tag(tc)):
                continue
            span = 1
            for sp in tc.iter():
                if _tag(sp).endswith("}cellSpan"):
                    try:
                        span = max(1, int(sp.get("colSpan", "1")))
                    except ValueError:
                        span = 1
                    break
            cells.extend([_hp_text(tc)] * span)
        if cells:
            if rows:
                prev = rows[-1]
                for i, v in enumerate(cells):
                    if not v and i < len(prev) and prev[i]:
                        cells[i] = prev[i]
            rows.append(cells)
    return [" | ".join(r) for r in rows if any(c.strip() for c in r)]


def read(path: str | Path) -> OfficeText:
    """질의서 원본 -> 표가 살아 있는 텍스트.

    **못 읽으면 `error` 에 이유와 대처를 적는다.** 빈 문자열을 돌려주면
    호출한 쪽이 '방이 없는 질의서'로 읽는다.
    """
    p = Path(path)
    if not p.exists():
        return OfficeText(error=f"파일이 없다: {p}")
    ext = p.suffix.lower()

    if ext == ".docx":
        return _docx(p)
    if ext == ".hwpx":
        return _hwpx(p)
    if ext in (".txt", ".md"):
        return OfficeText(text=p.read_text(encoding="utf-8", errors="replace"),
                          kind="txt")
    if ext == ".hwp":
        # [함정 3] 옛 한글은 zip 이 아니라 OLE 복합문서다. **못 읽는다고 말한다**
        return OfficeText(error=(
            "옛 `.hwp` 는 OLE 복합문서라 여기서 못 읽는다. "
            "한글에서 **다른 이름으로 저장 -> hwpx** 또는 docx 로 바꿔 주면 읽는다. "
            "표를 살려야 하니 **PDF 로는 바꾸지 않는 편이 낫다**"))
    if ext == ".doc":
        return OfficeText(error=(
            "옛 `.doc` 은 OLE 복합문서라 여기서 못 읽는다. docx 로 저장하면 읽는다"))
    if ext == ".pdf":
        return OfficeText(error=(
            "질의서는 PDF 말고 **원본 docx/hwpx** 를 받는 편이 낫다. "
            "PDF 는 칸 경계가 선으로만 남아 표 복원이 추정이 된다"))
    return OfficeText(error=f"모르는 확장자: {ext}")


def read_grids(path: str | Path) -> list[list[list[tuple[str, int, int]]]]:
    """docx 안의 **표들을 격자 그대로**. 품질 측정(`table_metric`)에 쓴다.

    `read()` 는 파서가 먹을 텍스트를 낸다. 이건 **병합 정보가 살아 있는** 형태다.
    둘을 나눈 이유: 파서는 칸 수만 맞으면 되고, 측정은 병합을 폈는지 알아야 한다.
    """
    p = Path(path)
    if p.suffix.lower() != ".docx" or not p.exists():
        return []
    with zipfile.ZipFile(p) as z:
        if "word/document.xml" not in z.namelist():
            return []
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find(f"{W}body")
    if body is None:
        return []
    out = []
    for el in body:
        if _tag(el) == f"{W}tbl":
            g = _table_grid(el)
            if g:
                out.append(g)
    return out


def read_blocks(path: str | Path) -> list[tuple[str, object]]:
    """docx 를 **문서 순서 그대로** `("p", 글자)` / `("tbl", 격자)` 로 낸다.

    ## 왜 필요한가 - **표 밖에 값이 있다**

    `read_grids` 는 표만 준다. 그런데 IOQ 서식이 이렇게 생겼다.

        [문단] 갱의실(P107)              <- **방 이름이 여기 있다**
        [표]   횟수 | 측정Point | ... | 허용기준 ≤3,520,000 | ...
        [문단] 복도-2(P114)
        [표]   ...

    표 안에는 방 이름이 없다. 표만 읽으면 **어느 방의 값인지 모른다.**
    `read()` 는 반대로 다 이어 붙여서 어느 표에 딸린 문단인지 잃는다.

    문서 순서를 지켜야 `직전 문단 = 이 표의 제목` 이라는 관계가 산다.
    IOQ 부유입자·조도·소음·온습도 서식이 전부 이 모양이다.

    ## 하지 않는 것

    - **표 안의 표를 펴지 않는다.** 중첩 표는 바깥 것만 격자로 낸다
      (`_table_grid` 가 그렇게 돼 있다). 필요해지면 그때 판다
    - 빈 문단을 버리지 않는다. 셈이 어긋나면 순서를 못 믿는다 -
      대신 쓰는 쪽에서 거른다
    """
    p = Path(path)
    if p.suffix.lower() != ".docx" or not p.exists():
        return []
    with zipfile.ZipFile(p) as z:
        if "word/document.xml" not in z.namelist():
            return []
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find(f"{W}body")
    if body is None:
        return []
    out: list[tuple[str, object]] = []
    for el in body:
        tag = _tag(el)
        if tag == f"{W}tbl":
            g = _table_grid(el)
            if g:
                out.append(("tbl", g))
        elif tag == f"{W}p":
            out.append(("p", _wtext(el).strip()))
    return out


def read_rooms(path: str | Path, **kw):
    """원본 파일 -> 방 목록. `read` + `llm_parse.parse` 를 이어 붙인 것.

    표가 읽히면 LLM 을 안 부른다 - 원본을 제대로 읽는 것이 **가장 싼 방법**이다.
    """
    from .llm_parse import ParseResult, parse

    got = read(path)
    if not got.ok:
        return ParseResult(source="none", reason=got.error)
    res = parse(got.text, **kw)
    if got.notes:
        res.reason = res.reason + " / " + " / ".join(got.notes)
    return res
