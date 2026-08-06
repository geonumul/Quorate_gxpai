"""COR-001 - **복도 유효너비가 법정 하한에 못 미친다** (major). 신규 (2026-08-01).

## 왜 지금 만드나 - 우리가 복도를 그리면서 법정 하한이 코드에 없었다

`gxpai/generate/csp.py` 는 복도를 2,400mm 로 그린다. 근거는 **도면 주기 한 줄**
(`1116 주통로 2,400`)뿐이다. 2,400 >= 1,500 이라 결과는 통과지만, 복도를 접거나
좁은 연결복도를 만들 때 하한 아래로 떨어지면 **아무도 못 잡는다.**
법규 활용감사(`90_임시작업/0728분석_2026-07-29/out/법규_활용감사.md` §5-1)가
"저장소 전체에서 인용 0건"으로 짚은 항목이다.

## 조문 (법제처 XML 원문을 직접 읽었다)

`10_법규/03_소방_건축/법령_건축물의피난방화구조등의기준에관한규칙.xml`
(국토교통부령 제1531호, 시행 2025-10-31)

    제15조의2(복도의 너비 및 설치기준)
      ①영 제48조의 규정에 의하여 건축물에 설치하는 복도의 유효너비는
        다음 표와 같이 하여야 한다

        구분                                 | 양옆에 거실이 있는 복도 | 기타의 복도
        유치원ㆍ초등학교 중학교ㆍ고등학교     | 2.4미터 이상            | 1.8미터 이상
        공동주택ㆍ오피스텔                   | 1.8미터 이상            | 1.2미터 이상
        당해 층 거실의 바닥면적              | 1.5미터 이상            | 1.2미터 이상
        합계가 200제곱미터 이상인 경우        | (의료시설의 복도 1.8미터 이상) |

**표의 넷째 줄이 앞 세 줄에 해당하지 않는 모든 용도의 포괄 규정이다.**

## 공장에 걸리는가 - 위임 조문을 타고 올라가 확인했다

`10_법규/03_소방_건축/법령_건축법시행령.xml` (대통령령, 시행 2026-07-28)

    제48조(계단ㆍ복도 및 출입구의 설치)
      ① 법 제49조제2항 본문에 따라 **연면적 200제곱미터를 초과하는 건축물**에
         설치하는 계단 및 복도는 국토교통부령으로 정하는 기준에 적합해야 한다.

**용도 제한이 없다. 규모(연면적)만 본다.** 같은 영의 이웃 조문과 대조하면 차이가 뚜렷하다.

    제50조(거실반자의 설치) ... **공장**, 창고시설, 위험물저장 및 처리시설,
      동물 및 식물 관련 시설, 자원순환 관련 시설 또는 묘지 관련시설 **외의 용도**로
      쓰는 건축물 거실의 반자는 ...            <- 공장을 **명시적으로 뺐다**
    제51조(거실의 채광 등) ① ... **단독주택 및 공동주택의 거실, 교육연구시설 중 학교의
      교실, 의료시설의 병실 및 숙박시설의 객실**에는 ...   <- 용도를 **열거**했다

그래서 반자높이 2.1m 와 채광ㆍ환기 창문은 **규칙으로 만들지 않는 것이 정답**이고,
복도 너비는 **만드는 것이 정답**이다. 위임 조문의 문장이 갈랐다.

## 재는 방법과 그 한계 - 여기가 이 규칙의 전부다

조문의 `유효너비`는 **마감면 사이의 실제 통과 폭**이다. 우리가 가진 폴리곤은 둘 중 하나다.

    생성 쪽(`generate/dxf_writer.RoomShape`)  **벽 중심선**이다. 명시돼 있다
    추출 쪽(`room.boundary`)                  `geometry/boundaries._contour` 가 만든
                                              **성긴 외곽**이다. 그 함수가 스스로
                                              *"정밀 폴리곤이 목표가 아니다 ...
                                              오목한 방은 형태가 다소 뭉개진다"* 라고 적었다

**뭉개진 폴리곤으로 폭을 재면 안 된다.** 면적과 인접만 믿으라고 만든 물건이다.
그래서 이 규칙은 폴리곤의 **출처(`boundary_method`)** 와 **중심선/마감면 여부**를
프로파일이 밝혀야만 판정한다. 안 밝히면 **판정하지 않는다**(`blocked`).
0건을 내고 통과처럼 보이게 두지 않는다. [[silent-failure-patterns]]

중심선 폴리곤이면 벽 두께를 통째로 한 번 뺀다(양쪽 절반씩). 벽 두께를 모르면
**낙관적인 값을 그대로 쓰게 되므로** 역시 판정하지 않는다.

## 하지 않는 것

- **양옆에 거실이 있는지 판정하지 않는다.** '양옆'은 기하 사실인데 우리에겐
  복도의 어느 쪽인지가 없다. 모르면 **느슨한 쪽(1.2m)** 으로 판정한다.
  프로파일이 `rooms_both_sides: true` 를 주면 1.5m 로 올린다
- **기둥ㆍ소화전ㆍ장비가 복도를 잠식하는 것은 못 본다.** 폴리곤에 없다.
  실제 유효너비는 우리 값보다 좁을 수 있다 -> 우리 판정은 **낙관적인 쪽**이다
- **학교ㆍ공동주택ㆍ오피스텔ㆍ의료시설에는 쓰면 안 된다.** 표의 다른 줄이 적용된다.
  그래서 `other_use_row` 를 명시적으로 켜야만 돈다
"""
from __future__ import annotations

import math

# 복도로 볼 이름
CORRIDOR_WORDS = ("복도", "통로", "CORRIDOR", "PASSAGE", "AISLE")
# 표 넷째 줄의 적용 문턱: 당해 층 거실의 바닥면적 합계
HABITABLE_AREA_M2 = 200.0
# 표 넷째 줄의 유효너비(미터)
BOTH_SIDES_M = 1.5
OTHER_M = 1.2
# 폴리곤을 믿어도 되는 출처. `floodfill` 은 **일부러 뺐다** - `_contour` 가 뭉갠다
TRUSTED_METHODS = ("polyline", "xref", "generated")


def _poly(room):
    """폴리곤 좌표열. 추출 쪽은 `boundary`, 생성 쪽은 `polygon` 이라 부른다."""
    p = getattr(room, "boundary", None)
    if not p:
        p = getattr(room, "polygon", None)
    if not p:
        return None
    out = []
    for pt in p:
        try:
            out.append((float(pt[0]), float(pt[1])))
        except (TypeError, ValueError, IndexError):
            return None            # 좌표가 아니면 **버린다**. 고쳐 읽지 않는다
    return out if len(out) >= 3 else None


def _seg_dist(p, a, b) -> float:
    """점 p 에서 선분 ab 까지의 거리."""
    ax, ay = a
    bx, by = b
    vx, vy = bx - ax, by - ay
    L2 = vx * vx + vy * vy
    if L2 <= 0:
        return math.dist(p, a)
    t = ((p[0] - ax) * vx + (p[1] - ay) * vy) / L2
    t = max(0.0, min(1.0, t))
    return math.dist(p, (ax + t * vx, ay + t * vy))


def min_width_mm(poly) -> float | None:
    """폴리곤의 **가장 좁은 목**. 꼭짓점에서 그 꼭짓점을 안 물고 있는 변까지의 최단거리.

    왜 이 방법인가. 볼록껍질의 최소폭(rotating calipers)을 쓰면 ㄱ자 복도에서
    **껍질이 오목한 부분을 메워** 실제보다 넓게 나온다 - 위반을 놓친다.
    꼭짓점-변 거리는 직각 폴리곤에서 목의 폭을 그대로 준다
    (직사각 a x b -> min(a, b), ㄱ자 폭 w -> w).

    한계: 예각 노치가 있으면 실제보다 좁게 나온다. 그래서 이 규칙은
    **믿을 수 있는 출처의 폴리곤에만** 이 함수를 쓴다.
    """
    n = len(poly)
    if n < 4:
        return None
    best = math.inf
    for i, p in enumerate(poly):
        for j in range(n):
            if j == i or (j + 1) % n == i:
                continue           # 이 꼭짓점을 물고 있는 변은 거리가 0 이다
            d = _seg_dist(p, poly[j], poly[(j + 1) % n])
            if d < best:
                best = d
    return None if best is math.inf or best <= 0 else best


def _blocked(rule_id: str, why: str, **extra) -> dict:
    """**판정 못 함**. 빈 목록을 돌려주면 산출물에서 통과와 구별되지 않는다."""
    d = {"rule": rule_id, "severity": "blocked", "판정": "못 함", "이유": why,
         "message": f"복도 유효너비 판정 못 함: {why}"}
    d.update(extra)
    return d


def evaluate(rooms, cfg: dict) -> list[dict]:
    """층별로 거실 면적을 더해 적용 여부를 정하고, 복도마다 유효너비를 잰다."""
    from .egr_001 import NOT_HABITABLE, _has

    cfg = cfg or {}
    out: list[dict] = []

    # ── 적용 대상 게이트 ①: 표의 어느 줄인가.
    #   앞 세 줄(학교ㆍ공동주택ㆍ오피스텔)과 의료시설은 수치가 다르다.
    #   **켜 두지 않으면 판정하지 않는다.** 기본값을 코드가 갖지 않는다.
    if cfg.get("other_use_row") is not True:
        return [_blocked("COR-001",
                         "이 건축물이 표 넷째 줄(유치원ㆍ학교ㆍ공동주택ㆍ오피스텔이 "
                         "아닌 용도) 대상인지 프로파일이 밝히지 않았다. "
                         "`other_use_row` 를 켜야 판정한다. **통과한 것이 아니다**")]

    words = tuple(cfg.get("corridor_words") or CORRIDOR_WORDS)
    excl = tuple(cfg.get("exclude_words") or NOT_HABITABLE)
    both = cfg.get("rooms_both_sides")
    limit_m = (float(cfg.get("min_width_both_sides_m", BOTH_SIDES_M)) if both is True
               else float(cfg.get("min_width_other_m", OTHER_M)))
    trusted = tuple(cfg.get("trusted_boundary_methods") or TRUSTED_METHODS)
    default_method = cfg.get("boundary_method_default")
    centerline = cfg.get("polygon_is_centerline")
    wall_mm = cfg.get("wall_thickness_mm")
    area_gate = float(cfg.get("habitable_area_m2", HABITABLE_AREA_M2))

    # ── 층별 거실 바닥면적 합계 (표 넷째 줄의 적용 문턱)
    by_floor: dict[str, dict] = {}
    no_floor = 0
    for r in rooms:
        fl = getattr(r, "floor", None)
        if not fl:
            no_floor += 1
            continue
        d = by_floor.setdefault(str(fl).strip().upper(),
                                {"area": 0.0, "no_area": 0, "corridors": []})
        name = getattr(r, "name", "")
        if _has(name, words):
            d["corridors"].append(r)
            continue               # 복도는 거실이 아니다
        if _has(name, excl):
            continue
        a = getattr(r, "area_m2", None)
        if a is None:
            d["no_area"] += 1
        else:
            d["area"] += float(a)

    if not by_floor:
        return [_blocked("COR-001",
                         f"층을 아는 방이 하나도 없다(방 {no_floor}개). "
                         "적용 문턱이 **당해 층** 거실 바닥면적 합계라 "
                         "층을 모르면 대상 여부부터 못 정한다. **통과한 것이 아니다**")]

    for fl, d in sorted(by_floor.items()):
        if not d["corridors"]:
            continue               # 이 층엔 복도로 볼 방이 없다. 조문 대상이 아니다
        if d["no_area"]:
            out.append(_blocked(
                "COR-001",
                f"{fl} 거실 {d['no_area']}개의 면적을 모른다. "
                f"거실 바닥면적 합계 {area_gate:g}㎡ 문턱을 넘는지 판정할 수 없다",
                floor=fl))
            continue
        if d["area"] < area_gate:
            # 표 넷째 줄이 안 걸린다. 앞 세 줄 용도도 아니므로 **유효너비 요건이 없다**
            continue

        for r in d["corridors"]:
            out.extend(_one(r, fl, limit_m, both, trusted, default_method,
                            centerline, wall_mm, d["area"], area_gate))

    if no_floor:
        out.append({
            "rule": "COR-001", "severity": "info",
            "message": (f"층을 모르는 방 {no_floor}개는 세지 않았다. "
                        "거실 면적 합계가 실제보다 작게 나온다 - "
                        "문턱을 넘는데도 안 넘은 것으로 볼 수 있다"),
            "이유": "층 미상",
        })
    return out


def _one(room, floor, limit_m, both, trusted, default_method,
         centerline, wall_mm, floor_area, area_gate) -> list[dict]:
    """복도 한 개."""
    no = getattr(room, "room_no", None) or ""
    name = getattr(room, "name", "") or ""
    method = getattr(room, "boundary_method", None) or default_method

    if not method:
        return [_blocked("COR-001",
                         f"{no}({name}) 폴리곤의 출처(`boundary_method`)를 모른다. "
                         "출처를 모르는 폴리곤으로 폭을 재지 않는다", floor=floor)]
    if str(method) not in trusted:
        return [_blocked("COR-001",
                         f"{no}({name}) 폴리곤이 `{method}` 출처다. 폭 측정에 쓸 수 없다. "
                         "`geometry/boundaries._contour` 는 외곽 픽셀을 각도순으로 "
                         "성기게 뽑고 200점으로 줄인다 - 스스로 '오목한 방은 형태가 "
                         "다소 뭉개진다'고 적어 뒀다. **면적과 인접에만** 쓰라는 물건이다",
                         floor=floor)]
    if centerline is None:
        return [_blocked("COR-001",
                         f"{no}({name}) 폴리곤이 **벽 중심선인지 마감면인지** 모른다. "
                         "조문의 `유효너비`는 마감면 기준이라 중심선이면 벽 두께만큼 "
                         "낙관적이다. `polygon_is_centerline` 을 밝혀야 판정한다",
                         floor=floor)]
    if centerline and wall_mm is None:
        return [_blocked("COR-001",
                         f"{no}({name}) 폴리곤이 벽 중심선인데 벽 두께를 모른다. "
                         "빼지 않으면 **벽 두께만큼 넓게** 나와 위반을 놓친다",
                         floor=floor)]

    poly = _poly(room)
    if poly is None:
        return [_blocked("COR-001", f"{no}({name}) 폴리곤이 없다", floor=floor)]
    raw = min_width_mm(poly)
    if raw is None:
        return [_blocked("COR-001",
                         f"{no}({name}) 폴리곤에서 폭을 못 구했다(점 {len(poly)}개)",
                         floor=floor)]

    eff = raw - float(wall_mm) if centerline else raw
    limit_mm = float(limit_m) * 1000.0
    if eff >= limit_mm:
        return []

    return [{
        "rule": "COR-001",
        "severity": "major",
        "rooms": [no] if no else [],
        "floor": floor,
        "message": (f"복도 유효너비 미달: {no}({name}) 의 가장 좁은 곳이 "
                    f"{eff:,.0f}mm 인데 법정 하한은 {limit_m}m 다"),
        "clause": ("건축물의 피난ㆍ방화구조 등의 기준에 관한 규칙 제15조의2제1항 "
                   "(국토교통부령 제1531호, 시행 2025-10-31) - "
                   "당해 층 거실의 바닥면적 합계가 200제곱미터 이상인 경우 "
                   "양옆에 거실이 있는 복도 1.5미터 이상, 기타의 복도 1.2미터 이상"),
        "evidence": {
            "room": no, "name": name, "floor": floor,
            "유효너비_mm": round(eff, 1), "폴리곤_최소폭_mm": round(raw, 1),
            "벽두께_mm": wall_mm if centerline else None,
            "기준_m": limit_m,
            "양옆에_거실": both,
            "그층_거실면적_합계_m2": round(floor_area, 1),
            "적용문턱_m2": area_gate,
            "위임조문": ("건축법 시행령 제48조제1항 - '연면적 200제곱미터를 초과하는 "
                     "건축물에 설치하는 계단 및 복도는 국토교통부령으로 정하는 기준에 "
                     "적합해야 한다'. **용도 제한이 없다** - 같은 영 제50조(반자높이)가 "
                     "공장을 명시적으로 빼고 제51조제1항(채광ㆍ환기)이 용도를 열거하는 "
                     "것과 대조된다. 그래서 공장에 걸린다"),
            "재는_방법": ("폴리곤 꼭짓점에서 인접하지 않은 변까지의 최단거리 중 최솟값. "
                      "중심선 폴리곤이면 벽 두께를 한 번 뺐다(양쪽 절반씩)"),
            "판단": ("보류. 기둥ㆍ소화전ㆍ장비가 복도를 잠식하는 것은 못 본다 - "
                   "실제 유효너비는 이 값보다 좁을 수 있다. "
                   + ("'양옆에 거실'인지 확정하지 못해 **느슨한 쪽(1.2m)** 으로 "
                      "판정했다. 양옆이 거실이면 기준은 1.5m 다"
                      if both is not True else
                      "프로파일이 '양옆에 거실'이라고 밝혀 1.5m 를 적용했다")),
        },
    }]


def run(cur, run_id, facility_id, rule) -> list[dict]:
    """DB 어댑터. **폴리곤과 그 출처를 같이 읽는다** - 출처 없이는 판정하지 않는다."""
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    cur.execute(
        """SELECT room_no, name, floor, area_m2, boundary, boundary_method
             FROM room WHERE run_id=%s""",
        (run_id,),
    )

    class _R:                      # 가벼운 행 뷰. `_model.RoomView` 는 폴리곤을 안 싣는다
        __slots__ = ("room_no", "name", "floor", "area_m2",
                     "boundary", "boundary_method")

    rooms = []
    for a, b, c, d, e, f in cur.fetchall():
        r = _R()
        r.room_no, r.name, r.floor, r.area_m2 = a, b, c, d
        r.boundary, r.boundary_method = e, f
        rooms.append(r)
    return evaluate(rooms, cfg)
