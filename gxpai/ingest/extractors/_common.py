# -*- coding: utf-8 -*-
"""추출기 공통 헬퍼 (평면도, 차압도가 함께 쓰는 로직)."""
from __future__ import annotations

import math
import re


def merge_multiline_names(names, max_dy, max_dx):
    """여러 줄로 쪼개진 방 이름을 하나로 병합 (S-3: 평면도, 차압도 공통 적용).

    names: (x, y, text) 리스트. 바로 아래(dy<=max_dy, dx<=max_dx) 텍스트를 이어붙인다.
    """
    items = sorted(names, key=lambda n: -n[1])  # 위 → 아래
    used = [False] * len(items)
    out = []
    for i, (x, y, t) in enumerate(items):
        if used[i]:
            continue
        parts, cy = [t], y
        used[i] = True
        for j in range(i + 1, len(items)):
            if used[j]:
                continue
            x2, y2, t2 = items[j]
            if 0 < cy - y2 <= max_dy and abs(x2 - x) <= max_dx:
                parts.append(t2)
                used[j] = True
                cy = y2
        out.append((x, y, " ".join(parts)))
    return out


def match_name_to_anchor(nx, ny, names, max_dist, above_max=None, above_penalty=0.0,
                         side: str = "above"):
    """번호 앵커(nx, ny)에 가장 가까운 이름 텍스트를 고른다.

    이름이 번호의 어느 쪽에 붙는지는 **사무소마다 다르다.** 그 쪽에 오는 후보에
    가산점을 준다(반대쪽에는 벌점).

    side: 'above' 이면 이름이 번호 위, 'below' 면 아래. 프로파일 `name_side` 가 정한다.

    ★기준 시설의 진짜 방 라벨 레이어(TXT)는 **이름을 번호 아래**에 쓴다(600mm).
      그런데 우리는 'above' 로 가정하고 아래쪽 이름에 벌점 1500 을 물렸다. 그 바람에

          4602 가 자기 이름(코팅액 조제1실, 600mm 아래 -> 벌점 후 2100)을 버리고
          위에 있는 **남의 이름**(코팅액 조제2실, 1281mm -> 벌점 0)을 가져갔다.

      이름이 틀리면 그 방의 압력 유형, 에어락, 복도 판정이 전부 틀어진다.
      우리 규칙 상당수가 이름을 본다.

    return: (best_index, name) 또는 (None, None)
    """
    best_i, best_score = None, None
    for i, (x, y, t) in enumerate(names):
        d = math.hypot(x - nx, y - ny)
        if d > max_dist:
            continue
        penalty = 0.0
        if above_max is not None:
            dy = (y - ny) if side == "above" else (ny - y)
            penalty = 0.0 if 0 < dy < above_max else above_penalty
        score = d + penalty
        if best_score is None or score < best_score:
            best_i, best_score = i, score
    if best_i is None:
        return None, None
    return best_i, names[best_i][2]


def load_sheet_titles(doc, attrib_tag):
    """타이틀블록 INSERT의 ATTRIB(도면명) → (x, 도면명) 리스트."""
    sheets = []
    for e in doc.modelspace():
        if e.dxftype() == "INSERT" and e.attribs:
            # 표제란 값도 보이지 않는 공백을 없앤다. 한글 문서에서 복사해 넣은
            # 공사명·연면적에 `\xa0` 가 딸려 오는 것을 정독에서 봤다
            from gxpai.ingest.dxftext import normalize_text
            d = {a.dxf.tag: normalize_text(a.dxf.text) for a in e.attribs}
            title = d.get(attrib_tag)
            if title:
                sheets.append((e.dxf.insert.x, title.strip()))
    sheets.sort()
    return sheets


def sheet_of(x, sheets):
    """x좌표에서 가장 가까운 타이틀블록의 도면명."""
    if not sheets:
        return None
    return min(sheets, key=lambda s: abs(s[0] - x))[1]


def floor_from_number(no, mapping, floor_index=0):
    """방번호에서 층 글자 하나를 뽑아 층 라벨로 바꾼다 (프로파일 mapping 사용).

    floor_index: 층을 나타내는 글자의 위치. 기본 0(첫 자리).
      기준 시설은 `3301` -> '3'(첫 자리)이 층이다.
      내용고형제 C 는 `S2I014` -> **두 번째** 글자 '2' 가 층이다(S 는 동 표기).
      시설마다 다르므로 프로파일 `floor_char_index` 로 정한다.
    """
    if not no or floor_index >= len(no):
        return None
    return mapping.get(no[floor_index])


def has_hangul(t):
    return bool(re.search(r"[가-힣]", t))


# ── 방 이름에 붙은 부기(annotation) ──────────────────────────────
#
# 평면도(TXT 레이어)의 방 이름이 이렇게 돼 있다:
#     '(N)타정4실 (예비실) (4.5m)'      <- (4.5m) 은 천장고
#     '일반복도 (증축) (3.0m)'          <- (증축) 은 도면 단계 표기
#     '계단실2(기존) 3.0m'              <- 괄호 없이 붙기도 한다
#
# 차압도는 부기 없이 '(N)타정4실' 이라고만 적는다. 그래서 두 도면 이름을 그냥 비교하면
# LBL-001(이름 불일치)이 **103건 폭발한다.** 전부 거짓 위반이다.
#
# 주의: (남), (여), (예비실), (1) 은 **진짜 이름의 일부**다. 걷어내면 안 된다.
#   '샤워실(남)A' 와 '샤워실(여)A' 는 다른 방이다.

# 천장고: '(4.5m)', '(약 2.7m)', '약 2.1M' 등. **'약'(대략)과 여는 괄호까지** 떼야
#   '청정복도 (Grade C /ISO 8) (약 2.7m)' 에서 '(약' 찌꺼기가 안 남는다.
_CEIL = re.compile(r"\s*[（(]?\s*약?\s*(\d+(?:\.\d+)?)\s*[mM]\s*[）)]?\s*$")
_PHASE = re.compile(r"\s*[（(]\s*(기존|증축)\s*[）)]\s*")
_TRAIL = re.compile(r"[\s\-]+$")


def split_ceiling_height(name: str | None) -> tuple[str | None, float | None]:
    """방 이름에서 천장고를 떼어낸다. ('타정실 (4.5m)') -> ('타정실', 4.5)

    도면이 천장고를 알려준다. 환기 횟수(ACH) = 급기 풍량 / (면적 x 천장고) 에 쓴다.
    HVAC-001 이 "천장고가 없어서 판정 불가"였는데, 도면이 이미 갖고 있었다.

    ⚠천장고라는 것은 **추정이다.** 발주처 확인이 필요하다.
    """
    if not name:
        return name, None

    def clean(s: str) -> str | None:
        # 뒤에 남는 '-' 나 공백을 떼어낸다. '계단실4(기존) -' 처럼 적힌 방이 있다.
        return _TRAIL.sub("", s).strip() or None

    m = _CEIL.search(name)
    if not m:
        return clean(name), None
    try:
        h = float(m.group(1))
    except ValueError:
        return clean(name), None
    # 상식 범위를 벗어나면 천장고가 아니다. 방 번호나 다른 수치일 수 있다.
    if not (1.5 <= h <= 12.0):
        return clean(name), None
    return clean(name[:m.start()]), h


def strip_phase(name: str | None) -> str | None:
    """'(기존)', '(증축)' 을 떼어낸다. 도면 단계 표기지 방 이름이 아니다.

    ⚠이름 비교(LBL-001)에서만 떼어낸다. **DB 에는 남긴다** -
      기존동과 증축동이 같은 방번호를 쓰고 있어서(3102, 3104) 구분에 필요하다.
    """
    if not name:
        return name
    return _PHASE.sub(" ", name).strip() or None
