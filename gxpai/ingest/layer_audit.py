# -*- coding: utf-8 -*-
"""레이어를 잘못 고르지 않았는지 검사한다. 신규 (2026-07-14).

## 왜 만들었나

우리는 기준 시설의 방 라벨을 **임시 레이어에서 읽고 있었다.**

    프로파일:  room_layers: [TEX, TMP_TXT, "11"]

    TXT       방번호 111 + 방이름 173.   <- 진짜 방 라벨 레이어
    TMP_TXT   방번호  94 + 이름 101.     TMP = temporary. 도면 수정 중 남은 임시본.
    TEX       '기존', 'A-402'.            도면 참조 표기. 방 라벨이 아니다.
    11        '0.4/0.75kW 2P', '80M'.    모터 사양. 방 라벨이 아니다.

**아무 신호도 없었다.** 예외도 안 나고 0건도 아니었다. 방이 94개 나왔으니 그럴듯했다.
그 임시 레이어에는 낡은 번호가 남아 있어서, 실제로 4507 인 방을 4504 로 읽었다.
그걸 보고 "도면에 방번호 중복이 있다"고 발주처에 물으려 했다.

대가:
    - 방 17개(기계실, 계단실, 휴게실)를 통째로 놓쳤다
    - 좌표가 없으니 경계도 못 구한다 -> 문 그래프에서 빠진다 -> ADJ 규칙이 검사조차 못 한다
    - 없는 도면 결함을 발주처에 물을 뻔했다

## 이 모듈이 하는 일

도면의 **모든 레이어**를 훑어 방번호꼴 텍스트를 센다. 그리고 묻는다.

    "우리가 고른 레이어보다 방번호가 더 많은 레이어가 있는가?"
    "우리가 고른 레이어 이름이 임시 레이어처럼 보이는가?"

둘 중 하나라도 걸리면 **크게 경고한다.** 조용히 넘어가지 않는다.
"""
from __future__ import annotations

import re

from .blockwalk import walk
from .dxftext import normalize_dxf_text

# 임시, 작업용, 낡은 레이어로 보이는 이름. 방 라벨을 여기서 읽으면 안 된다.
SUSPECT_PREFIXES = ("TMP", "TEMP", "OLD", "BAK", "BACKUP", "COPY", "_OLD",
                    "임시", "작업", "구", "삭제", "DELETE", "DEL", "TEST")


def looks_temporary(layer: str) -> bool:
    """레이어 이름이 임시 레이어처럼 보이는가."""
    up = layer.upper().replace(" ", "").replace("-", "_")
    return any(up.startswith(p) or f"_{p}" in up for p in SUSPECT_PREFIXES)


def count_room_numbers(doc, room_no_regex: str, bare_no_regex: str | None = None,
                       entity_types=("TEXT", "MTEXT")) -> dict[str, int]:
    """레이어별로 방번호꼴 텍스트가 몇 개인지 센다. 블록 안까지 재귀한다."""
    num = re.compile(room_no_regex)
    bare = re.compile(bare_no_regex) if bare_no_regex else None
    out: dict[str, int] = {}
    for e, _mat, lay in walk(doc):
        if e.dxftype() not in entity_types:
            continue
        t = (normalize_dxf_text(e) or "").strip()
        if not t:
            continue
        if num.match(t) or (bare is not None and bare.match(t)):
            out[lay] = out.get(lay, 0) + 1
    return out


def audit(doc, profile: dict) -> list[str]:
    """방 라벨 레이어를 잘못 골랐을 만한 정황을 찾아 경고 문장으로 돌려준다.

    비어 있으면 정상이다.
    """
    fp = profile.get("floorplan") or {}
    chosen = [str(x) for x in (fp.get("room_layers") or [])]
    if not chosen:
        return []

    counts = count_room_numbers(
        doc,
        fp.get("room_no_regex") or r"^\(?\d{4}(?:-\d+)?\)?$",
        fp.get("bare_no_regex"),
        tuple(profile.get("label_entity_types") or ("TEXT", "MTEXT")),
    )
    if not counts:
        return []

    warn: list[str] = []
    ours = sum(counts.get(l, 0) for l in chosen)

    # 1) 우리가 고른 레이어보다 방번호가 더 많은 레이어가 있는가.
    #    있으면 우리가 엉뚱한 레이어를 읽고 있을 가능성이 크다.
    for lay, n in sorted(counts.items(), key=lambda x: -x[1]):
        if lay in chosen:
            continue
        if n > ours:
            warn.append(
                f"레이어 '{lay}' 에 방번호가 {n}개 있다. 우리가 고른 레이어"
                f"({', '.join(chosen)})에는 {ours}개뿐이다. "
                f"**레이어를 잘못 고른 것이 아닌지 확인하라.** "
                f"기준 시설에서 실제로 이 실수를 했다(임시 레이어를 읽어 방 17개를 놓쳤다)")
            break

    # 2) 우리가 고른 레이어가 임시 레이어처럼 보이는가.
    #
    #    ★이름만 보고 단정하면 안 된다. 사무소마다 다르다. 실제로 정반대 사례가 있다.
    #
    #      기준 시설(내용고형제):  TMP_TXT 는 **낡은 임시본**이었다. TXT 가 진짜.
    #      주사제필러:            TMP_TXT 가 **진짜 방 라벨**이었다.
    #                             (번호↔이름 거리 310mm. TEX 는 2,051mm 로 시트 제목이었다)
    #
    #    그래서 **경고만 하고 막지 않는다.** 사람이 내용을 보고 판단해야 한다.
    for lay in chosen:
        if looks_temporary(lay) and counts.get(lay, 0) > 0:
            warn.append(
                f"레이어 '{lay}' 는 **이름이 임시 레이어처럼 보인다**(TMP, OLD, BAK ...). "
                f"낡은 라벨이 들어 있을 수 있으니 **내용을 확인하라**. "
                f"다만 이름만으로 단정하면 안 된다 - 기준 시설에서는 TMP_TXT 가 낡은 임시본이었지만, "
                f"주사제 도면에서는 TMP_TXT 가 오히려 진짜 방 라벨이었다. "
                f"판단 기준은 이름이 아니라 **방번호와 이름이 붙어 있는 거리**다")

    # 2b) **거리로 판별한다.** 이름은 거짓말하지만 거리는 안 한다.
    #     진짜 방 라벨은 번호와 이름이 붙어 있다(수백 mm).
    #     시트 제목이나 주석 레이어는 멀다(수천 mm).
    rx = fp.get("room_no_regex") or r"^\(?\d{4}(?:-\d+)?\)?$"
    et = tuple(profile.get("label_entity_types") or ("TEXT", "MTEXT"))
    far = []
    for lay in chosen:
        if counts.get(lay, 0) < 5:
            continue
        d = label_distance(doc, lay, rx, et)
        if d is not None and d > 1500:
            far.append((lay, d))
    for lay, d in far:
        warn.append(
            f"레이어 '{lay}' 는 방번호와 이름이 **{d:,.0f}mm 나 떨어져 있다.** "
            f"진짜 방 라벨은 보통 수백 mm 다. 시트 제목이나 주석 레이어일 수 있다 "
            f"(주사제 도면의 TEX 가 2,051mm 였고 '지상1층 평면도' 같은 시트 제목이었다)")

    # 3) 고른 레이어가 **아무것도 안 주는가.** 오타이거나 이 도면에 없는 레이어다.
    #
    #    방번호 개수만 보면 안 된다. 이름만 담는 레이어(RoomName)는 방번호가 0인 게 정상이다.
    #    실제로 참고도면에서 거짓 경고를 냈다. 거짓 경고를 내면 아무도 안 본다.
    #    -> 방번호도 없고 **이름도 없는** 레이어만 죽은 것으로 본다.
    labels = _count_labels(doc, tuple(profile.get("label_entity_types")
                                      or ("TEXT", "MTEXT")))
    dead = [l for l in chosen if counts.get(l, 0) == 0 and labels.get(l, 0) == 0]
    if dead:
        warn.append(
            f"레이어 {dead} 에는 방번호도 이름도 없다. 오타이거나 이 도면에 없는 레이어다")

    return warn


def label_distance(doc, layer: str, room_no_regex: str,
                   entity_types=("TEXT", "MTEXT")) -> float | None:
    """그 레이어에서 **방번호와 가장 가까운 이름 사이 거리**의 중앙값(mm).

    이게 **진짜 방 라벨 레이어를 가리는 유일하게 믿을 만한 신호**다.
    레이어 이름은 거짓말한다(TMP 가 진짜인 도면도 있다). 거리는 거짓말하지 않는다.

    진짜 방 라벨은 번호와 이름이 **붙어 있다**(수백 mm).
    시트 제목이나 주석 레이어는 멀다(수천 mm).

    실측:
        주사제필러  x-plan$0$TMP_TXT   310mm   <- 진짜 (계단실4, 물류사무실 ...)
                   TEX              2,051mm   <- 시트 제목 (지상1층 평면도, 방화구획 ...)

    None 이면 잴 수 없다(번호나 이름이 없다).
    """
    import math

    from .dxftext import text_position

    num_re = re.compile(room_no_regex)
    nums: list[tuple[float, float]] = []
    names: list[tuple[float, float]] = []
    for e, mat, lay in walk(doc):
        if lay != layer or e.dxftype() not in entity_types:
            continue
        t = (normalize_dxf_text(e) or "").strip()
        if not t:
            continue
        pos = text_position(e)
        if mat is not None:
            q = mat.transform((pos.x, pos.y, 0.0))
            xy = (q.x, q.y)
        else:
            xy = (pos.x, pos.y)
        if num_re.match(t):
            nums.append(xy)
        elif re.search(r"[가-힣A-Za-z]", t):
            names.append(xy)

    if not nums or not names:
        return None
    ds = []
    for x, y in nums[:200]:                  # 200개면 중앙값이 안정된다
        ds.append(min(math.hypot(nx - x, ny - y) for nx, ny in names))
    ds.sort()
    return ds[len(ds) // 2]


def _count_labels(doc, entity_types) -> dict[str, int]:
    """레이어별로 **이름꼴** 텍스트(한글이나 영문이 든 것)를 센다."""
    out: dict[str, int] = {}
    for e, _mat, lay in walk(doc):
        if e.dxftype() not in entity_types:
            continue
        t = (normalize_dxf_text(e) or "").strip()
        if t and re.search(r"[가-힣A-Za-z]", t):
            out[lay] = out.get(lay, 0) + 1
    return out
