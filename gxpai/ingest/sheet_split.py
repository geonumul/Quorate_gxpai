# -*- coding: utf-8 -*-
"""한 파일에 평면도가 여러 벌 그려져 있는지 가려낸다. 신규 (2026-07-24).

## 왜 만들었나

기준 시설(내용고형제)은 도면 한 장이 파일 하나였다. 그래서 이런 게 있는 줄 몰랐다.

주사제 도면 `A-201~204 평면도.dxf` 는 **한 파일에 같은 평면도가 5벌** 있다.
도면 이름부터 `201~204` 다. 시트 넉 장을 한 파일에 담아 놓은 것이다.

    방 1001 의 자리와 **바로 옆에 적힌 이름**
        x=132,037   방풍실 1
        x=197,637   방풍실 1
        x=223,237   방풍실 1
        x=248,837   방풍실 1
        y=+111,600  방풍실 1

번호만 같은 게 아니라 **이웃 이름까지 같다.** 사본이라는 결정적 증거다.
번호가 같은 것만으로는 부족하다 - 기존동, 증축동이 번호를 나눠 쓰는 경우가 실제로 있다.

그대로 넣으면 **방 개수가 5배**가 되고, 방번호 충돌 표가 터지고,
면적 합계와 등급 통계가 전부 5배로 부풀려진다.

## 왜 조용히 지나가나

여기가 무섭다. 예외가 안 난다. 0건도 아니다. 숫자가 **커진다.**
"방이 1,300개 나왔네, 큰 시설인가 보다" 하고 넘어가기 딱 좋다.
임시 레이어 때와 같은 종류의 실패다.

## 어떻게 가리나 (세 번 틀리고 고쳤다. 시행착오를 남긴다)

**1차. 빈 공간(gap)이 30m 넘으면 자른다.** 틀렸다.
실제 벌 간격은 25.6m 였다. 세 벌이 한 덩어리로 뭉쳐 "방 282개짜리 벌 하나"가
나왔다. 숫자가 그럴듯해서 하마터면 넘어갈 뻔했다.

**2차. 간격을 도면에서 읽어 그 절반을 gap 으로 쓴다.** 이것도 틀렸다.
벌들이 여백 없이 **맞붙어 있었다.** 1차원 투영으로 자른다는 발상 자체가 틀렸다.

**3차. 방번호 중복 개수의 최빈값을 벌 수로 본다.** 시험한테 걸렸다.
낱개 라벨이 많은 도면에서 최빈값이 1 로 내려가 **겹침을 통째로 놓쳤다.**
막으려던 바로 그 조용한 실패를 감지기 자신이 저지른 셈이다.

**4차(지금). 여러 방이 공유하는 이동 벡터를 본다.**
사본은 도면을 통째로 복사한 것이라 **수백 개 방이 똑같은 이동 벡터**를 갖는다.
우연한 번호 재사용은 벡터가 제각각이다. 기준 시설에 그런 재사용이 4건 있는데
경고가 안 뜬다. 그게 맞다.

## 레이어를 반드시 제한하라 (네 번째 함정)

처음엔 모든 레이어에서 방번호를 모았다. **치수 문자가 통째로 끌려 들어왔다.**
`^(숫자 3~4자리)$` 는 '1200', '3000' 을 다 잡는데 도면에서 그건 치수다.

들킨 경위: 벌 간격이 25,600mm 인데 평면도 폭이 256,000mm 로 나왔다.
벌이 서로를 10겹으로 덮고 있다는 뜻이라 물리적으로 말이 안 된다.

레이어를 제한하고 다시 재니 숫자가 통째로 달라졌다. **정정한다.**

    레이어 제한 전  79장 중 22장 겹침   <- 치수 문자가 만든 허수
    레이어 제한 후  79장 중  5장 겹침   <- 진짜

    01_내용고형제_A  A-401~406 단면도    4벌
    04_주사제필러    A-201~204 평면도    5벌   <- 방 판정에 실제로 영향
    04_주사제필러    A-401~404 단면도    4벌
    04_주사제필러    M2-01~12 청정도     2벌
    06_의료기기필러_A A-201~206 평면도    6벌   <- 방 판정에 실제로 영향

숫자를 안 따져 봤으면 부풀린 결과를 그대로 보고할 뻔했다.
**겁주는 숫자일수록 더 의심해야 한다.**

## 벌의 경계는 못 그릴 때가 많다

벌들이 격자로 안 놓이거나 벌마다 방 구성이 다르면 경계 상자가 서로 겹친다.
**그러면 상자를 안 내놓는다.** 틀린 상자는 없는 것보다 나쁘다.
겹치지 않게 그렸더라도 **어느 상자에도 안 드는 방**이 있으면 반드시 말한다.
그대로 쓰면 그 방들이 소리 없이 사라진다.

## 무엇을 하지 않나

**자동으로 버리지 않는다.** 어느 벌이 맞는지는 사람이 봐야 한다.
경고하고, 후보를 좌표와 함께 내놓는다. 프로파일에 `sheet.bbox` 를 적으면
그때부터 그 영역만 읽는다.

실제로 04_주사제필러는 사람이 **그림을 그려 보고** 정했다. 좌표만으로는 안 풀렸다.
위쪽 띠(y 129,007~206,191)에 방번호 271종이 거의 한 번씩만 나오는 **완본 한 벌**이
있었다. 아래쪽 띠는 같은 평면이 넉 장 겹쳐 있었다.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .blockwalk import walk, world_point
from .dxftext import normalize_dxf_text, text_position

# 타일 간격을 못 읽었을 때만 쓰는 값(mm). **되도록 도면에서 읽는다.**
# 상수를 믿었다가 25.6m 간격을 놓쳐 세 벌이 한 덩어리가 된 적이 있다.
DEFAULT_GAP_MM = 30_000.0

# 방번호 집합이 이만큼 겹치면 '같은 도면의 사본'으로 본다.
DEFAULT_OVERLAP = 0.6

# 타일 간격으로 인정할 최소 거리(mm). 이보다 가까우면 같은 벌 안의 방들이다.
MIN_TILE_MM = 5_000.0

# 이 개수 미만인 조각은 사본 판정에서 뺀다.
# 방 1개짜리 조각은 기준과 하나만 겹쳐도 '100% 겹침'이 된다. 실제로 그 거짓 신호를 냈다.
MIN_SHEET_ROOMS = 3


@dataclass
class Sheet:
    """한 벌의 평면도."""

    index: int
    bbox: tuple[float, float, float, float]      # minx, miny, maxx, maxy
    room_nos: set[str]

    @property
    def count(self) -> int:
        return len(self.room_nos)


def collect_room_points(doc, room_no_regex: str,
                        entity_types=("TEXT", "MTEXT"),
                        layers=None) -> list[tuple[float, float, str]]:
    """방번호꼴 텍스트의 세계좌표를 모은다. 블록 안까지 재귀한다.

    ## layers 를 반드시 넘겨라

    처음엔 모든 레이어를 훑었다. 그러니 **치수 문자**가 방번호로 끌려 들어왔다.
    `^\\d{3,4}$` 는 '1200', '3000', '2028' 을 다 잡는데 도면에서 그건 치수다.

    들킨 경위: 벌 간격이 25,600mm 인데 평면도 폭이 256,000mm 로 나왔다.
    벌들이 서로를 10겹으로 덮고 있다는 뜻이라 물리적으로 말이 안 된다.
    숫자를 안 따져 봤으면 "22장이 겹쳤다"는 부풀린 결과를 그대로 믿을 뻔했다.

    None 이면 전부 훑는다. 시험이나 탐색용이지 판정용이 아니다.
    """
    keep_layers = {str(l) for l in layers} if layers else None
    rx = re.compile(room_no_regex)
    out: list[tuple[float, float, str]] = []
    for e, mat, lay in walk(doc):
        if e.dxftype() not in entity_types:
            continue
        if keep_layers is not None and lay not in keep_layers:
            continue
        t = (normalize_dxf_text(e) or "").strip()
        if not t:
            continue
        m = rx.match(t)
        if not m:
            continue
        x, y = world_point(text_position(e), mat)
        out.append((x, y, m.group(1) if m.groups() else t))
    return out


def copy_count(pts: list[tuple[float, float, str]]) -> int:
    """평면도가 **몇 벌** 들어 있나. 한 벌이면 1.

    ## 중복 개수의 최빈값을 쓰려다 시험한테 걸렸다

    처음엔 "같은 방번호가 m 곳에 있으면 m 벌"이라 보고 **최빈값**을 썼다.
    낱개 라벨이 많은 도면에서 최빈값이 1 로 내려가 **겹침을 통째로 놓쳤다.**
    막으려던 바로 그 조용한 실패를 감지기 자신이 저지른 셈이다.

    ## 이동 벡터를 본다

    사본은 도면을 통째로 복사한 것이라 **여러 방이 똑같은 이동 벡터를 공유한다.**

        방 2028  (348624, 27146) -> (374224, 27146)   벡터 (25600, 0)
        방 2022  (348624, 31146) -> (374224, 31146)   벡터 (25600, 0)   같다
        ...

    우연한 번호 재사용은 이렇지 않다. 기준 시설에 기존동, 증축동 사이 번호 재사용이
    4건 있는데 이동 벡터가 제각각이다. 그래서 경고가 안 뜬다. 그게 맞다.

    벌 수는 그 벡터에 참여한 방들의 중복 개수 최빈값으로 잡는다.
    """
    import collections

    by_no: dict[str, list[tuple[float, float]]] = collections.defaultdict(list)
    for x, y, no in pts:
        by_no[no].append((x, y))

    dup = {no: locs for no, locs in by_no.items() if 2 <= len(locs) <= 12}
    if not dup:
        return 1

    # 방번호마다 이동 벡터를 모은다. 100mm 로 반올림해 좌표 오차를 흡수한다.
    vec_rooms: dict[tuple[float, float], set[str]] = collections.defaultdict(set)
    for no, locs in dup.items():
        for i, a in enumerate(locs):
            for b in locs[i + 1:]:
                dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
                if max(dx, dy) < MIN_TILE_MM:
                    continue             # 같은 방 안에 두 번 적힌 것이다
                vec_rooms[(round(dx / 100) * 100, round(dy / 100) * 100)].add(no)

    if not vec_rooms:
        return 1
    top_vec, rooms = max(vec_rooms.items(), key=lambda kv: len(kv[1]))

    # 몇 개나 같은 벡터를 공유해야 사본으로 볼 것인가.
    # 너무 낮추면 우연한 번호 재사용에 경고가 뜬다. 5개 또는 방번호의 10% 중 큰 쪽.
    need = max(5, int(len(by_no) * 0.10))
    if len(rooms) < need:
        return 1

    mult = collections.Counter(len(by_no[no]) for no in rooms)
    return mult.most_common(1)[0][0]


def split(doc, room_no_regex: str, entity_types=("TEXT", "MTEXT"),
          layers=None) -> list[Sheet]:
    """도면을 벌 단위로 나눈다. 한 벌뿐이면 길이 1 짜리 목록이 나온다.

    벌들은 통째로 복사, 붙여넣기된 것이라 **평행이동 관계**다. 그러면
    각 방번호의 사본들을 같은 규칙으로 줄 세웠을 때 **k 번째끼리가 같은 벌**이다.
    (y, x) 로 정렬하면 격자 배치에서 그 순서가 일치한다.

    벌마다 방 개수가 다르면(어떤 벌에만 있는 방) 그 방들은 어느 벌에도 못 넣는다.
    억지로 넣지 않고 **뺀다.** 잘못 넣으면 경계 상자가 벌끼리 겹쳐 버리고,
    겹친 상자는 사람이 골라 쓸 수 없어서 아무 쓸모가 없다.
    """
    import collections

    pts = collect_room_points(doc, room_no_regex, entity_types, layers)
    if not pts:
        return []

    m = copy_count(pts)
    if m < 2:
        return [Sheet(index=0,
                      bbox=(min(p[0] for p in pts), min(p[1] for p in pts),
                            max(p[0] for p in pts), max(p[1] for p in pts)),
                      room_nos={p[2] for p in pts})]

    by_no: dict[str, list[tuple[float, float]]] = collections.defaultdict(list)
    for x, y, no in pts:
        by_no[no].append((x, y))

    buckets: list[list[tuple[float, float, str]]] = [[] for _ in range(m)]
    for no, locs in by_no.items():
        if len(locs) != m:
            continue                     # 벌 수와 안 맞는다. 어느 벌인지 알 수 없다
        for k, (x, y) in enumerate(sorted(locs, key=lambda p: (p[1], p[0]))):
            buckets[k].append((x, y, no))

    sheets = [
        Sheet(index=0,
              bbox=(min(p[0] for p in b), min(p[1] for p in b),
                    max(p[0] for p in b), max(p[1] for p in b)),
              room_nos={p[2] for p in b})
        for b in buckets if b
    ]
    # 방이 많은 벌부터. 사람이 고를 때 위쪽을 보면 된다.
    sheets.sort(key=lambda s: -s.count)
    for i, s in enumerate(sheets):
        s.index = i
    return sheets


def overlap(a: Sheet, b: Sheet) -> float:
    """두 벌의 방번호가 얼마나 겹치나. 0(전혀) ~ 1(완전히 같다).

    작은 쪽을 분모로 삼는다. 넉 장짜리 시트에 방 몇 개만 적힌 상세도가 섞여 있을 때
    합집합을 분모로 쓰면 겹침이 0에 가깝게 나와 사본을 놓친다.
    """
    if not a.room_nos or not b.room_nos:
        return 0.0
    inter = len(a.room_nos & b.room_nos)
    return inter / min(len(a.room_nos), len(b.room_nos))


def audit(doc, profile: dict) -> list[str]:
    """한 파일에 평면도가 여러 벌 들어 있으면 경고한다. 비어 있으면 정상이다."""
    fp = profile.get("floorplan") or {}
    rx = fp.get("room_no_regex")
    if not rx:
        return []
    et = tuple(profile.get("label_entity_types") or ("TEXT", "MTEXT"))
    # **방 라벨 레이어로 제한한다.** 안 하면 치수 문자가 방번호로 끌려 온다.
    lay = fp.get("room_layers") or None
    pts = collect_room_points(doc, rx, et, lay)

    # sheet.bbox 를 이미 정해 뒀다면 **그 안만** 본다.
    #
    # 상자를 정한 뒤에도 경고가 계속 뜨면 사람이 경고를 무시하기 시작한다.
    # 그게 이 감사기를 죽이는 길이다. 대신 **상자가 겹침을 정말 없앴는지 검산**한다.
    # 상자를 잘못 잡아 벌이 여전히 두 개면 그건 반드시 말해야 한다.
    box = (profile.get("sheet") or {}).get("bbox")
    if box:
        keep = in_bbox(profile)
        inside = [p for p in pts if keep(p[0], p[1])]
        m = copy_count(inside)
        if m < 2:
            return []
        return [
            f"**`sheet.bbox` 를 정해 뒀는데도 그 안에 평면도가 {m}벌 있다.** "
            f"상자가 벌 경계에 안 맞는다. 방번호 {len({p[2] for p in inside})}종이 "
            f"{len(inside)}번 나온다. 상자를 다시 잡아라"]

    m = copy_count(pts)
    if m < 2:
        return []

    uniq = len({p[2] for p in pts})
    lines = [
        f"이 파일에 평면도가 **{m}벌** 들어 있다. 방번호 {uniq}종이 {len(pts)}번 나온다. "
        f"그대로 넣으면 방 개수와 면적 합계가 {m}배로 부풀려진다. "
        f"예외도 안 나고 0건도 아니라 조용히 지나간다 - "
        f"'방이 많네, 큰 시설인가 보다' 하고 넘어가기 딱 좋다.",
    ]

    # 벌의 경계 상자를 후보로 내놓는다. 다만 **상자가 서로 겹치면 내놓지 않는다.**
    # 겹친 상자는 골라 써도 남의 벌이 딸려 오므로 쓸모가 없다. 없는 것보다 나쁘다.
    sheets = [s for s in split(doc, rx, et, lay) if s.count >= MIN_SHEET_ROOMS]
    if len(sheets) >= 2 and not _boxes_overlap(sheets):
        for s in sheets:
            lines.append(
                f"  벌 {s.index}  방 {s.count}개  "
                f"x {s.bbox[0]:,.0f}~{s.bbox[2]:,.0f}  y {s.bbox[1]:,.0f}~{s.bbox[3]:,.0f}")
        lines.append(
            "  -> 어느 벌을 읽을지 프로파일 `sheet.bbox: [minx, miny, maxx, maxy]` 로 "
            "정하라. **자동으로 고르지 않는다.** 벌마다 용도가 다를 수 있다"
            "(계획, 가구, 청정도). 사람이 그림을 보고 판단해야 한다.")

        # 상자 밖에 남는 방을 반드시 말한다.
        #
        # 벌 수와 중복 개수가 안 맞는 방은 어느 벌인지 알 수 없어 상자에서 빠진다.
        # 그 상자를 그대로 쓰면 그 방들이 **조용히 사라진다.** 임시 레이어 때
        # 방 17개를 놓친 것과 같은 일이 반복된다. 그때는 아무 신호도 없었다.
        covered: set[str] = set()
        for s in sheets:
            covered |= s.room_nos
        outside = {p[2] for p in pts} - covered
        if outside:
            sample = ", ".join(sorted(outside)[:8])
            lines.append(
                f"  **주의. 어느 상자에도 안 드는 방번호가 {len(outside)}종 있다** "
                f"({sample}{' ...' if len(outside) > 8 else ''}). "
                f"벌마다 있고 없고가 달라 어느 벌인지 가릴 수 없었다. "
                f"상자를 그대로 쓰면 이 방들이 **소리 없이 빠진다.** "
                f"좌표를 보고 상자를 넓히든지, 이 방들이 진짜 방인지 확인하라")
    else:
        lines.append(
            "  -> 벌의 경계를 깨끗하게 못 갈랐다. 벌마다 방 구성이 다르거나 "
            "격자로 놓이지 않았다. **좌표를 직접 보고** `sheet.bbox` 를 정하라. "
            "추측한 상자를 내놓지는 않는다 - 틀린 상자는 없는 것보다 나쁘다.")
    return lines


def _boxes_overlap(sheets: list[Sheet]) -> bool:
    """경계 상자가 서로 겹치는가. 겹치면 벌을 제대로 못 가른 것이다."""
    for i, a in enumerate(sheets):
        for b in sheets[i + 1:]:
            if (a.bbox[0] <= b.bbox[2] and b.bbox[0] <= a.bbox[2]
                    and a.bbox[1] <= b.bbox[3] and b.bbox[1] <= a.bbox[3]):
                return True
    return False


def in_bbox(profile: dict):
    """프로파일의 `sheet.bbox` 로 좌표 거르개를 만든다. 없으면 전부 통과시킨다."""
    box = (profile.get("sheet") or {}).get("bbox")
    if not box:
        return lambda x, y: True
    x0, y0, x1, y1 = (float(v) for v in box)
    return lambda x, y: x0 <= x <= x1 and y0 <= y <= y1
