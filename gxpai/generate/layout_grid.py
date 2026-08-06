"""질의서 방 목록 -> **격자 배치**. CSP 앞의 첫 배치기. 신규 (2026-07-30).

## 이것은 CSP 가 아니다 - 그걸 먼저 밝힌다

모듈 ②(CAD 엔진)는 OR-Tools 로 제약을 풀어 배치한다. 아직 없다.
그런데 그것 없이도 **질의서 -> 방 목록 -> DXF** 사슬을 끝까지 이어 볼 수 있어야 한다.
사슬이 이어지면 자기검증(`selfcheck.py`)이 무엇을 잡는지 보이고, CSP 가 채워야 할
제약이 드러난다.

그래서 이 모듈은 **구역별로 방을 격자에 늘어놓는다.** 동선도 등급 순서도 고려하지 않는다.
`selfcheck` 가 위반을 잔뜩 낼 것이고, **그것이 이 단계의 정상 결과**다.
위반 목록이 곧 CSP 가 풀어야 할 제약 목록이다.

## 면적을 어떻게 정하나

질의서가 면적을 주지 않는다. 대신 이런 것을 준다.

    인원수 20명       -> 갱의실·탈의실 규모
    장비수량 2EA      -> 작업실 규모
    보관량 50개(110x110) -> 보관실 규모

그래서 **공정별 기본 면적**에 그 수를 곱한다. 기본값은 우리가 정한 것이 아니라
읽은 도면에서 잰 값 범위를 쓴다(관찰기록 참조). 그래도 **추정이다.**
`area_source` 에 무엇으로 정했는지 남긴다.

## 하지 않는 것

- **인접을 설계하지 않는다.** 격자로 붙는 대로 붙는다. 그것이 자기검증에 걸린다.
- 복도를 만들지 않는다. 실제 도면은 복도가 뼈대인데 격자에는 복도가 없다.
  이 한계를 `docs` 에 적고 CSP 로 넘긴다.
- 면적을 확정으로 말하지 않는다. `area_source='estimated'` 다.
"""
from __future__ import annotations

import math

from ..ingest.questionnaire import SpecRoom
from .dxf_writer import RoomShape

# 공정별 기본 면적(㎡). **읽은 도면에서 잰 범위의 아래쪽**을 쓴다.
#   방을 크게 잡으면 도면이 커지고, 작게 잡으면 장비가 안 들어간다.
#   작게 잡아 자기검증이 잡게 두는 쪽을 택했다.
BASE_AREA_M2: dict[str, float] = {
    "탈의": 12.0, "샤워": 8.0, "갱의": 14.0, "세탁": 12.0,
    "칭량": 20.0, "혼합": 24.0, "과립": 30.0, "건조": 24.0,
    "정립": 18.0, "타정": 30.0, "코팅": 30.0, "선별": 18.0,
    "충전": 30.0, "포장": 40.0, "2차포장": 60.0,
    "보관": 30.0, "보관실": 30.0, "세척": 16.0,
    "공정검사": 18.0, "사무": 20.0, "자재": 16.0, "물류": 12.0,
}
DEFAULT_AREA_M2 = 20.0
# 방 하나의 가로:세로 비. 실제 도면의 작업실이 대개 이 정도다
ASPECT = 1.4
# 방 사이 벽 두께(mm). 실측한 청정실 판넬 t50(관찰기록 004)
WALL_MM = 50.0
# 구역(section) 사이 띄우기(mm)
SECTION_GAP_MM = 4000.0


def area_for(room: SpecRoom) -> tuple[float, str]:
    """방 면적(㎡)과 **무엇으로 정했는지**. 확정이 아니라 추정이다."""
    base = None
    for key, v in BASE_AREA_M2.items():
        if key in (room.process or "") or key in room.name:
            base = v
            break
    if base is None:
        base = DEFAULT_AREA_M2
        src = "기본값"
    else:
        src = f"공정({room.process or room.name})"

    a = room.attrs
    if "capacity_persons" in a:
        # 인원 1명당 0.6㎡ 를 더한다. 갱의실은 사람 수가 규모를 정한다
        return base + 0.6 * a["capacity_persons"], src + "+인원수"
    if "equipment_count" in a and a["equipment_count"] > 1:
        return base * a["equipment_count"], src + "+장비수량"
    if "storage_count" in a:
        # 보관 단위 하나당 1.5㎡ (파렛트 1100x1100 + 통로 몫)
        return base + 1.5 * a["storage_count"], src + "+보관량"
    return base, src


def _box(x0: float, y0: float, w: float, h: float) -> list[tuple[float, float]]:
    return [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]


def layout(rooms: list[SpecRoom], band_width_mm: float = 60_000.0,
           include_unneeded: bool = False) -> list[RoomShape]:
    """구역별로 한 띠(band)씩, 그 안에서 좌->우 줄바꿈으로 늘어놓는다.

    `include_unneeded=False` 면 `needed=False` 인 방은 **그리지 않는다**
    (질의서에는 남아 있다. 그리지 않을 뿐이다).
    """
    out: list[RoomShape] = []
    by_sec: dict[str, list[SpecRoom]] = {}
    for r in rooms:
        if not include_unneeded and not r.needed:
            continue
        by_sec.setdefault(r.section or "(구역없음)", []).append(r)

    y = 0.0
    seq = 0
    for sec in by_sec:
        x = 0.0
        row_h = 0.0
        for r in by_sec[sec]:
            a_m2, src = area_for(r)
            # 면적 -> 가로/세로 (mm)
            h = math.sqrt(a_m2 * 1_000_000.0 / ASPECT)
            w = h * ASPECT
            if x > 0 and x + w > band_width_mm:
                x = 0.0
                y += row_h + WALL_MM
                row_h = 0.0
            seq += 1
            shape = RoomShape(
                room_no=f"{seq:03d}",
                name=r.name,
                grade=r.grade,
                polygon=_box(x, y, w, h),
            )
            # 추정 근거를 이름에 섞지 않는다. 별도 속성으로 들고 다닌다
            shape.area_source = src            # type: ignore[attr-defined]
            shape.area_m2_est = round(a_m2, 1)  # type: ignore[attr-defined]
            shape.section = sec                # type: ignore[attr-defined]
            shape.ceiling_h_m = r.attrs.get("ceiling_height_m")  # type: ignore[attr-defined]
            out.append(shape)
            x += w + WALL_MM
            row_h = max(row_h, h)
        y += row_h + SECTION_GAP_MM
    return out
