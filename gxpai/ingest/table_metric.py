"""**표를 얼마나 잘 읽었나를 숫자로.** GriTS. 신규 (2026-07-31).

근거: Smock, Pesala, Abraham, *GriTS: Grid table similarity metric for table
structure recognition*, arXiv 2203.12555 (Microsoft, 2022).

## 왜 필요한가 - 지금은 "통과/실패"뿐이다

`tests/test_office.py` 는 "이 문자열이 결과에 있나"로 본다. 통과 아니면 실패다.
그래서 **얼마나 틀렸는지를 못 말한다.** 파서를 고쳤을 때 나아졌는지 나빠졌는지도
모른다. 질의서 34건을 받으면 더 심해진다 - 32건 통과가 좋은 건지 나쁜 건지 모른다.

## TEDS 가 아니라 GriTS 를 골랐다

2차 정독노트에 "TEDS 를 붙이자"고 적었는데 **바꾼다.**

    TEDS   HTML 태그 트리의 편집거리.   우리는 HTML 을 안 만든다
    GriTS  **행렬 대 행렬 유사도.**      우리 `_table_lines` 가 내는 것이 곧 행렬이다

그리고 논문이 짚은 실패 방식이 **우리가 실제로 밟은 것과 같다.**

> 예측 셀을 절대 위치로 비교하면, 셀 분할이 한 번만 틀려도 뒤따르는 셀이
> 전부 한 칸씩 밀려 **부당하게 큰 벌점**을 받는다

`gridSpan` 을 안 펴면 "그 줄만 칸이 밀려 등급 자리에 비고가 온다" - 같은 이야기다.
GriTS 는 2차원 순서를 지키면서 **가장 비슷한 부분구조**를 맞춰 이 문제를 피한다.

## 무엇을 재나

논문은 셋을 정의한다. 우리는 앞의 둘만 쓴다.

    GriTS-Top   칸 배치(몇 행 몇 열을 차지하나). **OCR 과 무관**하고 모든 방식에 적용된다
    GriTS-Con   칸 글자 내용
    GriTS-Loc   칸의 문서 내 절대좌표. **우리는 안 쓴다** - docx 에는 좌표가 없다

`Top` 이 우리 핵심이다. 병합을 폈나 못 폈나가 그대로 점수에 나온다.

## 근사다. 그리고 근사라고 말한다

2D-LCS 는 NP-hard 다. 논문은 다항시간 **휴리스틱**을 쓰고 상·하한을 같이 낸다
("실무에서 둘 차이가 거의 없다"). 우리도 같게 한다.

    행 먼저 맞추고 열을 맞춘 값
    열 먼저 맞추고 행을 맞춘 값

**둘 중 큰 쪽이 하한, 작은 쪽이 상한이 아니다** - 둘 다 하한이다(맞춤을 하나 골랐으니
최적보다 크지 않다). 그래서 **큰 쪽을 점수로 쓰고 두 값을 같이 낸다.**
벌어지면 그만큼 못 믿는다는 뜻이라 그것도 정보다.

## 하지 않는 것

- **점수 하나로 합격/불합격을 정하지 않는다.** 어느 칸이 틀렸는지 같이 낸다.
  0.97 이 좋은지는 무엇이 틀렸는지를 봐야 안다
- 행렬을 정규화하지 않는다. 공백을 지우거나 대소문자를 맞추면 **진짜 차이가 지워진다**
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Cell:
    """격자 한 칸이 **어느 셀에 속하는지**. 병합이면 여러 칸이 같은 셀을 가리킨다.

    논문의 표기를 그대로 쓴다. 격자칸 (i,j) 에 대해 그 칸을 차지한 셀의
    시작점을 **상대 좌표**로 적고 크기를 함께 적는다. 절대 위치를 안 쓰는 것이
    핵심이다 - 앞에서 한 칸 밀려도 뒤가 통째로 틀리지 않는다.
    """
    dr: int          # 셀 시작 행 - 이 격자칸의 행
    dc: int          # 셀 시작 열 - 이 격자칸의 열
    rowspan: int
    colspan: int
    text: str = ""


@dataclass
class GritsResult:
    top: float = 0.0            # 칸 배치 점수
    con: float = 0.0            # 칸 내용 점수
    top_bounds: tuple = (0.0, 0.0)   # (행먼저, 열먼저). 벌어지면 덜 믿는다
    shape_true: tuple = (0, 0)
    shape_pred: tuple = (0, 0)
    mismatches: list = field(default_factory=list)   # 어디가 틀렸나
    note: str = ""


def from_rows(rows: list[list[str]]) -> list[list[Cell]]:
    """`a | b | c` 로 읽은 줄들 -> 격자 행렬.

    **줄마다 칸 수가 다를 수 있다.** 짧은 줄은 빈 칸으로 채운다 - 버리면
    그 줄이 통째로 사라져 점수가 좋아 보인다.
    """
    if not rows:
        return []
    w = max(len(r) for r in rows)
    out = []
    for r in rows:
        padded = list(r) + [""] * (w - len(r))
        out.append([Cell(0, 0, 1, 1, c) for c in padded])
    return out


def from_office_grid(grid: list[list[tuple]]) -> list[list[Cell]]:
    """`office.read_grids()` 가 낸 격자 -> 측정용 행렬.

    `office` 는 가로 병합을 **이미 펴서** `(값, 1, colspan)` 을 그 수만큼 반복한다.
    측정하려면 반복된 칸들이 **한 셀**임을 알아야 하므로 상대 좌표를 되살린다.
    """
    out = []
    for row in grid:
        cells, j = [], 0
        while j < len(row):
            text, rs, cs = row[j]
            cs = max(1, cs)
            for b in range(min(cs, len(row) - j)):
                cells.append(Cell(0, -b, rs, cs, text))
            j += cs
        out.append(cells)
    if not out:
        return []
    w = max(len(r) for r in out)
    for r in out:
        r.extend(Cell(0, 0, 1, 1, "") for _ in range(w - len(r)))
    return out


def spans_to_grid(rows: list[list[tuple]]) -> list[list[Cell]]:
    """`(글자, rowspan, colspan)` 목록 -> 격자 행렬. **병합을 펴서 채운다.**

    정답을 손으로 적을 때 쓴다. 병합 셀은 차지하는 격자칸마다 같은 셀을
    가리키되 상대 좌표가 달라진다 - 그것이 `Top` 이 보는 신호다.
    """
    grid: dict = {}
    for i, row in enumerate(rows):
        j = 0
        for item in row:
            text, rs, cs = (item if len(item) == 3 else (item[0], 1, 1))
            while (i, j) in grid:
                j += 1
            for a in range(rs):
                for b in range(cs):
                    grid[(i + a, j + b)] = Cell(-a, -b, rs, cs, text)
            j += cs
    if not grid:
        return []
    h = max(i for i, _ in grid) + 1
    w = max(j for _, j in grid) + 1
    return [[grid.get((i, j), Cell(0, 0, 1, 1, "")) for j in range(w)]
            for i in range(h)]


def _iou_span(a: Cell, b: Cell) -> float:
    """두 격자칸이 **같은 모양의 셀에 속하나.** 논문은 IoU 를 쓴다.

    셀을 (dr, dc) 에서 시작해 rowspan x colspan 인 상자로 보고 겹침을 잰다.
    상대 좌표라서 표 어디에 있든 같은 점수가 나온다(논문 속성 5).
    """
    r1, c1 = a.dr, a.dc
    r2, c2 = b.dr, b.dc
    ir = max(0, min(r1 + a.rowspan, r2 + b.rowspan) - max(r1, r2))
    ic = max(0, min(c1 + a.colspan, c2 + b.colspan) - max(c1, c2))
    inter = ir * ic
    union = a.rowspan * a.colspan + b.rowspan * b.colspan - inter
    return inter / union if union else 0.0


def _lcs_sim(x: str, y: str) -> float:
    """글자 유사도. 정규화 최장공통부분수열. **정확 일치만 보면 너무 가혹하다.**"""
    if not x and not y:
        return 1.0
    if not x or not y:
        return 0.0
    if x == y:
        return 1.0
    m, n = len(x), len(y)
    prev = [0] * (n + 1)
    for i in range(1, m + 1):
        cur = [0] * (n + 1)
        for j in range(1, n + 1):
            cur[j] = (prev[j - 1] + 1 if x[i - 1] == y[j - 1]
                      else max(prev[j], cur[j - 1]))
        prev = cur
    return 2.0 * prev[n] / (m + n)


def _align(a: list, b: list, cost) -> float:
    """두 열(sequence)을 순서를 지키며 맞춘 최대 점수. 표준 LCS DP."""
    m, n = len(a), len(b)
    prev = [0.0] * (n + 1)
    for i in range(1, m + 1):
        cur = [0.0] * (n + 1)
        for j in range(1, n + 1):
            cur[j] = max(prev[j], cur[j - 1], prev[j - 1] + cost(a[i - 1], b[j - 1]))
        prev = cur
    return prev[n]


def _mss(A: list[list[Cell]], B: list[list[Cell]], f, row_first: bool) -> float:
    """2D-MSS 근사. **행을 먼저 맞추고 그 안에서 열을 맞춘다**(또는 반대).

    진짜 2D-LCS 는 NP-hard 다. 두 단계로 나눈 이 방식은 **최적보다 크지 않다** -
    맞춤을 하나 골라 버렸기 때문이다. 그래서 어느 쪽으로 계산하든 하한이다.
    """
    if not A or not B:
        return 0.0
    if not row_first:
        A = [list(c) for c in zip(*A, strict=True)]
        B = [list(c) for c in zip(*B, strict=True)]
    return _align(A, B, lambda ra, rb: _align(ra, rb, f))


def _grits(A, B, f) -> tuple[float, tuple]:
    """논문 식 (6). F-score 꼴이라 크기가 다른 표도 비교된다."""
    size = len(A) * (len(A[0]) if A else 0) + len(B) * (len(B[0]) if B else 0)
    if not size:
        return (1.0 if not A and not B else 0.0), (0.0, 0.0)
    lo = _mss(A, B, f, row_first=True)
    hi = _mss(A, B, f, row_first=False)
    best = max(lo, hi)
    return 2.0 * best / size, (round(2.0 * lo / size, 4), round(2.0 * hi / size, 4))


def grits(truth: list[list[Cell]], pred: list[list[Cell]]) -> GritsResult:
    """정답 격자 대 예측 격자. **어디가 틀렸는지도 같이 낸다.**"""
    res = GritsResult(
        shape_true=(len(truth), len(truth[0]) if truth else 0),
        shape_pred=(len(pred), len(pred[0]) if pred else 0))
    res.top, res.top_bounds = _grits(truth, pred, _iou_span)
    res.con, _ = _grits(truth, pred, lambda a, b: _lcs_sim(a.text, b.text))

    # **점수만 내면 무엇을 고쳐야 할지 모른다.** 같은 자리끼리 대 보고 다른 칸을 적는다.
    #   크기가 다르면 겹치는 데까지만 본다 - 이건 진단용이지 점수가 아니다
    for i in range(min(len(truth), len(pred))):
        for j in range(min(len(truth[i]), len(pred[i]))):
            t, p = truth[i][j], pred[i][j]
            if t.text != p.text or (t.rowspan, t.colspan) != (p.rowspan, p.colspan):
                res.mismatches.append(
                    {"행": i, "열": j, "정답": t.text, "읽은 것": p.text,
                     "정답 병합": f"{t.rowspan}x{t.colspan}",
                     "읽은 병합": f"{p.rowspan}x{p.colspan}"})
    if res.shape_true != res.shape_pred:
        res.note = (f"**표 크기가 다르다** 정답 {res.shape_true} 대 "
                    f"읽은 것 {res.shape_pred}. 병합을 못 폈거나 줄을 놓쳤다")
    lo, hi = res.top_bounds
    if abs(lo - hi) > 0.02:
        res.note += (f" / 근사 두 방향이 {abs(lo - hi):.3f} 벌어졌다"
                     "(행먼저 {lo}, 열먼저 {hi}) - **그만큼 덜 믿는다**")
    return res
