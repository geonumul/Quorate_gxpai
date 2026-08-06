"""**사용점(유틸리티) 위치도** `-019`. 신규 (2026-07-31).

## 유틸리티는 방 속성이다

012 `CD-C6-1F-019 사용점 위치도` 가 그렇게 적어 놓았다.

    Clean Utility Type and Use Point Position  (Room Name / Utility Type / Use Point)

864 는 방별 표를 통째로 준다.

    IBC 세척실       Purified Water, Compressed Air(IA/PA) / Sink
    과립실           Purified Water, Compressed Air(IA/PA) / Sink
    코팅액 조제실     Purified Water / Sink
    타정실 / 혼합실   Compressed Air(IA/PA)
    포장실 / 선별실   Compressed Air(IA/PA)
    파렛트 세척실     Compressed Air(IA) / Sink

## [함정 1] 약어만으로는 뜻이 안 정해진다

**같은 약어가 프로젝트마다 다른 것을 가리키고, 한 도면 안에서도 겹친다.**

    PA   864 = Plant Air        1116 = **Process Air**
    PS   같은 도면 범례에서 Plant Steam **과** Pure Steam 둘 다
    WFI  Cold 와 Hot 두 줄

그래서 `code` 만 저장하면 안 된다. **`code` 와 `full_name` 을 함께** 들고 다닌다.
약어만 보고 유틸리티를 정하면 틀린다 - 범례를 같이 읽어야 뜻이 정해진다.

## [함정 2] **도면에 안 그려진 것이 없는 게 아니다**

012 의 빨간 주의문 원문.

    * NC구역 화장실, 탕비실 및 휴게실에는 기본적으로 상수(Hot, Cold)가 적용되며
      도면에는 별도로 표기하지 않았음

**생략 규칙이다.** 당연해서 안 그린 것을 우리가 "이 방엔 유틸리티가 없다"고
읽으면 틀린다. 그래서 이 시트는 **'없음'을 주장하지 않는다** - 표기가 없는 방은
"표기 없음(생략일 수 있음)"이지 "유틸리티 없음"이 아니다.

## [함정 3] 수량과 정확한 자리는 상세설계에서 정한다

같은 도면의 또 다른 주의문.

    * 상세설계 시 IA, PA **수량** 및 **세부적인 사용점 설치 위치**에 대하여
      사용자 협의 후 설계에 반영하여야 함

그러니 우리는 **방마다 어떤 유틸리티가 필요한지**까지만 말한다.
몇 개를 어디에 다는지는 말하지 않는다 - 도면 자신이 "나중에 정한다"고 적어 놨다.

## 매핑은 한 프로젝트의 값이다

방 이름 -> 유틸리티는 864 한 시설에서 읽은 것이다. 제형·공정이 다르면 달라진다.
`AHU_CONDITIONS` 와 같은 처지다. **프로파일이 주면 그것이 이긴다.**
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Utility:
    """유틸리티 한 종류. **`code` 만으로는 유일하지 않다.**"""
    code: str
    full_name: str
    category: str          # Water | Steam | Air | Gas | Drain


# 1010 `사용점위치표시도` 의 Utility Type 열 + 1116 + 864 + 012 를 합친 것.
#   **한 프로젝트가 이걸 다 쓰지는 않는다.** 1116 은 넷, 1010 은 일곱이었다.
UTILITIES: tuple[Utility, ...] = (
    Utility("PW", "Purified Water", "Water"),
    Utility("CW", "City Water", "Water"),
    Utility("WFI-C", "Water For Injection_Cold", "Water"),
    Utility("WFI-H", "Water For Injection_Hot", "Water"),
    Utility("PS-P", "Plant Steam", "Steam"),
    Utility("PS-C", "Pure Steam", "Steam"),
    Utility("IA", "Instrument Air", "Air"),
    Utility("PA", "Process Air", "Air"),
    Utility("N2", "Process Gas (N2)", "Gas"),
    Utility("SINK", "Sink / Trench", "Drain"),
)
BY_CODE: dict[str, Utility] = {u.code: u for u in UTILITIES}

# 방 이름 낱말 -> 유틸리티 코드. **864 사용점 위치도의 방별 표에서 읽었다.**
#   우리가 지은 것이 아니지만 **한 시설의 값**이다 - 프로파일이 이긴다.
ROOM_UTILITIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    # 세척·조제는 물을 쓴다. 864 가 전부 `/ Sink` 를 같이 적었다
    ("세척", ("PW", "IA", "SINK")),
    ("세정", ("PW", "IA", "SINK")),
    ("조제", ("PW", "SINK")),
    ("칭량", ("IA",)),
    ("과립", ("PW", "IA", "SINK")),
    ("혼합", ("IA",)),
    ("배합", ("IA",)),
    ("타정", ("IA",)),
    ("코팅", ("PW", "SINK")),
    ("선별", ("IA",)),
    ("포장", ("IA",)),
    ("충전", ("WFI-C", "IA")),      # 무균 충전은 주사용수를 쓴다
    ("멸균", ("PS-C",)),            # 순증기
    ("시험", ("PW",)),              # 012 `원자재 시험실  Purified Water`
    ("전실", ("IA",)),              # 012 `입고전실  Instrument Air _ Air gun`
)

# **표기하지 않는 것**이 있다. 없는 것이 아니다.
#   012 주의문: "NC구역 화장실, 탕비실 및 휴게실에는 기본적으로 상수가 적용되며
#   도면에는 별도로 표기하지 않았음"
OMITTED_WORDS: tuple[str, ...] = ("화장실", "탕비", "휴게", "샤워")


@dataclass
class UsePoint:
    room_no: str
    room_name: str
    codes: list[str] = field(default_factory=list)
    omitted: bool = False           # 생략 규칙에 걸리는 방인가
    basis: str = ""


@dataclass
class UtilityResult:
    points: list[UsePoint] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)   # 매핑을 모르는 방
    notes: list[str] = field(default_factory=list)


# 낱말 뒤에 이것이 와야 **그 방의 기능**이다. `칭량실` 은 칭량하는 방이지만
#   `칭량탈의실` 은 칭량 구역의 탈의실이지 칭량하는 방이 아니다.
FUNCTION_TAIL: tuple[str, ...] = ("실", "부스", "룸", "장", "소")


def utilities_for(name: str, table=ROOM_UTILITIES) -> list[str]:
    """방 이름에서 유틸리티 코드. 모르면 빈 목록.

    **낱말이 아무 데나 있으면 안 되고 기능 자리에 있어야 한다.**
    `칭량탈의실` 이 `칭량` 을 품는다고 압축공기를 주면 틀린다 - 그건 칭량
    구역의 탈의실이다. 낱말 **바로 뒤에 `실`·`부스` 가 오거나 이름이 끝날 때**만
    그 방의 기능으로 본다.

    이 규칙이 864 표를 그대로 재현한다는 것이 근거다.

        과립실        과립+실  -> PW, IA, SINK   (표와 같다)
        과립액 조제실  조제+실  -> PW, SINK       (`과립` 은 뒤에 `액` 이 와서 안 걸린다)

    864 가 실제로 그 둘을 다르게 적어 놓았다. **규칙이 데이터를 맞춘 것이 아니라
    데이터가 규칙을 골라 준 것이다.**
    """
    n = (name or "").replace(" ", "")
    out: list[str] = []
    for word, codes in table:
        i = n.find(word)
        while i >= 0:
            rest = n[i + len(word):]
            if not rest or rest.startswith(FUNCTION_TAIL):
                for c in codes:
                    if c not in out:
                        out.append(c)
                break
            i = n.find(word, i + 1)
    return out


def build(shapes, table=ROOM_UTILITIES) -> UtilityResult:
    """방마다 필요한 유틸리티를 적는다. **수량과 자리는 말하지 않는다.**"""
    res = UtilityResult()
    for s in shapes:
        if getattr(s, "kind", "room") not in ("room", "gowning"):
            continue
        nm = s.name or ""
        omitted = any(w in nm for w in OMITTED_WORDS)
        codes = utilities_for(nm, table)
        if not codes and not omitted:
            res.unknown.append(nm)
            continue
        res.points.append(UsePoint(
            room_no=s.room_no, room_name=nm, codes=codes, omitted=omitted,
            basis=("864 사용점 위치도의 방별 표에서 읽은 매핑. "
                   "**한 시설의 값**이다 - 제형·공정이 다르면 달라진다"
                   if codes else
                   "**생략 규칙에 걸리는 방**이다(012 주의문). "
                   "도면에 안 그린다고 유틸리티가 없는 것이 아니다")))

    res.notes = [
        "**수량과 정확한 자리는 적지 않았다.** 012 주의문 - '상세설계 시 IA, PA "
        "수량 및 세부적인 사용점 설치 위치에 대하여 사용자 협의 후 설계에 반영'. "
        "도면 자신이 나중에 정한다고 적어 놨다",
        "**표기가 없는 방은 '유틸리티 없음'이 아니다.** 012 주의문 - NC구역 "
        "화장실·탕비실·휴게실 상수는 당연해서 생략한다. "
        "안 그려진 것이 없는 것이 아니다",
        "약어는 **뜻과 함께** 적었다. `PA` 가 864 에서는 Plant Air, 1116 에서는 "
        "Process Air 다. 같은 도면 범례에서 `PS` 가 Plant Steam 과 Pure Steam "
        "둘 다를 가리킨 적도 있다 - **약어만 보면 틀린다**",
        "방 이름 -> 유틸리티 매핑은 864 한 시설의 값이다. 프로파일이 주면 그것이 이긴다",
    ]
    if res.unknown:
        res.notes.append(
            f"**매핑을 모르는 방 {len(res.unknown)}개**는 비워 뒀다: "
            + ", ".join(res.unknown[:6])
            + ". 아무거나 붙이면 없는 배관을 그리는 것이 된다")
    return res


def to_table(res: UtilityResult) -> list[dict]:
    """사용점 일람표. **약어와 뜻을 같이 적는다.**"""
    out = []
    for p in res.points:
        out.append({
            "방번호": p.room_no,
            "방": p.room_name,
            "유틸리티": [{"code": c, "full_name": BY_CODE[c].full_name,
                      "category": BY_CODE[c].category}
                     for c in p.codes if c in BY_CODE],
            "수량": None,          # **상세설계에서 정한다**
            "설치 위치": None,      # 같은 이유
            "표기 생략": p.omitted or None,
            "근거": p.basis,
        })
    return out


def draw(msp, res: UtilityResult, shapes, layer: str = "사용점") -> int:
    """방마다 유틸리티 코드를 적는다. **점 하나에 몰지 않는다** - 자리를 모른다."""
    import ezdxf

    by_no = {s.room_no: s for s in shapes}
    n = 0
    for p in res.points:
        if not p.codes:
            continue
        s = by_no.get(p.room_no)
        if not s:
            continue
        xs = [q[0] for q in s.polygon]
        ys = [q[1] for q in s.polygon]
        cx = sum(xs) / len(xs)
        cy = min(ys) + (max(ys) - min(ys)) * 0.22
        msp.add_text("/".join(p.codes), height=170.0,
                     dxfattribs={"layer": layer}).set_placement(
            (cx, cy), align=ezdxf.enums.TextEntityAlignment.CENTER)
        n += 1
    return n
