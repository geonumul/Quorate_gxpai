"""CNT-002 - **직통계단 2개소가 서로 너무 가깝다** (critical). 신규 (2026-08-01).

## 왜 새 규칙인가 - CNT-001 은 개수만 센다

`CNT-001` 은 건축법 시행령 제34조제2항제4호(3층 이상 + 거실 400㎡ -> 2개소)만 본다.
**계단 두 개를 나란히 붙여 놔도 통과한다.** 한쪽에 불이 나면 둘 다 못 쓴다.
그것을 막는 조문이 따로 있고, 그 조문이 우리 규칙에 인용 0건이었다
(`90_임시작업/0728분석_2026-07-29/out/법규_활용감사.md` §5-2).

CNT-001 을 고치지 않고 **새 규칙으로 낸다.** 개수 요건과 이격 요건은 조문이 다르고
(영 제34조제2항 vs 규칙 제8조제2항), 판정 못 하는 사유도 다르다.
한 규칙에 묶으면 "계단 개수는 맞는데 이격은 판정 못 함"을 표현할 수 없다.

## 조문 (법제처 XML 원문을 직접 읽었다)

`10_법규/03_소방_건축/법령_건축물의피난방화구조등의기준에관한규칙.xml`
(국토교통부령 제1531호, 시행 2025-10-31)

    제8조(직통계단의 설치기준)
      ② 영 제34조제2항에 따라 2개소 이상의 직통계단을 설치하는 경우 다음 각 호의
         기준에 적합해야 한다.
        1. 가장 멀리 위치한 직통계단 2개소의 출입구 간의 가장 가까운 직선거리
           (직통계단 간을 연결하는 복도가 건축물의 다른 부분과 방화구획으로 구획된
            경우 출입구 간의 가장 가까운 보행거리를 말한다)는 **건축물 평면의
            최대 대각선 거리의 2분의 1 이상**으로 할 것. 다만, 스프링클러 또는
            그 밖에 이와 비슷한 **자동식 소화설비를 설치한 경우에는 3분의 1 이상**으로 한다.
        2. 각 직통계단 간에는 각각 거실과 연결된 복도 등 통로를 설치할 것

같은 조 제1항도 읽었다 - **영 제34조제1항 단서의 '국토교통부령으로 정하는 공장'은
반도체ㆍ디스플레이 패널ㆍ이차전지 공장**이다. 제약공장은 그 완화 대상이 아니다.

## 공장에 걸리는가

제8조제2항은 **"영 제34조제2항에 따라 2개소 이상의 직통계단을 설치하는 경우"** 로
적용 대상을 잡는다. 즉 CNT-001 이 "2개소 이상 필요"라고 판정한 층이 그대로 대상이다.
CNT-001 이 이미 확인해 뒀다 - 공장은 영 제34조제2항 1~3호(공연장ㆍ주택ㆍ판매ㆍ의료ㆍ
공동주택 등)에 없으므로 **4호(3층 이상 + 거실 400㎡)** 가 적용된다.
용도 목록을 다시 타고 올라갈 필요가 없다. **위임 사슬이 같다.**

## 재는 방법 - 두 값 다 우리에게 없다. 그래서 둘 다 낮춰 잡는다

    조문이 요구하는 값        우리가 가진 것             방향
    -------------------------------------------------------------------
    계단 **출입구** 간 직선거리  계단실 **중심점** 간 거리    상한도 하한도 아니다
    **건축물 평면**의 최대 대각선 방 중심점 bbox 대각선       **하한**(실제보다 작다)

대각선이 하한이므로 문턱(대각선/2)도 실제보다 **작다** -> 위반 판정이 보수적이다. 좋다.
문제는 첫 줄이다. 출입구는 계단실 경계 어딘가에 있어서, 중심점 거리는 실제보다
클 수도 작을 수도 있다. **그래서 확실할 때만 위반이라고 한다.**

    중심점거리 + 계단실A 반경 + 계단실B 반경 < 문턱     -> **확실한 위반**
    중심점거리 < 문턱 인데 반경을 모른다                -> **판정 못 함**(수치는 같이 낸다)
    중심점거리 >= 문턱                                  -> 아무 말 안 함(놓칠 수 있다)

반경은 계단실 폴리곤의 bbox 반대각선에서 온다. 폴리곤 출처가 못 믿을 것이면
(`floodfill` - `_contour` 가 뭉갠다) 프로파일이 준 `stair_extent_mm` 를 쓰고,
그것도 없으면 **판정하지 않는다.** [[silent-failure-patterns]]

## 하지 않는 것

- **스프링클러 유무를 짐작하지 않는다.** 문턱이 1/2 이냐 1/3 이냐를 3할 가까이 바꾼다.
  모르면 엄격한 쪽(1/2)을 고르는 것도 **값을 만드는 것**이다 -> 판정 안 함
- **제2호(각 계단 간 복도 통로)는 판정하지 않는다.** 인접 그래프로 경로는 찾을 수 있으나
  조문이 요구하는 것은 '거실과 연결된 복도 등 통로'이고, 우리 인접은 문 데이터가
  없는 도면에서 벽 인접으로 폴백한다 - 통로인지 벽만 맞댄 것인지 구별이 안 된다
- **방화구획 여부를 안 본다.** 괄호 안의 '보행거리로 갈음' 단서는 방화구획 정보가
  있어야 쓴다. 우리는 직선거리로만 잰다(조문 본문)
"""
from __future__ import annotations

import math

# 문턱 비율. 조문 제1호 본문과 단서
RATIO_PLAIN = 0.5           # 최대 대각선의 2분의 1
RATIO_SPRINKLERED = 1.0 / 3.0   # 자동식 소화설비가 있으면 3분의 1
# 폴리곤을 믿어도 되는 출처. `floodfill` 은 일부러 뺐다(COR-001 과 같은 이유)
TRUSTED_METHODS = ("polyline", "xref", "generated")


def _blocked(why: str, **extra) -> dict:
    d = {"rule": "CNT-002", "severity": "blocked", "판정": "못 함", "이유": why,
         "message": f"직통계단 이격 판정 못 함: {why}"}
    d.update(extra)
    return d


def _half_diag_mm(room, trusted, default_method, fallback_mm) -> float | None:
    """계단실 중심점에서 그 방의 가장 먼 점까지의 **상한**. 모르면 None."""
    poly = getattr(room, "boundary", None) or getattr(room, "polygon", None)
    method = getattr(room, "boundary_method", None) or default_method
    if poly and method and str(method) in trusted:
        xs = [float(p[0]) for p in poly]
        ys = [float(p[1]) for p in poly]
        return math.dist((min(xs), min(ys)), (max(xs), max(ys))) / 2.0
    if fallback_mm:
        return float(fallback_mm) / 2.0
    return None


def evaluate(rooms, cfg: dict) -> list[dict]:
    """층마다 가장 멀리 떨어진 계단 쌍의 거리를 재서 문턱과 대 본다."""
    from .cnt_001 import _floor_kind, _is_stair
    from .egr_001 import NOT_HABITABLE, _has

    cfg = cfg or {}
    sprinklered = cfg.get("auto_extinguishing_system")
    trusted = tuple(cfg.get("trusted_boundary_methods") or TRUSTED_METHODS)
    default_method = cfg.get("boundary_method_default")
    fallback_mm = cfg.get("stair_extent_mm")

    by_floor: dict[str, dict] = {}
    for r in rooms:
        fl = getattr(r, "floor", None)
        if not fl:
            continue
        d = by_floor.setdefault(str(fl).strip().upper(),
                                {"stairs": [], "pts": [], "area": 0.0,
                                 "no_area": 0, "no_xy": 0})
        x, y = getattr(r, "plan_x", None), getattr(r, "plan_y", None)
        if x is not None and y is not None:
            d["pts"].append((float(x), float(y)))
        else:
            d["no_xy"] += 1
        name = getattr(r, "name", "")
        if _is_stair(name):
            if x is not None and y is not None:
                d["stairs"].append(r)
            continue
        if _has(name, NOT_HABITABLE):
            continue
        a = getattr(r, "area_m2", None)
        if a is None:
            d["no_area"] += 1
        else:
            d["area"] += float(a)

    out: list[dict] = []
    for fl, d in sorted(by_floor.items()):
        kind = _floor_kind(fl)
        if kind is None:
            continue               # 피난층ㆍ1ㆍ2층. 영 제34조제2항 4호 대상이 아니다
        label, limit_m2 = kind
        if d["no_area"]:
            continue               # 대상 층인지부터 CNT-001 이 못 정한다. 그쪽이 낸다
        if d["area"] < limit_m2:
            continue               # 2개소 의무가 없다 -> 제8조제2항도 적용되지 않는다
        if len(d["stairs"]) < 2:
            continue               # "2개소 이상을 설치하는 경우"가 아니다. CNT-001 소관

        if sprinklered is None:
            out.append(_blocked(
                f"{label}: 자동식 소화설비(스프링클러) 설치 여부를 모른다. "
                "문턱이 최대 대각선의 **2분의 1** 인지 **3분의 1** 인지가 갈린다. "
                "엄격한 쪽을 고르는 것도 값을 만드는 것이다. **통과한 것이 아니다**",
                floor=fl))
            continue

        xs = [p[0] for p in d["pts"]]
        ys = [p[1] for p in d["pts"]]
        if len(d["pts"]) < 2:
            out.append(_blocked(
                f"{label}: 좌표가 있는 방이 {len(d['pts'])}개뿐이라 "
                "평면의 최대 대각선을 못 구한다", floor=fl))
            continue
        diag = math.dist((min(xs), min(ys)), (max(xs), max(ys)))
        ratio = RATIO_SPRINKLERED if sprinklered else RATIO_PLAIN
        need = diag * ratio
        if d["no_xy"]:
            # 판정 결과와 **무관하게** 알린다. 대각선이 작아지면 문턱도 낮아져
            #   위반을 놓치는 쪽으로 기운다 - 통과했을 때가 오히려 위험하다
            out.append({
                "rule": "CNT-002", "severity": "info", "floor": fl,
                "message": (f"{label}: 좌표가 없는 방 {d['no_xy']}개는 평면 대각선 "
                            "계산에서 뺐다. 대각선이 실제보다 작아지고 문턱도 낮아진다 - "
                            "**위반을 놓치는 쪽으로 기운다**"),
                "이유": "좌표 미상",
            })

        # 가장 멀리 떨어진 계단 쌍 (조문: "가장 멀리 위치한 직통계단 2개소")
        far = None
        for i in range(len(d["stairs"])):
            for j in range(i + 1, len(d["stairs"])):
                a, b = d["stairs"][i], d["stairs"][j]
                dist = math.dist((a.plan_x, a.plan_y), (b.plan_x, b.plan_y))
                if far is None or dist > far[0]:
                    far = (dist, a, b)
        dist, a, b = far
        if dist >= need:
            continue               # 중심점 거리로 이미 문턱을 넘겼다

        ra = _half_diag_mm(a, trusted, default_method, fallback_mm)
        rb = _half_diag_mm(b, trusted, default_method, fallback_mm)
        common = {
            "floor": fl,
            "계단": [getattr(a, "room_no", None), getattr(b, "room_no", None)],
            "중심점_거리_m": round(dist / 1000, 1),
            "평면_최대대각선_하한_m": round(diag / 1000, 1),
            "문턱_m": round(need / 1000, 1),
            "적용_비율": "1/3(자동식 소화설비 있음)" if sprinklered else "1/2",
        }
        if ra is None or rb is None:
            out.append(_blocked(
                f"{label}: 계단 두 개의 중심점 거리가 {dist / 1000:.1f}m 로 "
                f"문턱 {need / 1000:.1f}m 보다 짧다. 그러나 조문이 재라는 것은 "
                "**출입구 간 거리**이고 우리에겐 출입구 좌표도 계단실 크기도 없다. "
                "`stair_extent_mm` 를 주거나 믿을 수 있는 폴리곤이 있어야 확정한다. "
                "**통과한 것이 아니다**", **common))
            continue

        upper = dist + ra + rb        # 출입구 간 거리의 **상한**
        if upper >= need:
            out.append(_blocked(
                f"{label}: 중심점 거리 {dist / 1000:.1f}m + 계단실 크기를 더한 "
                f"상한이 {upper / 1000:.1f}m 로 문턱 {need / 1000:.1f}m 를 넘는다. "
                "출입구 위치에 따라 만족할 수도 있어 **위반이라 단정하지 않는다**",
                **common))
            continue

        out.append({
            "rule": "CNT-002",
            "severity": "critical",
            "rooms": [x for x in common["계단"] if x],
            "floor": fl,
            "message": (f"**{label} 직통계단 2개소가 너무 가깝다.** 출입구 간 거리가 "
                        f"아무리 멀어도 {upper / 1000:.1f}m 인데, 평면 최대 대각선"
                        f"({diag / 1000:.1f}m)의 {common['적용_비율']} 인 "
                        f"{need / 1000:.1f}m 이상이어야 한다"),
            "clause": ("건축물의 피난ㆍ방화구조 등의 기준에 관한 규칙 제8조제2항제1호 "
                       "(국토교통부령 제1531호, 시행 2025-10-31) - "
                       "가장 멀리 위치한 직통계단 2개소의 출입구 간의 가장 가까운 "
                       "직선거리는 건축물 평면의 최대 대각선 거리의 2분의 1 이상으로 "
                       "할 것. 다만, 스프링클러 또는 그 밖에 이와 비슷한 자동식 "
                       "소화설비를 설치한 경우에는 3분의 1이상으로 한다"),
            "evidence": dict(common, **{
                "출입구간_거리_상한_m": round(upper / 1000, 1),
                "계단실_반대각선_반_mm": [round(ra, 1), round(rb, 1)],
                "적용_경로": ("영 제34조제2항에 따라 2개소 이상을 설치하는 층이라 "
                          "제8조제2항이 걸린다. 공장은 같은 항 1~3호에 없으므로 "
                          "4호(3층 이상 + 거실 400㎡)가 적용된다 - CNT-001 과 같은 "
                          "위임 사슬이다. 같은 규칙 제8조제1항의 완화 대상 '공장'은 "
                          "반도체ㆍ디스플레이 패널ㆍ이차전지 공장이라 제약공장은 아니다"),
                "재는_방법": ("계단실 **중심점** 사이 거리에 각 계단실의 bbox 반대각선을 "
                          "더해 **출입구 간 거리의 상한**을 만들었다. 그 상한마저 "
                          "문턱에 못 미치므로 출입구를 어디에 두든 위반이다. "
                          "평면 최대 대각선은 방 중심점 bbox 라 실제 건물 외곽보다 "
                          "작다 - 문턱도 그만큼 낮게 잡혔다(보수적)"),
                "판단": ("보류. 발주처 확인 필요. 방화구획된 복도로 잇는 경우 조문은 "
                       "보행거리로 갈음하도록 하는데, 우리는 방화구획 정보가 없어 "
                       "직선거리(본문)로만 판정했다"),
            }),
        })
    return out


def run(cur, run_id, facility_id, rule) -> list[dict]:
    cfg = rule.get("config", {}) or {}
    if not cfg.get("enabled"):
        return []
    cur.execute(
        """SELECT room_no, name, floor, area_m2, plan_x, plan_y,
                  boundary, boundary_method
             FROM room WHERE run_id=%s""",
        (run_id,),
    )

    class _R:
        __slots__ = ("room_no", "name", "floor", "area_m2", "plan_x", "plan_y",
                     "boundary", "boundary_method")

    rooms = []
    for a, b, c, d, e, f, g, h in cur.fetchall():
        r = _R()
        (r.room_no, r.name, r.floor, r.area_m2,
         r.plan_x, r.plan_y, r.boundary, r.boundary_method) = a, b, c, d, e, f, g, h
        rooms.append(r)
    return evaluate(rooms, cfg)
