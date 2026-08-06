"""개념설계 질의서(docx) -> **PlanSpec** 방 목록. 모듈 1 첫 조각. 신규 (2026-07-30).

## 이 표는 LLM 이 필요 없다

발주처 구축계획서의 모듈 ①은 "LLM 파서 엔진"이다. 그런데 실제 질의서를 열어 보니
방 목록이 **표**로 들어 있다.

    No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고
       | 탈의 | 칭량탈의실 | ● | ● | CNC | 남,여 통합 Cabinet 수량:4ea
       | 칭량 | 칭량실     | ● | ● | D   | 칭량부스 칭량부스 수량:1ea
       | 칭량 | 칭량전 보관실| ● | ● | D   | 보관량:6개(110x110)

표는 **결정적으로 파싱된다.** LLM 을 쓰면 같은 입력에 다른 답이 나올 수 있고 비용도 든다.
재현성이 이 저장소의 절대 원칙이다(가이드라인 A.2-3).

**LLM 은 표가 아닌 자유서술에 쓴다** - 그건 다음 조각이다. 여기서는 표를 다룬다.

## 무엇을 뽑나

    실명, 공정, 청정도, 필요 여부, 확인 여부, 비고 원문
    비고에서 더 뽑는 것: 수용인원 / 장비수량 / 보관량 / 캐비닛·신발장 수 / 남녀공용 여부

`비고` 칸의 키를 세어 보니 이렇다(질의서 1건 기준).

    장비수량 14 / 인원수 9 / 수량 5 / 보관량 2 / 보관수량 2 / 부품보관실 2 / 신발장 2

## 하지 않는 것

- **`청정도` 칸이 `-` 면 등급을 만들지 않는다.** 샤워실이 `-` 로 되어 있다.
  비어 있는 것은 비어 있는 것이다. CNC 로 채우면 없는 정보를 만든다.
- `필요` 나 `확인` 이 안 찍힌 행은 **`needed=False` 로 남기고 버리지 않는다.**
  발주처가 나중에 켤 수 있고, 지운 행은 되살릴 수 없다.
- 방 이름을 정규화하지 않는다. `탈의실(여)` 를 `탈의실` 로 바꾸면 남녀 구분이 사라진다.
- **같은 이름이 여러 번 나오는 것을 합치지 않는다.** 질의서에 `탈의실(여)` 가
  탈의 공정과 샤워 공정에 각각 있다. 서로 다른 방이다.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# 표 헤더. 이 줄을 만나면 그 아래가 방 목록이다.
HEADER_KEYS = ("공정", "실명", "청정도")
# 체크 표시. 질의서가 쓰는 문자들
CHECKED = ("●", "○", "V", "v", "O", "o", "X", "x", "√", "✓", "체크")
# `필요`/`확인` 칸에서 **비었다**고 볼 값
BLANK = ("", "-", "–", "—", "N/A", "n/a", "해당없음")

_NUM = r"(\d[\d,]*)"
BIGO_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("capacity_persons", re.compile(r"인원\s*수?\s*[:：]?\s*" + _NUM)),
    ("equipment_count", re.compile(r"장비\s*수량\s*[:：]?\s*" + _NUM)),
    ("cabinet_count", re.compile(r"(?:Cabinet|캐비닛|신발장)\s*(?:수량)?\s*[:：]?\s*"
                                 + _NUM, re.I)),
    ("storage_count", re.compile(r"보관\s*(?:량|수량)\s*[:：]?\s*" + _NUM)),
]
# 위 어느 것에도 안 걸렸을 때만 쓰는 마지막 패턴.
#   `Cabinet 수량:4ea` 는 `cabinet_count=4` 인데 `수량` 도 걸려 `item_count=4` 가
#   같이 붙었다. **같은 숫자를 두 칸에 넣으면 나중에 어느 쪽을 믿을지 모른다.**
FALLBACK_COUNT = re.compile(r"수량\s*[:：]?\s*" + _NUM)
# **인원을 남녀로 나눠 적는다.** 실제 질의서(지엘라파, 2025-08-11)가 이렇게 쓴다.
#
#     인원수:남(10), 여(20)
#     인원수 신발장:남(10), 여(20)
#
# `인원\s*수?\s*[:：]?\s*(\d...)` 는 콜론 뒤에 바로 숫자를 기대해서 **통째로 버렸다.**
# 예외도 안 나고 0 도 아니고 그냥 칸이 안 생긴다 - 갱의실 규모 산정 근거를 잃는다.
#
# **합쳐서 하나로 담지 않는다.** 남녀 분리 여부가 갱의실을 둘로 나눌지를 정한다
# (1068 평면도 Remark: "면적이 협소하여서 ... 갱의실의 남녀구분이 반영되지 않았음").
# `capacity_persons` 에 합을 넣되 `capacity_male` / `capacity_female` 을 같이 남긴다.
PERSONS_MF = re.compile(
    r"인원\s*수?[^:：\n]{0,8}[:：]\s*"
    r"남\s*[(\[]?\s*(\d{1,4})\s*[)\]]?\s*[,·/]?\s*"
    r"여\s*[(\[]?\s*(\d{1,4})\s*[)\]]?")
# 천장고. **단위가 섞여 있다** - 질의서는 `2.7m`, 도면은 `(4.5m)` 나 `2700`.
#   미터로 통일해 담되, 판단은 하나뿐이다: **4 보다 작으면 m, 크면 mm.**
#   GMP 청정실 천장고가 4m 를 넘는 일은 드물고, 2700mm 를 2700m 로 읽을 일은 없다.
CEILING = re.compile(r"천장\s*고?\s*[:：]?\s*(\d+(?:[.,]\d+)?)\s*(mm|m|M)?")
# 보관 규격 `(110x110)` `1100x1100`
SIZE = re.compile(r"\(?(\d{2,4})\s*[xX×]\s*(\d{2,4})\)?")
UNISEX = re.compile(r"남\s*[,·/]?\s*여\s*통합|남녀\s*통합|통합")
# 실명이 남실인지 여실인지. `탈의실(남)` `갱의실(여)` `여자탈의실` `남 갱의실`.
#   **`남녀`, `남.여`, `남,여` 는 통합이지 한쪽이 아니다** - 먼저 걸러야 한다
_BOTH = re.compile(r"남\s*[.,·/]?\s*여|여\s*[.,·/]?\s*남|남녀")
_MALE = re.compile(r"남(?:자|성)?")
_FEMALE = re.compile(r"여(?:자|성)?")


def _norm_gender(name: str) -> str | None:
    """실명 -> `male` | `female` | None(모름·통합).

    **모르면 None 이다.** 짐작으로 한쪽을 고르면 그 방 인원이 통째로 틀린다.
    """
    n = (name or "").replace(" ", "")
    if not n or _BOTH.search(n):
        return None
    if _FEMALE.search(n):
        return "female"
    if _MALE.search(n):
        return "male"
    return None


# 층. `1층` `2F` `B1` `지하1층` `지상 3 층`.
#   **`1층` 이 기본값이 아니다.** 못 읽으면 `None` 이다 - 실제 시설은 2~5층인데
#   1층으로 채우면 모든 방이 한 층에 있는 것으로 배치되고 그게 조용히 틀린다
FLOOR = re.compile(
    r"(?:^|[\s(\[|])(지하\s*(\d{1,2})\s*층|B\s?(\d{1,2})\b"
    r"|지상\s*(\d{1,2})\s*층|(\d{1,2})\s*층|(\d{1,2})\s?F\b)", re.I)


def parse_floor(text: str) -> str | None:
    """`1층` `B1` `2F` -> `1F` `B1` `2F`. **못 읽으면 None.**

    표기를 하나로 모으되 지하는 `B` 를 붙여 남긴다 - 지하 1층과 지상 1층을
    같게 만들면 피난 거리도 방화구획도 전부 틀린다.
    """
    if not text:
        return None
    m = FLOOR.search(text)
    if not m:
        return None
    under1, under2, up1, plain, f = m.group(2), m.group(3), m.group(4), \
        m.group(5), m.group(6)
    if under1 or under2:
        return f"B{int(under1 or under2)}"
    n = up1 or plain or f
    return f"{int(n)}F" if n else None

# --- 온습도·차압 -------------------------------------------------------------
# **공정조건과 디자인조건은 다른 값이다.** 864/1068 이 둘을 나란히 적어 놓았다.
#
#     온도  공정 18~24℃   디자인 21±2℃
#     습도  공정 45~65%    디자인 55±10%
#
# 공정조건은 **허용 범위**(이 안이면 합격)이고 디자인조건은 **설정점**(여기를 맞춘다).
# 둘을 한 칸에 담으면 나중에 어느 쪽을 검증에 쓸지 모른다. 그래서 따로 담는다.
_DEG = r"(?:℃|도|°C|C)"
TEMP_RANGE = re.compile(r"(-?\d{1,2}(?:\.\d)?)\s*[~〜\-–]\s*(-?\d{1,2}(?:\.\d)?)"
                        r"\s*" + _DEG)
TEMP_SETPOINT = re.compile(r"(-?\d{1,2}(?:\.\d)?)\s*±\s*(\d{1,2}(?:\.\d)?)"
                           r"\s*" + _DEG)
# **맨 `%` 는 습도가 아닐 수 있다.** 여유율·가동률도 `%` 다.
#   `RH` 가 붙었거나 `습도` 라는 말이 앞에 있을 때만 습도로 본다.
_RH = r"(?:\s*%\s*(?:RH|R\.H\.?)?)"
HUM_RANGE = re.compile(r"(\d{1,3})\s*[~〜\-–]\s*(\d{1,3})" + _RH, re.I)
HUM_SETPOINT = re.compile(r"(\d{1,3})\s*±\s*(\d{1,3})" + _RH, re.I)
HUM_WORD = re.compile(r"습도|R\.?H", re.I)
RH_MARK = re.compile(r"%\s*(?:RH|R\.H\.?)", re.I)
# 차압. `15Pa` `+15Pa` `차압 12.5Pa` `1.5mmAq`.
#   **부호는 방향이지 크기가 아니다** - `-15Pa` 는 음압실이라는 뜻이다
PRESSURE = re.compile(r"([+\-]?)\s*(\d{1,3}(?:\.\d)?)\s*(Pa|pa|PA|mmAq|mmaq)")
# `10~15Pa` 처럼 **범위로 준다.** PRES-002 의 `diff_grade_pa` 가 바로 이 모양이다
PRESSURE_RANGE = re.compile(r"(\d{1,3}(?:\.\d)?)\s*[~〜]\s*(\d{1,3}(?:\.\d)?)"
                            r"\s*(Pa|pa|PA)")
# 폭 없이 값만 주는 경우. `습도 50%RH` `온도 22℃`. **폭을 0 으로 지어내지 않는다**
TEMP_ONE = re.compile(r"(-?\d{1,2}(?:\.\d)?)\s*" + _DEG)
HUM_ONE = re.compile(r"(\d{1,3})" + _RH, re.I)


@dataclass
class SpecRoom:
    """질의서 한 행 = 방 하나."""
    name: str
    process: str = ""
    grade: str | None = None
    needed: bool = False
    confirmed: bool = False
    remark: str = ""
    section: str = ""            # 어느 표에서 왔나(정제공정 / 캡슐공정 / 포장 …)
    floor: str | None = None     # 몇 층인가. **모르면 None** - 1층으로 채우지 않는다
    attrs: dict = field(default_factory=dict)


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.split("|")]


def _is_checked(v: str) -> bool:
    s = (v or "").strip()
    if s in BLANK:
        return False
    return any(c in s for c in CHECKED)


def _grade(v: str) -> str | None:
    """`청정도` 칸. **비었으면 None** 이다. 만들지 않는다."""
    s = (v or "").strip().upper().replace("GRADE", "").strip()
    if s in [b.upper() for b in BLANK]:
        return None
    m = re.match(r"^([A-H]|CNC|NC|UC)$", s)
    return m.group(1) if m else None


def parse_remark(remark: str, name: str = "") -> dict:
    """비고에서 숫자 속성을 뽑는다. 못 뽑으면 넣지 않는다(0 으로 채우지 않는다).

    `name`(실명)을 받는 이유가 있다. 비고가 **남녀 값을 한 줄에 같이** 적는데
    그 줄이 남실·여실 두 행에 똑같이 붙는다. 이름이 어느 쪽인지 말해 준다.
    """
    out: dict = {}
    if not remark:
        return out
    # **남녀 분리 표기를 먼저 본다.** 뒤의 `인원수` 패턴은 콜론 뒤 숫자만 보므로
    #   `인원수:남(10), 여(20)` 을 통째로 버린다. 순서가 중요하다
    m = PERSONS_MF.search(remark)
    if m:
        male, female = int(m.group(1)), int(m.group(2))
        out["capacity_male"] = male
        out["capacity_female"] = female
        # **합치면 안 된다.** 같은 비고가 `탈의실(남)` 과 `탈의실(여)` 두 행에
        #   똑같이 붙는다. 합을 넣으면 두 방이 각각 30명이 돼 **총원이 두 배**가 된다.
        #   실명이 어느 쪽인지 말해 주므로 그것을 쓴다.
        #   남녀 표시가 없는 방(통합실)일 때만 합을 쓴다 - 그때는 둘 다 그 방에 든다
        n = _norm_gender(name)
        if n == "female":
            out["capacity_persons"] = female
        elif n == "male":
            out["capacity_persons"] = male
        else:
            out["capacity_persons"] = male + female
            out["capacity_note"] = "실명에 남녀 표시가 없어 **합**으로 넣었다"
    for key, pat in BIGO_PATTERNS:
        if key in out:
            continue
        m = pat.search(remark)
        if m:
            out[key] = int(m.group(1).replace(",", ""))
    if not any(k.endswith("_count") for k in out):
        m = FALLBACK_COUNT.search(remark)
        if m:
            out["item_count"] = int(m.group(1).replace(",", ""))
    m = SIZE.search(remark)
    if m:
        out["unit_size_mm"] = f"{m.group(1)}x{m.group(2)}"
    if UNISEX.search(remark):
        out["unisex"] = True
    m = CEILING.search(remark)
    if m:
        # **쉼표는 천 단위 구분이지 소수점이 아니다.** `2,700mm` 를 `2.700mm`
        #   으로 읽어 0.0027m 을 만들었다. 한국 문서에서 소수점은 늘 점이다
        v = float(m.group(1).replace(",", ""))
        unit = (m.group(2) or "").lower()
        # 단위를 안 적어 준 경우가 실제로 많다. **수의 크기로 가른다**
        if unit == "mm" or (not unit and v >= 4.0):
            v /= 1000.0
        out["ceiling_height_m"] = round(v, 2)
    out.update(parse_conditions(remark))
    return out


def parse_conditions(text: str) -> dict:
    """온습도·차압. **공정조건(범위)과 디자인조건(설정점)을 따로 담는다.**

    지금까지 온습도는 `AHU_CONDITIONS` 에 우리가 넣은 **한 설계사의 값**이었다.
    질의서가 적어 주면 그것이 이긴다 - 추정이 발주처 값으로 바뀐다.

    조심한 것.

    - `18~24℃` 는 **합격 범위**, `21±2℃` 는 **맞출 설정점**이다. 한 칸에 담으면
      나중에 무엇으로 검증할지 모른다.
    - 맨 `%` 를 습도로 보지 않는다. 여유율도 가동률도 `%` 다. `RH` 가 붙었거나
      같은 문장에 `습도` 가 있을 때만 습도로 읽는다.
    - 차압의 부호는 **방향**이다. `-15Pa` 를 절댓값으로 만들면 음압실이 양압실이 된다.
    """
    out: dict = {}
    if not text:
        return out

    m = TEMP_RANGE.search(text)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        if lo <= hi:
            out["temp_process_c"] = [lo, hi]
    m = TEMP_SETPOINT.search(text)
    if m:
        out["temp_design_c"] = [float(m.group(1)), float(m.group(2))]
    elif "temp_process_c" not in out:
        m = TEMP_ONE.search(text)
        if m:
            # **폭을 0 으로 채우지 않는다.** 허용폭을 안 준 것이지 0 인 것이 아니다
            out["temp_setpoint_c"] = float(m.group(1))

    # 습도로 볼 수 있을 때만 본다
    if HUM_WORD.search(text) or RH_MARK.search(text):
        m = HUM_RANGE.search(text)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            if lo <= hi <= 100:
                out["humidity_process_pct"] = [lo, hi]
        m = HUM_SETPOINT.search(text)
        if m:
            out["humidity_design_pct"] = [int(m.group(1)), int(m.group(2))]
        elif "humidity_process_pct" not in out:
            m = HUM_ONE.search(text)
            if m and int(m.group(1)) <= 100:
                out["humidity_setpoint_pct"] = int(m.group(1))

    m = PRESSURE_RANGE.search(text)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        if lo <= hi:
            out["pressure_range_pa"] = [lo, hi]
        return out
    m = PRESSURE.search(text)
    if m:
        v = float(m.group(2))
        if m.group(3).lower() == "mmaq":
            v *= 9.80665                     # 1 mmAq = 9.80665 Pa
        if m.group(1) == "-":
            v = -v                           # **부호는 방향이다**
        out["pressure_pa"] = round(v, 1)
    return out


def parse_text(text: str) -> list[SpecRoom]:
    """질의서 텍스트(docx 를 텍스트로 뽑은 것)에서 방 목록을 만든다.

    표 헤더(`공정`·`실명`·`청정도` 가 한 줄에 있는 것)를 만나면 그 아래를 방 행으로 읽는다.
    헤더가 다시 나오거나 파이프가 없는 줄이 나오면 표가 끝난 것으로 본다.

    ## 구역 이름을 어떻게 붙이나 (첫 판이 틀렸다)

    첫 판은 "가장 최근에 본 `제조공정별 Room List (…)` 제목"을 구역으로 썼다.
    그랬더니 **방 60개가 전부 `캡슐공정`** 이 됐다. 질의서는 제목을 앞에 몰아 놓고
    (14~23줄) 표를 뒤에 놓기 때문이다(29줄부터).

        14  제조공정별 Room List (정제공정)
        17  제조공정별 Room List (캡슐공정)
        35  [표 2]   <- 정제공정 방 목록
        96  [표 4]   <- 캡슐공정 방 목록

    -> 제목을 **미리 모아 두고**, 방 표(헤더 줄)를 만날 때마다 **순서대로** 붙인다.
       표 안의 병합 소제목(`포장(정제 및 캡슐)`)은 그 표 안에서만 덮어쓴다.
    """
    # 제목을 미리 모은다
    titles = re.findall(r"^\s*제조공정별 Room List\s*\((.+?)\)\s*$",
                        text, re.M)
    # 목차에도 같은 줄이 있어 중복된다. 순서를 지키며 중복만 없앤다
    seen_t: list[str] = []
    for t in titles:
        t = t.strip()
        if t not in seen_t:
            seen_t.append(t)

    rooms: list[SpecRoom] = []
    section = ""
    pending_subtitle = ""       # 헤더 바로 위의 병합 소제목
    table_no = 0
    in_table = False
    idx = {}
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        cells = _cells(line)
        if len(cells) < 3:
            in_table = False
            continue
        if all(any(k == c for c in cells) for k in HEADER_KEYS):
            in_table = True
            idx = {c: i for i, c in enumerate(cells)}
            # **소제목이 헤더 바로 위에 있으면 그것이 구역 이름이다.**
            #   질의서 표 3 이 그렇다:
            #       [표 3]
            #       포장(정제 및 캡슐) | 포장(정제 및 캡슐) | …   <- 병합 소제목
            #       No | 공정 | 실명 | 필요 | 확인 | 청정도 | 비고  <- 헤더
            #   첫 판은 헤더에서 순번 제목(`캡슐공정`)으로 덮어써서
            #   **포장 11실이 캡슐공정으로 들어갔다.** 제목 순서(정제·캡슐)와
            #   표 순서(정제·포장·캡슐)가 다르기 때문이다.
            #   소제목이 있으면 순번 제목을 **쓰지 않고 아껴 둔다.**
            if pending_subtitle:
                section = pending_subtitle
                pending_subtitle = ""
            else:
                section = (seen_t[table_no] if table_no < len(seen_t)
                           else f"표{table_no + 1}")
                table_no += 1
            continue
        # 같은 값이 모든 칸에 반복되는 줄은 **병합된 소제목**이다(표 3, 5, 6 이 그렇다).
        #   [주의] 이 판정은 `in_table` 검사보다 **먼저** 와야 한다.
        #     `[표 3]` 줄에는 파이프가 없어 그 앞에서 `in_table=False` 가 된다.
        #     그러면 바로 아래 소제목 줄이 `if not in_table: continue` 에 걸려 버려진다.
        #     그것 때문에 포장 11실이 계속 `캡슐공정` 으로 들어갔다.
        vals = [c for c in cells if c]
        if vals and len(set(vals)) == 1 and len(vals) >= 3:
            section = vals[0]
            pending_subtitle = vals[0]   # 바로 아래 헤더가 이것을 쓰게 한다
            continue
        if not in_table:
            continue
        name = cells[idx["실명"]] if idx.get("실명", -1) < len(cells) else ""
        if not name or name in BLANK:
            continue
        rooms.append(SpecRoom(
            name=name,
            process=(cells[idx["공정"]] if idx.get("공정", 99) < len(cells)
                     else ""),
            grade=_grade(cells[idx["청정도"]]
                         if idx.get("청정도", 99) < len(cells) else ""),
            needed=_is_checked(cells[idx["필요"]]
                               if idx.get("필요", 99) < len(cells) else ""),
            confirmed=_is_checked(cells[idx["확인"]]
                                  if idx.get("확인", 99) < len(cells) else ""),
            remark=(cells[idx["비고"]] if idx.get("비고", 99) < len(cells)
                    else ""),
            section=section,
            # 층은 **비고에 있으면 비고, 없으면 소제목**에서 읽는다.
            #   질의서가 `3층 제조부` 처럼 층을 표 제목에 두는 경우가 있다.
            #   둘 다 없으면 `None` 이다 - 1층으로 채우면 실제 2~5층 시설이
            #   한 층으로 배치되고 피난거리·방화구획이 통째로 틀린다
            floor=(parse_floor(cells[idx["비고"]]
                               if idx.get("비고", 99) < len(cells) else "")
                   or parse_floor(section)),
            # **실명을 같이 넘긴다.** 비고가 남녀 값을 한 줄에 적고 그 줄이
            #   남실·여실 두 행에 똑같이 붙는다 - 이름이 어느 쪽인지 말해 준다
            attrs=parse_remark(cells[idx["비고"]]
                               if idx.get("비고", 99) < len(cells) else "",
                               cells[idx["실명"]]
                               if idx.get("실명", 99) < len(cells) else ""),
        ))
    return rooms


def to_planspec(rooms: list[SpecRoom], project: str = "") -> dict:
    """PlanSpec JSON. **판정에 쓸 값과 원문을 같이 담는다.**

    `needed=False` 인 행도 담는다. 지운 행은 되살릴 수 없다.
    """
    return {
        "project": project,
        "source": "questionnaire",
        "room_count": len(rooms),
        "needed_count": sum(1 for r in rooms if r.needed),
        "graded_count": sum(1 for r in rooms if r.grade),
        "rooms": [
            {
                "name": r.name, "process": r.process, "section": r.section,
                "grade": r.grade, "needed": r.needed, "confirmed": r.confirmed,
                "remark": r.remark, **r.attrs,
            }
            for r in rooms
        ],
    }
