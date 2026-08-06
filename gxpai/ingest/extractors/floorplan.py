# -*- coding: utf-8 -*-
"""평면도 추출기 - 방번호, 이름, 좌표, 층.

로드맵: T1.1.2 (v0.1 extract_rooms 이식)
리스크 반영: R-A1/A2/S-10 (dxftext 경유), S-3 (여러 줄 이름 병합을 평면도에도 적용).
하드코딩 상수는 전부 profile['floorplan'] 에서 읽는다.
"""
from __future__ import annotations

import re

from ..dxftext import iter_label_texts
from ._common import (
    floor_from_number,
    has_hangul,
    load_sheet_titles,
    match_name_to_anchor,
    merge_multiline_names,
    split_ceiling_height,
    sheet_of,
)
from .base import BaseExtractor, Record


def _dedupe_same_xy(numbers, tol_mm):
    """같은 번호가 tol_mm 안에 여러 번 있으면 하나만 남긴다.

    06_의료기기처럼 도면 레이어가 여러 겹 얹혀 같은 라벨이 5중으로 그려진 경우를
    위한 것. **다른 번호는 안 건드린다** - 같은 번호끼리만, 가까울 때만 합친다.
    (다른 자리의 같은 번호 = 사본이거나 번호 재사용이므로 남긴다. 그건 bbox,
     방번호 충돌 로직이 따로 다룬다.)
    """
    import math

    kept: list[tuple[float, float, str]] = []
    for x, y, no in numbers:
        if any(kno == no and math.hypot(kx - x, ky - y) <= tol_mm
               for kx, ky, kno in kept):
            continue
        kept.append((x, y, no))
    return kept


class FloorplanExtractor(BaseExtractor):
    kind = "floorplan"

    def extract(self, doc, profile) -> list[Record]:
        fp = profile["floorplan"]
        floors = profile["floors"]
        entity_types = profile.get("label_entity_types", ["TEXT", "MTEXT"])

        num_re = re.compile(fp["room_no_regex"])
        bare_re = re.compile(fp["bare_no_regex"])
        skip = set(fp.get("skip_names", []))
        max_d = fp["max_match_dist_mm"]
        above_max = fp.get("name_above_max_mm")
        penalty = fp.get("name_above_penalty", 0.0)
        # 이름이 번호의 어느 쪽에 붙는지는 사무소마다 다르다.
        # 기준 시설의 TXT 레이어는 이름을 번호 **아래**에 쓴다.
        name_side = fp.get("name_side", "above")
        merge = fp.get("multiline_merge", {})

        # label_exclude_blocks: 기둥, 치수 블록 안으로 들어가지 않는다.
        #   블록 재귀를 켠 뒤 `SC2(기둥)` 안의 철골 규격이 방 이름으로 빨려 들어왔다.
        _skip = profile.get("label_exclude_blocks")
        texts = list(iter_label_texts(doc, fp["room_layers"], entity_types,
                                      exclude_blocks=_skip))
        # sheet.bbox: 한 파일에 평면도가 여러 벌 들어 있을 때 읽을 영역을 못 박는다.
        # 없으면 전부 통과하므로 기존 시설은 그대로다.
        # 벌을 안 가르고 넣으면 방 개수와 면적이 벌 수만큼 부풀려진다(sheet_split 참고).
        from ..sheet_split import in_bbox
        keep = in_bbox(profile)
        texts = [t for t in texts if keep(t[0], t[1])]
        sheets = load_sheet_titles(doc, fp.get("title_attrib_tag", "도면명"))

        # 이름 후보에서 뺄 것. 기본은 순수 숫자(격자 치수 '3000', '5000').
        #   내용고형제 C 는 방번호가 S 코드(S2I014)라 격자 치수 '3000'(728개)이
        #   방번호 정규식에 안 걸려 **이름 후보로 샜다.** multiline_merge 가 그걸
        #   근처 진짜 이름에 붙여 '완제품보관실-1 5000' 처럼 만들었다.
        #   방번호가 숫자인 시설(기준 시설)에는 애초에 숫자가 numbers 로 빠지니 영향 없다.
        name_exclude = fp.get("name_exclude_regex", r"^\d{2,5}$")
        excl_re = re.compile(name_exclude) if name_exclude else None

        numbers, names = [], []
        for x, y, t, _h in texts:
            m = num_re.match(t)
            if m:
                # 캡처 그룹 없는 정규식(`^\d{4}$`)이면 group(1) 이 IndexError 로 죽는다
                numbers.append((x, y, m.group(1) if m.groups() else t))
            elif bare_re.match(t):
                numbers.append((x, y, t))
            elif t not in skip and not (excl_re and excl_re.match(t)):
                names.append((x, y, t))

        # ★같은 번호가 같은 자리에 겹쳐 그려진 것을 하나로 병합 (opt-in).
        #
        #   06_의료기기필러_A 는 방 라벨이 같은 좌표에 **5중**으로 얹혀 있다
        #   ('2030' 이 (292866,47177) 에 TMP_TXT 로 5번). 도면 레이어가 여러 겹이라
        #   그렇다. 병합 안 하면 방이 5배로 부풀려진다.
        #
        #   **기본 꺼짐.** 기준시설, 주사제는 중복이 0건이라 켤 필요 없다(확인함).
        #   06 처럼 겹쳐 그린 도면에서만 dedupe_same_xy_mm 을 준다.
        ded = fp.get("dedupe_same_xy_mm")
        if ded:
            # 번호뿐 아니라 **이름도** 5중으로 겹쳐 있다('원단 공급 전실' 이 한 자리에
            # 5번). 병합 안 하면 multiline_merge 가 겹친 이름을 이어붙여
            # '원단 공급 전실 원단 공급 전실' 이 된다. 같은 문자열끼리만 합친다.
            numbers = _dedupe_same_xy(numbers, float(ded))
            names = _dedupe_same_xy(names, float(ded))

        # S-3: 여러 줄로 쪼개진 이름 병합 (예: "(Bin/DRUM 포함)" 같은 분리 라벨)
        if merge:
            names = merge_multiline_names(names, merge["max_dy_mm"], merge["max_dx_mm"])

        records: list[Record] = []
        used = set()
        # **이름 귀속은 배타적이지 않다** - 두 방번호가 같은 이름 텍스트를 둘 다 가져갈 수 있다.
        #   그러면 한 방이 **옆방 이름을 훔친다**. 이름이 틀리면 그 방의 압력 유형, 에어락, 복도
        #   판정이 전부 틀어진다(우리 규칙 상당수가 이름을 본다).
        #
        #   [주의]그런데 **기준 평면도에서 재 보니 0건이었다.** 이름 후보가 242개인데 방번호가 96개라
        #     각자 자기 이름을 찾아간다. → **알고리즘을 바꾸지 않는다.**
        #     근거 없이 배타 매칭으로 바꾸면 기준값(111방)만 흔들린다.
        #
        #   대신 **일어나면 알려준다.** 조용히 틀리는 것만은 막는다.
        #   (방번호 충돌 감지기도 이렇게 만들었고, 첫 실행에서 진짜 결함 2건을 잡았다)
        claimed: dict[int, list[str]] = {}
        for nx, ny, no in numbers:
            idx, name = match_name_to_anchor(nx, ny, names, max_d, above_max, penalty,
                                             side=name_side)
            if idx is not None:
                used.add(idx)
                claimed.setdefault(idx, []).append(no)
            # 도면이 방 이름 옆에 천장고를 적어 뒀다: '(N)타정4실 (예비실) (4.5m)'
            # 환기 횟수(ACH) = 급기 풍량 / (면적 x 천장고) 에 쓴다.
            # HVAC-001 이 "천장고가 없어서 판정 불가"였는데 도면이 이미 갖고 있었다.
            name, ceil = split_ceiling_height(name)
            records.append(Record(
                kind="room",
                payload={
                    "room_no": no,
                    "name": name,
                    "ceiling_height_m": ceil,
                    "floor": floor_from_number(no, floors,
                                               fp.get("floor_char_index", 0)),
                    "sheet": sheet_of(nx, sheets),
                    "plan_x": round(nx, 1),
                    "plan_y": round(ny, 1),
                    "source": "floorplan",
                },
            ))

        # 번호 없이 이름만 있는 공간(복도/계단 등)
        for i, (x, y, t) in enumerate(names):
            if i in used or not has_hangul(t):
                continue
            t2, ceil2 = split_ceiling_height(t)
            records.append(Record(
                kind="room",
                payload={
                    "room_no": None, "name": t2, "ceiling_height_m": ceil2, "floor": None,
                    "sheet": sheet_of(x, sheets),
                    "plan_x": round(x, 1), "plan_y": round(y, 1),
                    "source": "floorplan_unnumbered",
                },
            ))

        # 한 이름을 여러 방번호가 가져갔다 = 한 방이 **옆방 이름을 훔쳤다.**
        #   기준 도면에선 0건이지만, 이름이 성긴 도면에서는 일어난다.
        #   조용히 넘어가면 그 방의 압력 유형, 에어락, 복도 판정이 전부 틀어진다.
        for idx, nos in claimed.items():
            if len(nos) > 1:
                records.append(Record(kind="name_conflict", payload={
                    "name": names[idx][2], "room_nos": nos,
                    "x": round(names[idx][0], 1), "y": round(names[idx][1], 1),
                }))
        return records
