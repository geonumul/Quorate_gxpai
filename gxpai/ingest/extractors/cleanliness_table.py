# -*- coding: utf-8 -*-
"""청정도 분류표 추출기 - 등급과 자사 환기 기준을 도면에서 읽는다. 신규 (2026-07-24).

## 대표님 말씀이 도면으로 확인됐다

1차 미팅에서 이렇게 말씀하셨다.

    "방마다 (등급을) 하지는 않고 **구역**으로 해요.
     'a부터 b까지는 그레이드 B' 이렇게 해 주면 AI가 알아서 하는 거지."

주사제 도면(`M2-01~12 청정도.dxf`)에서 그 실체를 찾았다.
등급이 **방이 아니라 AHU 구역 단위**로 붙어 있다.

    AHU-102 샘플링 구역 (Grade D)
    AHU-105 무균 시험실 구역 (Grade B)
    AHU-201 의료기기 무균 충전 구역 (Grade B)
    AHU-203 의약품 조제 및 충전 구역 (Grade C)
    AHU-204 의약품 제조 준비 / 칭량 구역 (Grade D)

## ★자사 환기 기준서도 같은 표에 있었다

HVAC-001 이 "자사 기준서가 없어 판정 불가"라며 **발주처 요청 목록에 올려 뒀는데**,
설계사가 도면에 적어 놨다.

    Grade B  ->  24시간 가동, 40회/hr 이상
    Grade C  ->  30회/hr 이상
    Grade D  ->  20회/hr 이상
    그 밖    ->  6, 10회/hr 이상 / 방폭구역 20 ACH / ERV 3ACH

천장고에 이어 **두 번째**다. 요청하기 전에 도면부터 뒤져야 한다.

## grades.py 와 무엇이 다른가

    grades.py           방 라벨 옆의 `(D)` `(B)` 를 읽어 **방 하나**에 붙인다
    cleanliness_table   청정도 분류표를 읽어 **구역 하나**에 붙인다

둘은 겹치지 않는다. 오히려 서로를 검산한다. 방에 `(C)` 가 붙었는데 그 방이 속한
AHU 구역이 Grade D 면 둘 중 하나가 틀린 것이고, 그건 우리가 알려야 할 일이다.

## 무엇을 내놓나

    cleanliness_zone   AHU 번호 -> 등급, 구역 이름, 좌표
    ach_standard       등급 -> 최소 환기 횟수(회/hr)

둘 다 **판정에 바로 쓰지 않는다.** 프로파일 초안으로 내놓고 사람이 확인한다.
표를 잘못 읽으면 등급이 통째로 틀어지고, 그 위에 선 규칙이 전부 거짓이 된다.
"""
from __future__ import annotations

import re

from ...ingest.blockwalk import walk, world_point
from ..dxftext import normalize_dxf_text, text_position
from .base import BaseExtractor, Record

# 'AHU-102 샘플링 구역 (Grade D)' 꼴
_ZONE = re.compile(
    r"(?P<ahu>[A-Z]{2,5}[-\s]?\d{2,4})\s*(?P<name>[^()]{0,40}?)\s*"
    r"[（(]\s*Grade\s*(?P<grade>[A-D])\s*[）)]",
    re.I)

# '(Grade C, Grade D) 20,30회/hr 이상' / '30회/hr 이상' / '20 ACH'
_ACH_PAIR = re.compile(
    r"[（(]\s*Grade\s*([A-D])\s*,\s*Grade\s*([A-D])\s*[）)][^\d]{0,6}"
    r"(\d{1,3})\s*,\s*(\d{1,3})\s*회",
    re.I)
_ACH_ONE = re.compile(r"(\d{1,3})\s*(?:회/h|회/hr|ACH)", re.I)
_GRADE_ONE = re.compile(r"Grade\s*([A-D])", re.I)


class CleanlinessTableExtractor(BaseExtractor):
    """청정도 분류표에서 구역별 등급과 자사 ACH 기준을 읽는다."""

    kind = "cleanliness"

    def extract(self, doc, profile) -> list[Record]:
        cfg = (profile.get("cleanliness") or {})
        layers = {str(l) for l in (cfg.get("table_layers") or ["0"])}
        entity_types = tuple(profile.get("label_entity_types") or ("TEXT", "MTEXT"))

        texts: list[tuple[float, float, str]] = []
        for e, mat, lay in walk(doc):
            if e.dxftype() not in entity_types:
                continue
            if layers and lay not in layers:
                continue
            t = (normalize_dxf_text(e) or "").strip()
            if not t:
                continue
            x, y = world_point(text_position(e), mat)
            texts.append((x, y, t))

        records: list[Record] = []

        # 1) 구역별 등급
        seen: set[str] = set()
        for x, y, t in texts:
            m = _ZONE.search(t)
            if not m:
                continue
            ahu = re.sub(r"\s+", "", m.group("ahu")).upper()
            if ahu in seen:
                continue
            seen.add(ahu)
            records.append(Record(kind="cleanliness_zone", payload={
                "ahu": ahu,
                "zone_name": (m.group("name") or "").strip() or None,
                "grade": m.group("grade").upper(),
                "x": round(x, 1), "y": round(y, 1),
                "raw": t[:80],
            }))

        # 2) 자사 환기 기준. '(Grade C, Grade D) 20,30회/hr' 는 **짝이 뒤집혀 있을 수 있다.**
        #    실제 도면에 두 표기가 다 나온다:
        #       '(Grade C, Grade D) 20,30회/hr 이상'
        #       '(Grade C, Grade D)-  30, 20회/hr 이상'
        #    앞뒤 순서를 믿으면 C 와 D 가 뒤바뀐다. **더 깨끗한 등급이 큰 값**이라는
        #    물리로 바로잡는다(청정도가 높을수록 환기를 많이 한다).
        ach: dict[str, int] = {}
        for _x, _y, t in texts:
            m = _ACH_PAIR.search(t)
            if m:
                g1, g2, v1, v2 = m.group(1).upper(), m.group(2).upper(), int(m.group(3)), int(m.group(4))
                hi, lo = max(v1, v2), min(v1, v2)
                # 등급 서열: A > B > C > D. 더 깨끗한 쪽에 큰 값을 준다.
                cleaner, dirtier = sorted((g1, g2))          # 'C' < 'D' (문자순 = 청정순)
                ach.setdefault(cleaner, hi)
                ach.setdefault(dirtier, lo)
                continue
            gm = _GRADE_ONE.search(t)
            am = _ACH_ONE.search(t)
            if gm and am:
                ach.setdefault(gm.group(1).upper(), int(am.group(1)))

        if ach:
            records.append(Record(kind="ach_standard", payload={
                "ach_by_grade": ach,
                "출처": "도면 청정도 분류표",
                "판단": ("보류. 발주처 확인 필요 - 설계사가 도면에 적은 값이다. "
                       "자사 기준서와 같은지 확인해야 한다"),
            }))
        return records
