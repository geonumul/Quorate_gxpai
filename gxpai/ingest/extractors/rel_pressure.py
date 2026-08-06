# -*- coding: utf-8 -*-
"""상대차압(실간 차압) 추출기 - 신규 (2026-07-25).

## 절대압력(pressure_value)과 무엇이 다른가

    pressure_value   '25Pa' 처럼 **Pa 접미가 붙은 절대 정압**. 방 안 한 점의 압력
    rel_pressure     **복도를 기준으로 한 실간 차압.** 접미 없이 숫자만

이 둘을 섞으면 안 된다. 주사제 청정도 도면 범례가 대놓고 못박았다.

    "본 도면에서의 차압 설정은 **상대 차압**으로, **복도를 기준**으로 한 차압을 의미한다.
     따라서 복도의 차압 값이 변경될 경우, 전체 차압 값은 변경 되어야 한다."

절대압력 칸(`pressure_pa`)에 상대차압을 넣으면 PRES-003(봉쇄 실패, 절대압력 비교)이
엉뚱한 값으로 판정한다. 그래서 별도 종류(`room_rel_pressure`)로 내놓는다.

## 도면 구조 (실측)

`차압` 레이어에 값이 **짝으로** 있다. 같은 자리에 두 숫자가 1.7m 안에 붙어 있다.

    실간차압(Pa)   153개   5, 10, 12.5, 15, 20
    차압풍량(CMH)  161개   60, 80, 90, 120, 150, 250

짝이라는 것을 **물리로 검산했다.** 두 값의 관계가 오리피스 유량식 Q ∝ √ΔP 와 맞는다.

     5Pa ->  60,  90 CMH
    10Pa ->  80, 120 CMH      120/90 = 1.33,  √(10/5) = 1.41
    15Pa -> 150     CMH       150/120 = 1.25, √(15/10) = 1.22

60/90 과 80/120 두 계열은 문 크기가 두 종류라는 뜻이다.

## 어떻게 가르나

작은 값(<= 임계, 기본 25)이 차압, 큰 값이 차압풍량이다. 값 범위로만 가르면
20Pa 와 20CMH 를 혼동할 수 있으나, 실측상 차압은 <= 20, 풍량은 >= 60 이라 겹치지 않는다.
프로파일에서 임계를 덮어쓸 수 있다.

## 한계 (정직)

- 이 값을 **방에 귀속시키지 않는다.** 차압은 방 한 점이 아니라 **문(경계)** 에 붙는다.
  어느 두 방 사이 차압인지는 문 위치와 대조해야 하고, 그건 경계가 100% 여야 믿을 수 있다.
  지금은 값과 좌표만 뽑아 둔다. 방 귀속은 경계가 안정된 뒤에 한다.
- **판정에 바로 쓰지 않는다.** 발주처 확인 전까지 보류다.
"""
from __future__ import annotations

import re

from ..blockwalk import walk, world_point
from ..dxftext import normalize_dxf_text, text_position
from .base import BaseExtractor, Record

_NUM = re.compile(r"^-?\d+(?:\.\d+)?$")


class RelPressureExtractor(BaseExtractor):
    """실간 차압(Pa)과 차압풍량(CMH)을 좌표와 함께 뽑는다. 방 귀속은 하지 않는다."""

    kind = "rel_pressure"

    def extract(self, doc, profile) -> list[Record]:
        cfg = (profile.get("rel_pressure") or {})
        layers = {str(l) for l in (cfg.get("layers") or ["차압"])}
        entity_types = tuple(profile.get("label_entity_types") or ("TEXT", "MTEXT"))
        # 이 값 이하는 차압(Pa), 초과는 차압풍량(CMH). 실측상 20 과 60 사이가 비어 있다.
        split = float(cfg.get("pa_max", 25))

        vals: list[tuple[float, float, float]] = []
        for e, mat, lay in walk(doc):
            if e.dxftype() not in entity_types or lay not in layers:
                continue
            t = (normalize_dxf_text(e) or "").strip()
            if not _NUM.match(t):
                continue
            try:
                v = float(t)
            except ValueError:
                continue
            x, y = world_point(text_position(e), mat)
            vals.append((v, round(x, 1), round(y, 1)))

        out: list[Record] = []
        for v, x, y in vals:
            if v <= split:
                out.append(Record(kind="room_rel_pressure", payload={
                    "delta_pa": v, "x": x, "y": y,
                    "기준": "복도 기준 상대 차압 (도면 범례)",
                    "판단": "보류. 발주처 확인 필요. 절대압력이 아니다",
                }))
            else:
                out.append(Record(kind="rel_airflow", payload={
                    "airflow_cmh": v, "x": x, "y": y,
                    "판단": "보류. 차압풍량(문 누설량)으로 추정",
                }))
        return out
