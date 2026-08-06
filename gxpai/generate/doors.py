"""**문을 놓는다.** 신규 (2026-07-31).

## 문이 없으면 못 하는 것이 이렇게 많다

    ADJ-002  갱의실 우회      `via_door=True` 인 쌍만 본다 -> 판정 자체를 못 함
    FD-001   작업장 분리      같은 이유
    동선 9종  인동선·자재동선…  문이 없으면 경로가 없다
    문 일람표                  실시도면 필수 항목

그래서 문 하나가 **CD 점검표 열 칸 이상**을 잠그고 있었다.

## 어디에 놓나

`csp.py` 가 복도를 뼈대로 배치했으니 답이 정해진다.

    방  <->  자기 구역 복도        방마다 하나. **복도가 없으면 못 들어간다**
    복도 <-> 전실 <-> 다음 복도    구역 경계. 전실은 문이 둘이다

이게 실제 도면의 구조다. 방끼리 직접 문을 내지 않는다 - 979/1068 을 보면
작업실은 복도로만 드나든다(칭량실에서 혼합실로 바로 가는 문은 없다).
**그것이 오염 통제의 방식**이다. 우리도 그렇게 놓는다.

## 문 폭

    일반 실  900     사람만 드나드는 문
    장비 반입 1,800   장비수량이 있는 방(양문형)
    에어락   1,500   1116 `AIR LOCK` 범례

**우리가 고른 값이 아니라 도면에서 잰 값**이다. 그래도 시설마다 다르므로
프로파일이 주면 그것이 이긴다.

## 열림 방향 - **근거를 찾았다** (2026-07-31)

`docs/14_미팅록_전수검토` 는 "문 열림 방향에 GMP 규칙이 있다 -> 미구현,
조문 근거를 못 찾았다"로 적어 놨다. **그 판단이 틀렸다.** 근거가 둘 다 있다.

### 1순위 - 피난. 법규다

법제처 XML 원문에서 직접 확인했다(2026-07-31).

    법령_산업안전보건기준에관한규칙.xml  제17조(비상구의 설치) 제1항제4호
      "비상구의 문은 피난 방향으로 열리도록 하고,
       실내에서 항상 열 수 있는 구조로 할 것"
      (같은 항 3호가 비상구 너비 0.75m 이상, 높이 1.5m 이상)

    법령_건축물의피난방화구조등의기준에관한규칙.xml  제9조 제2항제1호바목
      "건축물의 내부에서 계단실로 통하는 출입구의 유효너비는 0.9미터 이상으로
       하고, 그 출입구에는 피난의 방향으로 열 수 있는 것으로서 언제나 닫힌
       상태를 유지하거나 ... 60분+ 방화문 ... 을 설치할 것"
      (같은 조 제2항제2호카목도 특별피난계단에 같은 말을 반복한다.
       제3항: "옥상으로 통하는 출입문은 피난방향으로 열리는 구조")

같은 규칙 **제10조**(관람실 등의 출구는 안여닫이로 해서는 안 된다)는
영 제38조의 문화·집회시설이 대상이라 **우리 시설은 해당하지 않는다.**
찾다가 걸린 조문이니 여기 적어 둔다 - 다음 사람이 또 뒤지지 않게.

너비 0.9m / 0.75m 는 **아직 판정하지 않는다.** 어느 계단이 피난계단인지는
층수와 용도가 정하는데 `egress.py` 가 계단 형식을 안 정하기 때문이다.
숫자만 남겨 둔다.

### 2순위 - 차압. 발주처 지시다

1차 미팅(2026-07-09) 대표님 말씀. `90_임시작업/_회의록_원문.txt` 원문
(STT 받아쓰기라 말이 조금 엉켜 있다. 뜻이 상하지 않는 선에서 그대로 옮긴다).

    "AI로 많이 그린다 그러면 이제 보통 차압 갖고 룸 방향을 정할 거거든요.
     ... 복도하고 룸하고 압의 차이가 여기가 높아 여기가 낮아 이렇게
     지정을 해주면 알아서 지가 문을 이쪽으로 그려야 돼."
    "복도가 높고 여기가 낮다는 얘기 음압이라는 얘기거든. 그러면 이 복도에
     있는 공기가 룸 안으로 들어가야 돼. ... 그랬을 때 문 방향이 이렇게 돼요."
    "바람은 높은 데서 낮은 데로 갈 거잖아요."

그래서 **고압에서 저압 쪽으로 연다.** 복도가 고압이면 문이 방 안으로 열린다.

### 둘이 부딪히면 피난이 이긴다. 그리고 **말한다**

    "일단 소방법. 그다음에 안전. 얘가 우선이에요. 우선인데 GMP에서는
     그 우선 안에서도 지켜야 될 룰이 있어요 - 이게 열리는 방향이"
    "GMP적인 부분을 먼저 잡잖아요. 근데 우리나라는 소방법하고 안전을 또
     가야 돼요. ... GMP는 이렇게 그렸는데 상세 설계하신 분이
     '얘는 소방법 때문에 이렇게 하면 안 돼요' 그럼 바꿔야지"

바꾸는 것까지가 지시다. **조용히 바꾸는 것은 지시가 아니다.**
같은 자리에서 이렇게도 말씀하셨다.

    "경우에 따라서는 이게 안 될 수도 있잖아요. 소방법에 걸린다거나 ...
     여기 기둥이 있어 그러면 문을 못 열잖아요. 그런 경우는 어쩔 수 없이
     반대로 갈 수도 있다. 그런 것은 ... 문을 못 연다고 메시지를 띄운다든지만
     해주면 사람들이 보고 문 방식을 바꾼다든지 위치를 바꾼다든지"

-> 뒤집은 문의 **수를 세어 경고로 남긴다.**

### 모르면 정하지 않는다

차압이 없거나(양쪽이 같다) 모르는 문은 `swing_basis="unknown"` 이고
`swing_toward=None` 이다. **짐작으로 그리면 시공사가 그대로 단다.**
지금 우리 차압은 등급만 보고 배정한다(`assign.py`). 그래서 등급이 같은
방-복도 문은 차압이 0 으로 나오고 **대부분 미정으로 남는다.** 그것이 맞다 -
실제 실간차압은 발주처가 주는 값이고, 대표님도 "지정을 해주면"이라고 하셨다.

## 하지 않는 것

- 방끼리 직접 문을 내지 않는다. 위에 적은 이유다.
- **문 종류(자동문·기밀문·인터락)를 지어내지 않는다.** 도면 범례가 그것을
  구분하지만 우리는 아직 근거가 없다. `door_type=None` 으로 두고 일람표에
  '미정'으로 적는다. 빈칸이 거짓말보다 낫다.
- 방화문·피난문을 놓지 않는다. 그건 피난 계산이 있어야 한다(EGR-001).
- **좌우(문 손잡이 쪽)를 정하지 않는다.** 우리가 정하는 것은 벽의 어느 쪽으로
  열리느냐(`swing_toward`)까지다. 한 짝이냐 양 짝이냐, 경첩이 어느 쪽이냐는
  기둥·소화전·스위치 자리가 정한다 - 우리는 그것을 모른다.
- **기둥에 걸려 문이 안 열리는지 보지 않는다.** 대표님이 짚으신 그 경우다
  (`structure.py` 가 기둥을 놓는다). 방향을 정했으니 이제 볼 수 있게 됐다 -
  다음 일감이다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# 문 폭(mm). 도면에서 잰 값이다.
#
# [2026-07-31 보강] **발주처 창호산출서가 패널 문 규격을 직접 준다.**
#   `07.창호산출서.xlsx` (실시설계 납품도서) 의 `PD`(Panel Door) 계열:
#
#       PD01  1000 x 2200   `*1D/패널/시창O`     외짝, 관찰창 있음
#       PD01A 1000 x 2200   `*1D/패널/시창X`     외짝, 관찰창 없음
#       PD01B  900 x 2200   `*1D/패널/시창X_W:900`
#       PD01C  900 x 2200   `*1D/패널/시창O_W:900`
#       PD02  2000 x 2200   `*2D/패널/시창`      **양짝**
#       PAW01 1000 x 1000   `*1W/패널`           Panel Window
#       PAW02 2000 x 1000   `*1W/패널`
#
#   -> 일반 문은 **900 또는 1000**, 양짝은 **2000**, 높이는 **2200** 이다.
#      우리 기본값 900 은 맞았고 장비용 1800 은 실제로는 2000 이었다.
#      **다만 시설 하나의 값이라 기본값을 바꾸지 않는다** - 프로파일이 주면 그것이
#      이긴다([[learn-conventions-not-answers]]). 근거를 여기 적어 둘 뿐이다.
#      에어락 1500 은 이 산출서에 대응하는 코드가 없어 확인 못 했다.
WIDTH_NORMAL_MM = 900.0
WIDTH_EQUIPMENT_MM = 1_800.0     # 장비 반입 - 양문형 (창호산출서 PD02 는 2,000)
WIDTH_AIRLOCK_MM = 1_500.0       # 1116 `AIR LOCK` 범례
# 문 높이(mm). 창호산출서 PD 계열이 전부 2,200 이다. **폭과 달리 값이 하나뿐**이라
#   기본값으로 둔다. 관찰창(시창) 유무는 `PD01`(있음) / `PD01A`(없음) 로 갈린다 -
#   우리는 아직 관찰창을 문에 붙이지 않는다(근거는 생겼다).
HEIGHT_MM = 2_200.0
# 문을 놓을 벽의 최소 길이(mm). 이보다 짧은 벽에는 문이 안 들어간다
MIN_WALL_MM = 1_000.0

# ── 열림 방향의 근거. 모듈 주석에 원문과 확인한 파일 이름을 적어 뒀다
SWING_ESCAPE = "escape"        # 피난 방향. 법규가 정한다
SWING_PRESSURE = "pressure"    # 차압. 발주처 지시가 정한다
SWING_UNKNOWN = "unknown"      # **모른다.** 도면에 그리지 않는다
# 조문은 인용문이다. **고치지 마라** - 법제처 XML 원문 그대로다
LAW_ESCAPE = (
    "산업안전보건기준에 관한 규칙 제17조제1항제4호 "
    "'비상구의 문은 피난 방향으로 열리도록 하고, 실내에서 항상 열 수 있는 "
    "구조로 할 것' / 건축물의 피난·방화구조 등의 기준에 관한 규칙 "
    "제9조제2항제1호바목 '건축물의 내부에서 계단실로 통하는 출입구의 유효너비는 "
    "0.9미터 이상으로 하고, 그 출입구에는 피난의 방향으로 열 수 있는 것으로서 ...'")
ORDER_PRESSURE = (
    "발주처 지시(1차 미팅 2026-07-09): '복도하고 룸하고 압의 차이가 여기가 높아 "
    "여기가 낮아 이렇게 지정을 해주면 알아서 지가 문을 이쪽으로 그려야 돼', "
    "'바람은 높은 데서 낮은 데로 갈 거잖아요'")
ORDER_PRIORITY = (
    "발주처 지시: '일단 소방법. 그다음에 안전. 얘가 우선이에요. 우선인데 "
    "GMP에서는 그 우선 안에서도 지켜야 될 룰이 있어요 - 이게 열리는 방향이'")
# 차압이 '있다'고 볼 최소값(Pa). float 잡음만 거르는 값이다.
#   **크기로 거르는 값이 아니다** - 2.5Pa 차이도 공기는 흐른다. 방향만 보면 된다
SWING_MIN_DIFF_PA = 0.1


@dataclass
class Door:
    """문 하나. **어느 두 방을 잇는가**가 본질이다."""
    door_no: str
    a: str                       # 방 번호
    b: str                       # 방 번호
    x: float                     # 문 중심(mm)
    y: float
    width_mm: float
    horizontal: bool = True      # 벽이 가로인가(문이 상하로 열림)
    door_type: str | None = None  # **모른다.** 지어내지 않는다
    emergency: bool = False      # 비상 전용(경보·일방향)이라야 하는 문
    leaf: bool = True            # 문짝이 있나. 복도가 꺾이는 곳은 **문이 아니다**
    reason: str = ""             # 왜 여기에 놓았나
    # ── 열림 방향. **근거 없이 채우지 않는다**
    #    예전엔 `dxf_writer` 가 근거가 없어 벽의 +법선 쪽으로 고정해 그렸다.
    #    이제 여기서 정하고 근거까지 실어 보낸다 - 그리는 쪽은 읽기만 하면 된다
    swing_toward: str | None = None      # 어느 방 쪽으로 열리나(방 번호). 모르면 None
    swing_basis: str = SWING_UNKNOWN     # escape | pressure | unknown
    swing_note: str = ""                 # 왜 그렇게 정했나. 조문·발주처 지시


@dataclass
class DoorResult:
    doors: list[Door] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    unreachable: list[str] = field(default_factory=list)   # 문이 안 난 방
    # 열림 방향을 어떻게 정했나. **경고가 아니다** - 늘 나오는 집계라
    #   `warnings` 에 섞으면 진짜 경고가 묻힌다. 충돌만 경고로 간다
    swing_notes: list[str] = field(default_factory=list)


def _bbox(poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def _shared_wall(pa, pb, tol: float = 60.0):
    """두 폴리곤이 맞닿은 벽. `(x, y, 길이, 가로인가)` 또는 None.

    축 정렬 사각형만 다룬다. `csp.py` 가 사각형만 내놓기 때문이다.
    사선 벽이 생기면 여기부터 고쳐야 한다 - `selfcheck._seg_overlap` 처럼.
    """
    ax0, ay0, ax1, ay1 = _bbox(pa)
    bx0, by0, bx1, by1 = _bbox(pb)

    # 세로벽: a 의 오른쪽 == b 의 왼쪽 (또는 반대)
    for xa, xb in ((ax1, bx0), (bx1, ax0)):
        if abs(xa - xb) <= tol:
            lo, hi = max(ay0, by0), min(ay1, by1)
            if hi - lo >= MIN_WALL_MM:
                return (xa, (lo + hi) / 2.0, hi - lo, False)
    # 가로벽: a 의 위 == b 의 아래 (또는 반대)
    for ya, yb in ((ay1, by0), (by1, ay0)):
        if abs(ya - yb) <= tol:
            lo, hi = max(ax0, bx0), min(ax1, bx1)
            if hi - lo >= MIN_WALL_MM:
                return ((lo + hi) / 2.0, ya, hi - lo, True)
    return None


def _width_for(shape, cfg: dict) -> float:
    """이 방에 드나드는 문의 폭. **장비가 들어가야 하면 넓어야 한다.**"""
    if getattr(shape, "kind", "") in ("airlock", "gowning"):
        return cfg.get("airlock_mm", WIDTH_AIRLOCK_MM)
    src = getattr(shape, "area_source", "") or ""
    if "장비수량" in src:
        return cfg.get("equipment_mm", WIDTH_EQUIPMENT_MM)
    return cfg.get("normal_mm", WIDTH_NORMAL_MM)


def _pressure_map(shapes, assigns=None,
                  pressures: dict[str, float] | None = None):
    """방마다 Pa 와 **그 출처.** 모르는 방은 아예 안 들어간다.

    출처가 셋이고 **순서가 곧 신뢰도**다.

        pressures  발주처가 실간차압을 직접 준 값. 대표님이 "지정을 해주면"
                   이라고 하신 그것이다. 이것이 있으면 무조건 이긴다
        assigns    `assign.py` 가 이미 배정한 값. 도면에 그려 나가는 값과
                   **같은 값이라야 한다** - 도면은 20Pa 라 적어 놓고 문은
                   다른 압력으로 그리면 우리 산출물끼리 어긋난다
        (없음)     등급 계단으로 여기서 만든다. **제안값이다**

    등급 계단은 크기가 제안일 뿐 아니라 **부호도 가정**이다. 등급이 높으면
    압이 높다고 보는데, 봉쇄시설(세포독성·페니실린)은 거꾸로 음압이다.
    그래서 출처를 `swing_note` 에 그대로 적어 내보낸다.
    """
    if pressures:
        return ({k: v for k, v in pressures.items() if v is not None},
                "발주처 지정")
    if assigns is not None:
        return ({a.room_no: a.pressure_pa for a in assigns
                 if getattr(a, "pressure_pa", None) is not None},
                "assign 배정값")
    from .assign import pressure_ladder

    ladder = pressure_ladder([getattr(s, "grade", None) for s in shapes])
    out = {}
    for s in shapes:
        g = getattr(s, "grade", None)
        if g and g in ladder:
            out[s.room_no] = ladder[g]
    return out, "등급 계단 배정(**제안값**. 봉쇄시설이면 부호가 뒤집힌다)"


def _decide_swing(doors, shapes, pres: dict, pa_source: str):
    """문마다 열림 방향을 정한다. **두 층이고, 부딪히면 피난이 이긴다.**

    1순위는 **계단에 닿는 문만** 본다. 조문이 다루는 것이 딱 그것이기
    때문이다 - 비상구(산안규칙 제17조)와 계단실 출입구(피난방화규칙 제9조).
    복도 한가운데 문이 피난 동선인지 아닌지는 소방 상세설계가 정하는 것이라
    우리는 모른다. **모르는 것을 1순위로 올리면 차압을 근거 없이 덮는다.**

    돌려주는 값은 `(뒤집은 문 목록, 근거별 집계, 미정 사유별 집계)`.
    """
    kind = {s.room_no: getattr(s, "kind", "room") for s in shapes}
    name = {s.room_no: getattr(s, "name", "") or s.room_no for s in shapes}

    def nm(no: str) -> str:
        return f"{name.get(no, no)}({no})"

    flipped: list[Door] = []
    tally = {SWING_ESCAPE: 0, SWING_PRESSURE: 0, SWING_UNKNOWN: 0}
    why_unknown = {"문짝없음": 0, "차압같음": 0, "차압모름": 0}

    for d in doors:
        if not d.leaf:
            # 복도가 꺾이는 곳. **문이 아니니 열림 방향도 없다**
            tally[SWING_UNKNOWN] += 1
            why_unknown["문짝없음"] += 1
            d.swing_note = "문짝이 없다(이어진 복도). 열고 닫을 것이 없다"
            continue

        stairs = [n for n in (d.a, d.b) if kind.get(n) == "stair"]
        # 양쪽이 다 계단이면 어느 쪽이 피난 방향인지 모른다. 그런 문은 없어야
        #   하지만, 있으면 **정하지 않는 것**이 맞다
        esc = stairs[0] if len(stairs) == 1 else None

        pa_a, pa_b = pres.get(d.a), pres.get(d.b)
        low = hi = None
        if (pa_a is not None and pa_b is not None
                and abs(pa_a - pa_b) >= SWING_MIN_DIFF_PA):
            low, hi = ((d.a, d.b) if pa_a < pa_b else (d.b, d.a))

        if esc:
            d.swing_toward = esc
            d.swing_basis = SWING_ESCAPE
            tally[SWING_ESCAPE] += 1
            note = (f"**피난 방향**({nm(esc)} 쪽)으로 연다. 나가는 쪽이 "
                    f"피난 방향이다. 근거: {LAW_ESCAPE}")
            if low is not None and low != esc:
                # 여기가 대표님이 "그럼 바꿔야지" 라고 하신 자리다
                flipped.append(d)
                note += (f" **차압은 반대였다** - {nm(hi)} {pres[hi]:g}Pa 에서 "
                         f"{nm(low)} {pres[low]:g}Pa 로 흐르니 차압만 보면 "
                         f"{nm(low)} 쪽으로 열려야 한다. **피난이 이겨서 "
                         f"뒤집었다.** {ORDER_PRIORITY}. 차압 출처: {pa_source}")
            elif low is not None:
                note += " 차압도 같은 쪽이다 - 부딪히지 않았다"
            else:
                note += " (이 문의 차압은 모른다. 알았어도 피난이 이긴다)"
            d.swing_note = note
            continue

        if low is not None:
            d.swing_toward = low
            d.swing_basis = SWING_PRESSURE
            tally[SWING_PRESSURE] += 1
            d.swing_note = (
                f"**차압으로 정했다.** {nm(hi)} {pres[hi]:g}Pa -> "
                f"{nm(low)} {pres[low]:g}Pa. 공기가 가는 쪽, 곧 **고압에서 "
                f"저압 쪽으로 연다.** 차압 출처: {pa_source}. {ORDER_PRESSURE}")
            continue

        tally[SWING_UNKNOWN] += 1
        if pa_a is None or pa_b is None:
            miss = [nm(n) for n, v in ((d.a, pa_a), (d.b, pa_b)) if v is None]
            why_unknown["차압모름"] += 1
            d.swing_note = (
                f"{', '.join(miss)} 의 차압을 모른다. **방향을 정하지 않았다** - "
                "짐작으로 그리면 시공사가 그대로 단다")
        else:
            why_unknown["차압같음"] += 1
            d.swing_note = (
                f"양쪽 차압이 같다({pa_a:g}Pa). **차압이 없으면 공기가 어디로 "
                "갈지 정해지지 않는다** - 방향을 정하지 않았다. 지금 배정은 "
                "등급만 보므로 등급이 같은 방-복도 문은 늘 여기 걸린다. "
                "발주처가 실간차압을 주면 풀린다")

    return flipped, tally, why_unknown


def place_doors(shapes, cfg: dict | None = None, *,
                assigns=None,
                pressures: dict[str, float] | None = None) -> DoorResult:
    """복도를 낀 배치에 문을 놓고 **열림 방향까지 정한다.**

    **방은 복도로만 드나든다.** 방끼리 직접 문을 내지 않는다.

    `pressures` 는 발주처가 준 실간차압(방번호 -> Pa)이다. 주면 그것이 이긴다.
    `assigns` 는 `assign.py` 의 배정 결과. 둘 다 없으면 등급 계단으로 만든다.
    """
    c = cfg or {}
    doors: list[Door] = []
    warnings: list[str] = []
    unreachable: list[str] = []
    seq = 0

    corridors = [s for s in shapes if getattr(s, "kind", "") == "corridor"]
    # 경계 사슬. 전실(우리가 만든 것)과 갱의실(질의서에서 온 진짜 방)이 섞인다.
    #   문을 놓는 규칙은 같다 - 둘 다 앞뒤로 이어야 한다
    airlocks = [s for s in shapes
                if getattr(s, "kind", "") in ("airlock", "gowning")]
    rooms = [s for s in shapes
             if getattr(s, "kind", "room") in ("room", "stair")]

    if not corridors:
        # **복도가 없으면 문을 놓을 수 없다.** 격자 배치가 그렇다.
        #   여기서 방끼리 아무 데나 문을 내면 없는 동선을 지어내는 것이 된다
        return DoorResult(warnings=[
            "복도가 없어 문을 놓지 못했다. 격자 배치에는 복도가 없다 - "
            "**방끼리 아무렇게나 문을 내면 없는 동선을 지어내는 것**이 된다"],
            unreachable=[r.room_no for r in rooms])

    # 1) 방 -> 자기 등급 구역의 복도
    #    계단은 등급이 없다. **닿는 복도 아무 데나** 이어야 나갈 수 있다 -
    #    피난은 등급을 따지지 않는다
    for r in rooms:
        cands = ([k for k in corridors if k.grade == r.grade]
                 if getattr(r, "kind", "room") != "stair" else corridors)
        hit = None
        for k in cands:
            w = _shared_wall(r.polygon, k.polygon)
            if w:
                hit = (k, w)
                break
        if not hit:
            unreachable.append(r.room_no)
            continue
        k, (x, y, wall_len, horiz) = hit
        seq += 1
        width = min(_width_for(r, c), wall_len)
        is_stair = getattr(r, "kind", "room") == "stair"
        doors.append(Door(
            door_no=f"D{seq:03d}", a=r.room_no, b=k.room_no,
            x=x, y=y, width_mm=width, horizontal=horiz,
            emergency=is_stair,
            reason=("**비상 전용 문이라야 한다**(경보·일방향). 청정구역에서 "
                    "계단으로 바로 나가는 문이라 평상시 출입에 쓰이면 "
                    "갱의를 건너뛰는 통로가 된다"
                    if is_stair else "방은 자기 구역 복도로만 드나든다")))

    # 1-b) **복도끼리 이어지는 곳.** 띠를 접으면 세로 연결복도가 생기는데,
    #      복도와 복도 사이에는 **문이 없다** - 이어진 하나의 통행 공간이다.
    #      그런데 그래프에는 이어 줘야 한다. 안 이으면 아래 줄이 섬이 되고,
    #      동선이 통째로 사라진다(제품동선이 그렇게 없어졌다).
    for i, ca in enumerate(corridors):
        for cb in corridors[i + 1:]:
            w = _shared_wall(ca.polygon, cb.polygon)
            if not w:
                continue
            x, y, wall_len, horiz = w
            seq += 1
            doors.append(Door(
                door_no=f"O{seq:03d}", a=ca.room_no, b=cb.room_no,
                x=x, y=y, width_mm=wall_len, horizontal=horiz, leaf=False,
                reason="복도가 꺾이는 곳. **문이 아니라 이어진 공간**이다"))

    # 2) 경계 사슬. **전실은 문이 둘**이라 에어락이다.
    #    갱의실이 경계에 놓이면 사슬이 길어진다: 복도 - 탈의 - 갱의 - 전실 - 복도.
    #    그래서 **복도뿐 아니라 사슬 이웃끼리도** 문으로 이어야 한다.
    #    처음엔 복도만 봐서 사슬 가운데 방들이 문 하나짜리가 됐다 - 들어가서
    #    못 나오는 방이다. 경고가 그것을 잡아 줬다.
    touched: dict[str, int] = {a.room_no: 0 for a in airlocks}
    for i, al in enumerate(airlocks):
        for other in [*corridors, *airlocks[i + 1:]]:
            if other.room_no == al.room_no:
                continue
            w = _shared_wall(al.polygon, other.polygon)
            if not w:
                continue
            x, y, wall_len, horiz = w
            seq += 1
            touched[al.room_no] = touched.get(al.room_no, 0) + 1
            if other.room_no in touched:
                touched[other.room_no] = touched.get(other.room_no, 0) + 1
            doors.append(Door(
                door_no=f"D{seq:03d}", a=al.room_no, b=other.room_no,
                x=x, y=y, width_mm=min(_width_for(al, c), wall_len),
                horizontal=horiz,
                reason="경계 사슬 - 전실은 문이 둘이라야 에어락으로 동작한다"))
    for al in airlocks:
        if touched.get(al.room_no, 0) < 2:
            warnings.append(
                f"{al.room_no}({al.name}) 에 문이 {touched.get(al.room_no, 0)}개뿐이다. "
                "**문이 하나면 들어가서 못 나온다** - 양쪽을 다 이어야 한다")

    if unreachable:
        warnings.append(
            f"복도에 닿지 않는 방 {len(unreachable)}개에 문을 못 놓았다: "
            + ", ".join(unreachable[:8])
            + ". **문이 없는 방은 들어갈 수 없다** - 배치를 고쳐야 한다")

    # 3) 열림 방향. **문을 다 놓은 뒤에 정한다** - 계단 문이 어디 났는지
    #    알아야 피난 방향을 정할 수 있다
    pres, pa_source = _pressure_map(shapes, assigns, pressures)
    flipped, tally, why = _decide_swing(doors, shapes, pres, pa_source)
    leaves = [d for d in doors if d.leaf]
    swing_notes = [
        f"열림 방향: 피난 {tally[SWING_ESCAPE]}개, 차압 {tally[SWING_PRESSURE]}개, "
        f"**미정 {tally[SWING_UNKNOWN]}개** (문 {len(doors)}개, 그중 문짝 있는 것 "
        f"{len(leaves)}개). 미정은 도면에 방향을 그리지 않는다",
        f"차압 출처: {pa_source}",
        "미정 사유 - "
        + ", ".join(f"{k} {v}개" for k, v in why.items() if v)
        + (". 등급이 같으면 차압도 같게 배정되므로 방-복도 문은 대부분 여기 걸린다. "
           "**발주처가 실간차압을 지정하면 풀린다**" if why["차압같음"] else ""),
        "피난 1순위는 **계단에 닿는 문**만 봤다. 복도 한가운데 문이 피난 동선인지는 "
        "소방 상세설계가 정한다 - 모르는 것을 1순위로 올리면 차압을 근거 없이 덮는다",
    ]
    if flipped:
        # **조용히 바꾸고 넘어가지 않는다.** 대표님이 "그럼 바꿔야지" 라고
        #   하신 자리이고, 같은 자리에서 "메시지를 띄운다든지" 라고도 하셨다
        warnings.append(
            f"**피난 방향과 차압 방향이 반대인 문 {len(flipped)}개를 피난 쪽으로 "
            "바꿨다**(" + ", ".join(d.door_no for d in flipped[:8])
            + f"). {ORDER_PRIORITY}. 뒤집은 문은 **차압이 문을 밀어 여는 쪽**이 "
            "되므로 도어클로저·인터락이나 문 위치를 다시 봐야 한다. "
            "근거는 문마다 `swing_note` 에 적어 뒀다")

    return DoorResult(doors=doors, warnings=warnings, unreachable=unreachable,
                      swing_notes=swing_notes)


def to_adjacency(doors: list[Door], shapes) -> list:
    """문에서 `AdjPair` 를 만든다. **이제 `via_door` 를 안다.**

    벽만 맞댄 쌍은 `via_door=False` 로 넣는다. 빼 버리면 안 된다 -
    ADJ-001 이 "문 데이터가 있는 도면"인지 판단할 때 그 쌍들을 본다.
    """
    from ..compliance.checks._model import AdjPair
    from .selfcheck import adjacency_from_polygons

    # **비상문은 들어오는 문이 아니다.**
    #   피난계단에서 청정복도로 나가는 문을 보통 문으로 세면 ADJ-002 가
    #   "갱의 없이 청정구역에 들어갈 수 있다"고 운다. 그런데 비상문은 경보가
    #   달리고 한 방향이라 평상시 출입 동선이 아니다.
    #   **그 대신 문 일람표에 '비상 전용이라야 한다'는 요구를 적는다** -
    #   실제로 그렇게 시공되지 않으면 이 가정이 깨지고 진짜 우회로가 된다.
    with_door = {frozenset((d.a, d.b)) for d in doors if not d.emergency}
    out = []
    for p in adjacency_from_polygons(shapes):
        out.append(AdjPair(a=p.a, b=p.b,
                           via_door=frozenset((p.a, p.b)) in with_door))
    # 문이 있는데 폴리곤 인접으로 안 잡힌 쌍은 없어야 한다. 있으면 우리 버그다
    seen = {frozenset((p.a, p.b)) for p in out}
    for k in with_door - seen:
        a, b = tuple(k)
        out.append(AdjPair(a=a, b=b, via_door=True))
    return out


def to_schedule(doors: list[Door], shapes) -> list[dict]:
    """**문 일람표.** 실시도면 필수 항목이다.

    종류·재질·인터락은 아직 모른다. **빈칸으로 둔다** - 지어내면 시공한다.
    """
    name = {s.room_no: s.name for s in shapes}
    label = {SWING_ESCAPE: "피난", SWING_PRESSURE: "차압", SWING_UNKNOWN: "미정"}
    out = []
    for d in doors:
        out.append({
            "번호": d.door_no,
            "위치": f"{name.get(d.a, d.a)} ↔ {name.get(d.b, d.b)}",
            "폭(mm)": round(d.width_mm),
            "높이(mm)": None,        # 모른다
            "종류": d.door_type,      # 모른다
            "재질": None,             # 모른다
            "인터락": None,           # 모른다
            "비상전용": d.emergency or None,
            "문짝": "있음" if d.leaf else "없음(복도 연속)",
            # **미정은 빈칸으로 나간다.** 방향을 모르는데 한쪽을 적으면
            #   시공사가 그대로 단다. 왜 미정인지는 '방향근거'에 남는다
            "열림방향": (f"{name.get(d.swing_toward, d.swing_toward)} 쪽"
                     if d.swing_toward else None),
            "방향판단": label.get(d.swing_basis, d.swing_basis),
            "방향근거": d.swing_note,
            "비고": d.reason,
        })
    return out
