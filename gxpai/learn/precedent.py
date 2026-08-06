"""**실제 도면에서 관례를 배운다.** 모듈 ⑤ 첫 조각. 신규 (2026-07-31).

## 규칙은 법을 알지만 관례를 모른다

지금 배치기는 법규와 규칙만 본다. 그래서 "틀리지 않은" 도면은 만들지만
"이 바닥에서 그렇게 안 하는" 도면도 만든다. 예를 들어 이런 것들.

    탈의실은 보통 어느 등급인가        규칙에 없다. 도면 20개를 보면 안다
    D 구역과 CNC 구역 사이엔 뭘 두나    범례에 있지만 시설마다 고른 것이 다르다
    세탁실은 청정구역 안인가 밖인가     법에 없다. 관행이다

도면 602장에서 뽑아 둔 **방이름 - 등급** 6,601건이 이미 있다. 이것으로
"남들은 이렇게 했다"를 답할 수 있다.

## [원칙] 다수결로 정답을 정하지 않는다

**이 모듈은 값을 고르지 않는다. 분포를 보여 준다.**

    탈의실   CNC 6개 시설 / D 2개 시설 / NC 1개 시설

여기서 우리가 CNC 를 골라 도면에 찍으면, 근거는 "9개 중 6개"뿐인데 도면에는
확정된 값처럼 보인다. 그건 [[inferences-are-provisional]] 위반이다.
**고르는 것은 발주처고, 우리는 재료를 준다.**

## [함정 1] 행을 세면 큰 시설이 이긴다

한 시설 도면에 `갱의실` 라벨이 40번 나오고 다른 시설엔 2번 나온다.
행으로 세면 앞 시설 하나가 나머지 전부를 이긴다. **시설 수로 센다.**
같은 시설 안에서 여러 번 나온 것은 한 표다.

## [함정 2] 우리가 만든 도면을 우리가 배우면 안 된다

생성 결과가 코퍼스에 섞이면 우리 추정이 근거로 승격된다. 한 바퀴만 돌아도
"제안값"이 "20개 시설의 관례"로 둔갑한다. **`artifacts/` 밑의 것은 안 넣는다** -
`build_corpus` 가 출처를 기록하고 `Corpus.generated` 로 표시한다.

## [함정 3] 안 맞는 것이 잡음이 아니다

같은 이름인데 시설마다 등급이 다르면, 그건 **등급이 이름 말고 다른 것에
달려 있다**는 신호다(제형·무균 여부). 평균 내서 지우면 그 신호가 사라진다.
`disagreement` 로 남긴다 - 이런 방일수록 발주처에 먼저 물어야 한다.

## 이건 임베딩 RAG 가 아니다

문장을 벡터로 만들어 비슷한 것을 찾는 방식은 **왜 그 답이 나왔는지 못 말한다.**
등급·차압 같은 값은 "몇 개 시설이 그랬나"가 곧 근거다. 그래서 여기서는
**세는 방식**을 쓴다 - API 키도 필요 없고 같은 입력에 같은 답이 나온다.
자유서술을 찾아야 할 때(설계 지침서 문단 등) 임베딩을 얹는 것은 그다음이다.

## 숫자값(차압·천장고·환기횟수)은 등급과 다르다 (2026-07-31 확장)

등급은 `CNC` 냐 `D` 냐로 같고 다름이 끝난다. 숫자는 안 그렇다. 아래 판단을
내렸다. **판단이지 정답이 아니다** - 근거를 각 상수 옆에 적어 두었다.

    구간으로 안 묶는다      실제 분포가 이미 이산적이다. 12.5/25/37.5/50/62.5 계열과
                            15/30/45/60 계열이 따로 있다 - 설계사마다 쓰는 계단이
                            다르다는 뜻이다. 우리가 구간을 씌우면 그 구분이 지워진다
    평균을 안 낸다          (12.5+15)/2 = 13.75 는 **어느 시설도 쓴 적 없는 값**이다.
                            중앙값을 쓰되 짝수 개일 때 보간하지 않는다
                            (`statistics.median` 은 보간한다. 그래서 안 쓴다)
    퍼짐으로 합의를 본다    값이 12.5 와 15 로 갈렸다고 "시설마다 다르다"고 하면
                            숫자는 죄다 충돌이 된다. **폭이 좁으면 같은 관행**으로 본다
    부호는 방향이다         `-15` 와 `+15` 는 가까운 값이 아니라 반대 설계다.
                            음압실과 양압실이 섞이면 무조건 충돌로 올린다
    말이 안 되는 값은 뺀다  천장고 0.15m, 환기 0회/h 는 관찰이 아니라 오독이다.
                            등급을 `GRADES` 로 걸렀듯 숫자는 범위로 거른다.
                            **뺀 건수는 세어서 적는다** - 조용히 사라지면 안 된다

## 시설을 못 가르면 그 행은 안 쓴다

추출 표에 따라 시설 칸이 `dxf` `PDF` 같은 **총칭 폴더명**으로 들어온다. 실제로
`01_내용고형제_A/dxf` 와 `14_내용고형제_C/dxf` 두 시설이 같은 `dxf` 로 뭉쳐
있었다. 그대로 세면 **두 시설이 한 표가 되고 값 충돌이 시설 내 충돌로 둔갑한다.**
경로가 있으면 뒤에서부터 올라가 진짜 시설 폴더를 찾고(`facility_from_path`),
못 찾으면 **버린다.** 버린 건수는 `Corpus.no_facility` 에 남는다.
"""
from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

# 방 이름에 붙은 번호. `집진기실 (4103)` `갱의실(남) 202-1` `D-101 탈의실`
ROOM_NO = re.compile(r"[\(\[]?\b[A-Z]?\d{2,4}(?:-\d{1,2})?\b[\)\]]?")
# 남녀 구분은 **지우지 않는다.** 지우면 두 방이 한 방이 된다
KEEP = ("(남)", "(여)", "(남,여)", "(남여)")
GRADES = ("A", "B", "C", "D", "E", "F", "G", "CNC", "NC")
# 시설이 이보다 적으면 **관례가 아니라 사례다**
MIN_FACILITIES = 3

# 층 표기가 이름 앞에 붙는다. `3F NC 복도`
FLOOR_PREFIX = re.compile(r"^(?:B\d|\d{1,2})\s*F\b\s*", re.I)
# 등급이 이름 앞에 붙는다. `NC 계단실` `CNC세탁실` `Grade D 복도`
#   **A~G 낱글자는 안 뗀다.** `D` 를 떼면 `D동 창고` 가 `동 창고` 가 되고,
#   `C` 를 떼면 `C-라인 포장실` 이 망가진다. 뗄 만큼 확실한 것은 `CNC` 와 `NC` 다
GRADE_PREFIX = re.compile(r"^(?:GRADE\s*)?(CNC|NC)\s*(?=\S)", re.I)
# 범례·주기 문장이 방 이름으로 섞여 들어온다.
#   `NC구역과 접한 Grade D구역의 완충구역` 은 방이 아니라 설명이다
#   **`구역` 이라는 낱말만으로 거르면 진짜 방을 버린다.** `충전구역복도`
#   `검사구역 복도` `오염구역` `공정개발구역` 이 통째로 탈락하고 있었다(개구부
#   귀속에서 100건 넘게). 문장과 방 이름을 가르는 것은 낱말이 아니라 **조사**다 -
#   범례 원문은 `구역**과** 접한` `구역**의** 완충구역` 처럼 조사가 붙는다.
#   `충전실` 이 `전실` 을 품는 것과 같은 함정이다. 자리를 봐야 한다
#   `\b` 를 쓰면 안 된다. 한글은 전부 `\w` 라 낱말 경계가 안 생겨
#   `구역의완충구역` 이 그냥 통과했다(공백을 지운 뒤 드러났다)
SENTENCE_MARK = re.compile(
    r"구역\s*(?:과|와|의|은|는|이|가|에|을|를)|"
    r"하여야|한다|이며|경우|기준|참조|단,|※|\*")
MAX_NAME_LEN = 14
# 영문 방 이름은 낱말이 길다. `Waste Storage Room` 이 18자다
MAX_NAME_LEN_LATIN = 30

# 설비 번호를 시설로 착각하면 **한 시설이 여러 시설로 부풀려진다.**
#   `AHU_청정도관리기준.csv` 의 `AHU` 칸을 시설로 줬더니 한 건물이 9시설이 됐다.
#   `AHU-201` `EF-104` `REF-101` 처럼 생긴 값이 대부분이면 시설 칸이 아니다
EQUIP_ID = re.compile(r"^[A-Z]{2,4}[-_ ]?\d{2,4}$", re.I)

# 도면 시트 이름을 시설로 착각하는 것도 같은 병이다. `가나_방표.csv` 의 `도면` 칸을
#   시설로 줬더니 **한 건물의 도면 7장이 7개 시설**이 됐다. `2.7m 7곳` 이 나왔는데
#   실은 한 곳이다. 설비 번호 패턴으로는 안 걸려서 따로 본다
SHEET_NAME = re.compile(
    r"\b(plan|layout|section|elevation|detail)\b|평면도|단면도|입면도|배치도|"
    r"구분도|계통도|위치도|\.(dxf|dwg|pdf)$", re.I)

# --- 숫자값 ------------------------------------------------------------------
# 다루는 숫자 키. `grade` 만 범주값이다
NUMERIC_KEYS = ("pressure", "ceiling", "ach")
UNIT = {"pressure": "Pa", "ceiling": "m", "ach": "회/h"}
LABEL = {"grade": "등급", "pressure": "차압", "ceiling": "천장고",
         "ach": "환기횟수"}

# 값 하나만 든 칸을 읽는다. **문장에서 숫자를 주워 오지 않는다** -
#   `fullmatch` 라서 `천장고는 2700 이상` 같은 문장은 통째로 탈락한다.
#   추출 표의 값 칸은 이미 값만 들어 있고, 문장이 섞였다면 그건 추출 쪽 버그다
NUMBER = re.compile(
    r"\(?\s*([+-]?)\s*(\d[\d,]*(?:\.\d+)?)\s*"
    r"(mm|m|cm|pa|mmaq|mmag|회\s*/?\s*h|ach|/h)?\s*\)?", re.I)
# 1 mmAq = 9.80665 Pa. 옛 도면이 mmAq 로 적는다 - `1.5mmAq` 는 14.7Pa 다
MMAQ_TO_PA = 9.80665

# **말이 되는 범위.** 밖은 관찰이 아니라 오독으로 본다
#   차압  ±100Pa: 실측 최대가 70Pa 였다. 100 을 넘으면 문이 안 열린다
#   천장고 2.0~8.0m: 사람이 서는 방의 천장이 2.0m 아래일 수 없다. 실제 데이터에
#     1981·1854·1015 가 천장고 칸에 들어와 있었는데 이건 천장고가 아니라
#     설비·창호 높이 치수다. 위쪽은 창고·기계실 때문에 8.0m 까지 열어 둔다
#   환기 1~700회/h: A 급 층류구역을 600회/h 로 적는 관행이 있어 위를 700 까지 뒀다.
#     0 은 뺀다 - 환기 0회는 청정실이 아니라 값이 안 적힌 칸이다
#     (차압 0 은 다르다. **0Pa 는 기준방이라는 관찰이다** - 그래서 안 뺀다)
PLAUSIBLE = {"pressure": (-100.0, 100.0), "ceiling": (2.0, 8.0),
             "ach": (1.0, 700.0)}

# **얼마나 벌어지면 다른 관행인가.** 그냥 정한 값이다. 근거는 이 정도다.
#   차압 5Pa: 현장 관리 폭이 보통 ±5Pa 다. 12.5 와 15 는 같은 관행으로 보고
#     12.5 와 25 는 다른 관행으로 본다 - 실제 계열 간격이 12.5 라 그 사이가 갈린다
#   천장고 0.2m: 2.7 과 3.0 은 **다른 결정**이다. 그 둘이 한 관행으로 묶이면
#     천장고 관례는 아무 말도 안 하는 셈이라 간격(0.3)보다 좁게 잡았다
#   환기 5회/h: 11/22/33/44 계열의 한 칸이 11 이라 그 절반쯤
#   **숫자를 바꾸면 관례 개수가 바뀐다.** 발주처와 맞출 값이지 진리가 아니다
TIGHT = {"pressure": 5.0, "ceiling": 0.2, "ach": 5.0}

# 시설 이름이 될 수 없는 폴더명. **총칭이거나 여러 시설을 담는 모음이다.**
#   `dxf` 하나에 서로 다른 프로젝트 두 개가 들어 있었다
GENERIC_DIR = {
    "dxf", "pdf", "cad", "acad", "out", "도면", "컨셉", "concept",
    "01. pdf", "02. pdf", "dwg", "bak", "temp", "tmp",
    "01_발주처도면", "0728 추가분", "90_임시작업", "quorate", "conc",
}


def _particles(word: str) -> tuple[str, str]:
    """한글 낱말 뒤에 붙일 (을/를, 이/가). **받침이 있으면 을·이.**

    `등급를`·`등급가` 가 산출물에 나왔다. 값 자체는 맞는데 문장이 어색하면
    발주처가 산출물 전체를 의심한다. 한글 음절 코드로 종성을 본다.
    """
    ch = (word or "")[-1:]
    if not ch or not ("가" <= ch <= "힣"):
        return "을", "이"          # 한글이 아니면 안전한 쪽
    has_final = (ord(ch) - 0xAC00) % 28 != 0
    return ("을", "이") if has_final else ("를", "가")


@dataclass(frozen=True)
class Observation:
    """도면 한 장에서 읽은 사실 하나. **어느 시설에서 왔는지가 핵심이다.**"""
    facility: str
    name: str              # 정규화한 방 이름
    raw_name: str          # 원문 그대로. 되짚을 수 있어야 한다
    key: str               # grade | pressure | ceiling | ach
    value: str
    source: str = ""       # 파일명


@dataclass
class Answer:
    """`ask` 의 답. **값 하나가 아니라 분포다.**"""
    name: str
    key: str
    counts: list[tuple[str, int]] = field(default_factory=list)   # (값, 시설수)
    facilities: dict = field(default_factory=dict)   # 값 -> [시설, ...]
    n_facilities: int = 0
    disagreement: bool = False
    within: list[str] = field(default_factory=list)   # 한 시설 안에서도 갈린 시설
    verdict: str = ""       # 사람이 읽을 한 줄
    # --- 숫자 키에서만 채운다 ---
    numeric: bool = False
    median: str = ""        # 시설 대표값의 중앙값. **평균이 아니다**
    low: str = ""
    high: str = ""
    tight: bool = False     # 시설끼리 값이 `TIGHT` 안쪽인가
    mixed_sign: bool = False   # 양압과 음압이 섞였나

    @property
    def top(self) -> str | None:
        """가장 많은 값. **이걸 도면에 그대로 찍으면 안 된다** - 참고다."""
        return self.counts[0][0] if self.counts else None

    @property
    def agreed(self) -> bool:
        """**관례 후보인가.** 등급은 값이 하나일 때, 숫자는 폭이 좁을 때다.

        숫자에 '값이 하나'를 요구하면 관례가 거의 안 남는다 - 12.5 와 15 를
        서로 다른 관행이라고 부르는 셈이라 뜻이 없다.
        """
        if not self.counts:
            return False
        if self.numeric:
            return self.tight and not self.within and not self.mixed_sign
        return not self.disagreement


@dataclass
class Corpus:
    obs: list[Observation] = field(default_factory=list)
    generated: list[str] = field(default_factory=list)  # 걸러낸 우리 산출물
    dropped: list[str] = field(default_factory=list)    # 방이 아니라 문장이던 것
    no_facility: list[str] = field(default_factory=list)  # 시설을 못 가른 것
    out_of_range: list[str] = field(default_factory=list)  # 범위 밖 숫자
    notes: list[str] = field(default_factory=list)

    def facilities(self) -> set:
        return {o.facility for o in self.obs}


# --- 숫자 읽기 ----------------------------------------------------------------

def facility_from_path(raw: str) -> str:
    """경로에서 시설 폴더를 고른다. **뒤에서부터 올라간다.**

    `.../01_발주처도면/01_내용고형제_A/dxf` 는 `01_내용고형제_A` 다. 맨 끝
    `dxf` 를 시설로 쓰면 다른 프로젝트의 `dxf` 와 한 시설이 된다 - 실제로
    두 시설이 그렇게 뭉쳐 있었다. **모음 폴더까지 올라가면 그때는 포기한다**
    (`01_발주처도면` 은 시설이 아니라 스무 시설이 든 상자다).
    """
    parts = [p.strip() for p in re.split(r"[\\/]+", raw or "") if p.strip()]
    for p in reversed(parts):
        if p.lower().rstrip(":") in GENERIC_DIR or re.fullmatch(r"[a-z]:", p, re.I):
            continue
        return p
    return ""


def _median_low(vals: list[float]) -> float:
    """**보간하지 않는 중앙값.** 짝수 개면 아래쪽 실측값을 그대로 쓴다.

    `statistics.median` 은 짝수 개일 때 두 값을 평균한다. 12.5 와 15 에서
    13.75 가 나오는데 그건 **어느 시설도 쓴 적 없는 값**이다.
    """
    s = sorted(vals)
    return s[(len(s) - 1) // 2]


def _fmt(v: float) -> str:
    """숫자를 값 이름으로. `15.0` 과 `15` 가 다른 값으로 세지면 안 된다."""
    if v == 0:
        return "0"
    return f"{v:.2f}".rstrip("0").rstrip(".")


def parse_number(key: str, raw: str) -> float | None:
    """값 칸 하나를 숫자로. **못 읽으면 None** - 0 으로 채우지 않는다.

    조심한 것.

    - `2,700` 의 쉼표는 천 단위다. 소수점으로 읽어 0.0027m 을 만든 적이 있다
      (`questionnaire.parse_remark` 에서 밟은 함정과 같다).
    - 천장고 단위가 섞인다. **4 보다 작으면 m, 크면 mm** 로 가른다 -
      `questionnaire.CEILING` 이 쓰는 판단과 같은 것이다. 따로 정하면
      두 모듈이 다른 답을 낸다.
    - 부호는 방향이다. `-15` 를 절댓값으로 만들면 음압실이 양압실이 된다.
    """
    s = (raw or "").strip()
    if not s:
        return None
    m = NUMBER.fullmatch(s)
    if not m:
        return None
    sign, body, unit = m.group(1), m.group(2).replace(",", ""), (m.group(3) or "")
    unit = unit.lower().replace(" ", "").replace("/", "")
    try:
        v = float(body)
    except ValueError:
        return None
    if sign == "-":
        v = -v
    if key == "ceiling":
        if unit == "cm":
            v /= 100.0
        elif unit == "mm" or (not unit and abs(v) >= 4.0):
            v /= 1000.0
        v = round(v, 2)
    elif key == "pressure":
        if unit in ("mmaq", "mmag"):
            v = round(v * MMAQ_TO_PA, 1)
        elif unit == "m":       # `15m` 는 차압이 아니다. 단위가 어긋난 칸이다
            return None
    elif key == "ach" and unit in ("mm", "m", "cm", "pa", "mmaq"):
        return None             # 환기 칸에 길이·압력 단위가 붙었으면 오독이다
    return v


def plausible(key: str, v: float) -> bool:
    lo, hi = PLAUSIBLE.get(key, (float("-inf"), float("inf")))
    return lo <= v <= hi


def canon(key: str, raw: str) -> str | None:
    """값 칸 -> 값 이름. 등급은 그대로, 숫자는 단위를 통일한 문자열."""
    if key not in NUMERIC_KEYS:
        v = (raw or "").strip().upper()
        return v if v in GRADES else None
    n = parse_number(key, raw)
    if n is None or not plausible(key, n):
        return None
    return _fmt(n)


def normalize(name: str) -> str:
    """방 이름에서 번호를 떼고 공백을 정리한다. **구분 표기는 남긴다.**

    `갱의실(남)` 을 `갱의실` 로 줄이면 남녀가 한 방이 된다. 번호만 떼고
    나머지는 건드리지 않는다.
    """
    s = (name or "").strip()
    holes = []
    for k in KEEP:                       # 지우면 안 되는 것을 잠시 뺀다
        while k in s:
            s = s.replace(k, f"\x00{len(holes)}\x00", 1)
            holes.append(k)
    s = ROOM_NO.sub(" ", s)
    for i, k in enumerate(holes):
        s = s.replace(f"\x00{i}\x00", k)
    s = re.sub(r"[\s_]+", " ", s).strip(" -_.")
    # 층·등급 접두를 뗀다. **떼지 않으면 `NC 계단실` 과 `계단실` 이 남남이 된다** -
    #   증거가 반으로 쪼개져서 관례가 관례로 안 보인다
    s = FLOOR_PREFIX.sub("", s).strip()
    s = GRADE_PREFIX.sub("", s).strip()
    # **공백을 통째로 지운다.** `화장실 (여)` 와 `화장실(여)` 가 남남이라
    #   76회 나온 방이 시설 1곳으로 세어지고 있었다. 한국어 방 이름은 공백으로
    #   뜻이 갈리지 않는다 - `칭량 실` 과 `칭량실` 은 같은 방이다.
    #   이것만으로 3곳 이상에서 나온 이름이 19 -> 23종이 됐다.
    #   `_occurs_unabsorbed` 와 `utility.utilities_for` 도 이미 공백을 지우고 본다
    return re.sub(r"[\s ]+", "", s).strip("-_.")


def is_room_name(name: str) -> bool:
    """방 이름인가, 아니면 범례·주기 문장인가.

    `NC구역과 접한 Grade D구역의 완충구역` 이 방 이름 칸에 들어와 있었다.
    이걸 방으로 세면 **한 시설의 범례 한 줄이 관례 목록에 오른다.**
    """
    s = (name or "").strip()
    if not s:
        return False
    if SENTENCE_MARK.search(s):
        return False
    # **영문 도면이 있다.** 한글만 받았더니 `가나_방표.csv` 368행 중 241행이
    #   조용히 사라졌다(`Waste Storage Room`, `Gowning Room`). 예외도 0건도
    #   아니어서 못 알아챘다 - 천장고 관찰이 2건으로 나와서 들켰다.
    #   영문은 낱말이 길어 길이 한도를 따로 둔다
    if re.search(r"[가-힣]", s):
        return len(s) <= MAX_NAME_LEN
    if re.search(r"[A-Za-z]", s):
        return len(s) <= MAX_NAME_LEN_LATIN
    return False


def build_corpus(rows, *, facility_key="시설", name_key="방이름",
                 value_key="등급", source_key="파일", key="grade",
                 facility_keys: tuple[str, ...] | None = None) -> Corpus:
    """추출 표 -> 코퍼스. **빈 값은 관찰이 아니다.**

    `등급` 칸이 비어 있는 행이 48,234개다. 이걸 관찰로 세면 "대부분 등급이
    없다"는 엉뚱한 관례가 나온다. 값이 있는 것만 넣는다.

    `facility_keys` 는 시설 칸 후보를 순서대로 준다. 표마다 시설이 `시설`
    이기도 `세트경로` 이기도 하다. **먼저 나온 것이 이긴다** - 경로가 더
    구체적이면 경로를 앞에 둔다.
    """
    cp = Corpus()
    seen_gen = set()
    cands = facility_keys or (facility_key,)
    for r in rows:
        raw_fac = next((v for v in ((r.get(k) or "").strip() for k in cands) if v),
                       "")
        raw_val = (r.get(value_key) or "").strip()
        nm = normalize(r.get(name_key) or "")
        src = (r.get(source_key) or "").strip()
        if not raw_fac or not nm or not raw_val:
            continue
        # **시설을 못 가르면 버린다.** 총칭 폴더명(`dxf`)을 시설로 쓰면 서로 다른
        #   프로젝트가 한 표로 뭉쳐 시설 수가 줄고 충돌이 시설 내 충돌로 보인다
        fac = facility_from_path(raw_fac)
        if not fac:
            cp.no_facility.append(raw_fac)
            continue
        val = canon(key, raw_val)
        if val is None:
            if key in NUMERIC_KEYS:
                # 숫자로는 읽혔는데 범위 밖인 것만 따로 센다. 아예 숫자가 아닌
                #   칸(`-`, `TBD`)은 원래 빈 값 취급이라 셀 것도 없다
                n = parse_number(key, raw_val)
                if n is not None:
                    cp.out_of_range.append(f"{raw_val}({nm})")
            continue
        if not is_room_name(nm):
            cp.dropped.append(nm)       # 범례·주기 문장. 버렸다고 적어 둔다
            continue
        # [함정 2] 우리 산출물은 안 배운다
        low = f"{src} {raw_fac}".lower().replace("\\", "/")
        if "artifacts/" in low or "_rehearsal" in low or low.startswith("out/"):
            if fac not in seen_gen:
                seen_gen.add(fac)
                cp.generated.append(fac)
            continue
        cp.obs.append(Observation(facility=fac, name=nm,
                                  raw_name=(r.get(name_key) or "").strip(),
                                  key=key, value=val, source=src))
    if cp.generated:
        cp.notes.append(
            f"**우리가 만든 도면 {len(cp.generated)}건을 뺐다**: "
            + ", ".join(cp.generated[:5])
            + ". 넣으면 우리 제안값이 '관례'로 둔갑한다")
    if cp.dropped:
        cp.notes.append(
            f"방 이름이 아니라 범례·주기 문장이던 것 {len(cp.dropped)}건을 뺐다. "
            "예: " + " / ".join(sorted(set(cp.dropped))[:3]))
    if cp.no_facility:
        cp.notes.append(
            f"**시설을 못 가른 {len(cp.no_facility)}건을 뺐다.** 시설 칸이 "
            + " / ".join(sorted(set(cp.no_facility))[:3])
            + " 처럼 총칭 폴더명이라 어느 프로젝트인지 모른다. 시설 단위로 못 세면 "
              "이 모듈은 뜻이 없다 - **적게 세는 쪽으로 틀렸다**")
    if cp.out_of_range:
        cp.notes.append(
            f"**말이 안 되는 숫자 {len(cp.out_of_range)}건을 뺐다**"
            f"({LABEL.get(key, key)} 허용 {PLAUSIBLE.get(key)}). 예: "
            + " / ".join(sorted(set(cp.out_of_range))[:5])
            + ". 오독으로 본 것이지 없는 값이 아니다")
    # **설비 번호를 시설로 준 것을 잡는다.** `AHU` 칸을 시설로 줬더니 건물 하나가
    #   9시설이 됐다. 예외도 0건도 아니라 못 알아챘다 - 시설 수만 조용히 부풀었다.
    #   막지는 않는다(우리가 시설 이름 규칙을 다 알지 못한다). **크게 적는다**
    facs = cp.facilities()
    for pat, what, why in (
        (EQUIP_ID, "설비 번호",
         "AHU·배기팬 번호를 시설로 세면 건물 하나가 여러 시설이 된다"),
        (SHEET_NAME, "도면 시트 이름",
         "같은 건물의 평면도·차압도·인터락도를 세 시설로 센다. "
         "실제로 `2.7m 7곳` 이 나왔는데 한 건물의 도면 7장이었다"),
    ):
        hit = [f for f in facs if pat.search(f)]
        if len(hit) >= max(2, len(facs) * 0.6):
            cp.notes.append(
                f"**시설 칸이 {what}으로 보인다**({', '.join(sorted(hit)[:3])}). "
                f"{why} - 그러면 '여러 시설이 다 그랬다'가 **거짓말이 된다**. "
                "시설 칸을 다시 골라라")
    cp.notes.append(f"시설 {len(cp.facilities())}곳에서 관찰 {len(cp.obs)}건")
    cp.notes.append(
        "**`시설` 은 도면 세트 번호다.** `921` 과 `922` 가 같은 프로젝트의 다른 "
        "세트일 수 있다 - 그러면 한 곳을 두 표로 세는 셈이라 시설 수가 부풀려진다. "
        "세트-프로젝트 대응표를 받으면 그때 묶는다. **지금은 부풀려진 쪽으로 "
        "치우쳐 있다고 알고 읽어야 한다**")
    return cp


def merge(*corpora: Corpus) -> Corpus:
    """표 여러 개를 한 코퍼스로. **한 값을 여러 표에서 뽑아 놓아서 필요하다.**

    같은 시설이 두 표에 다 있어도 시설 이름이 같으면 한 표다(`ask` 가 시설
    집합으로 센다). **그래서 시설 이름 표기가 어긋나면 안 된다** - `12. 주사제`
    와 `12_주사제` 는 여기서 두 시설이 된다. 표기가 다른 표를 섞을 때는 먼저
    맞춰라. 같은 관찰이 두 표에 있으면 중복이지만 시설 수는 안 늘어난다.
    """
    out = Corpus()
    for cp in corpora:
        out.obs += cp.obs
        out.generated += cp.generated
        out.dropped += cp.dropped
        out.no_facility += cp.no_facility
        out.out_of_range += cp.out_of_range
        out.notes += [n for n in cp.notes if n not in out.notes]
    out.notes.append(
        f"표 {len(corpora)}개를 합쳤다. **시설 이름 표기가 다르면 한 시설이 "
        f"둘로 세진다** - 지금 시설 {len(out.facilities())}곳")
    return out


def build_from_csv(path: str | Path, **kw) -> Corpus:
    """추출 CSV 에서. **경로는 저장소 밖을 가리킨다** - 고객 데이터는 안 들어온다."""
    p = Path(path)
    with p.open(encoding="utf-8-sig", newline="") as f:
        return build_corpus(list(csv.DictReader(f)), **kw)


def ask(cp: Corpus, name: str, key: str = "grade") -> Answer:
    """"남들은 이 방을 어떻게 했나". **시설 수로 센다.**"""
    want = normalize(name)
    by_val: dict = defaultdict(set)
    for o in cp.obs:
        if o.key == key and o.name == want:
            by_val[o.value].add(o.facility)     # [함정 1] 시설당 한 표

    ans = Answer(name=want, key=key)
    if not by_val:
        ans.verdict = (f"`{want}` 를 도면에서 못 찾았다. "
                       "**없는 것이 아니라 우리 코퍼스에 없는 것이다** - "
                       "이름이 다르게 적혀 있을 수 있다")
        return ans

    num = key in NUMERIC_KEYS
    ans.numeric = num
    pairs = sorted(((v, len(f)) for v, f in by_val.items()),
                   key=(lambda t: (-t[1], float(t[0]))) if num
                   else (lambda t: (-t[1], t[0])))
    ans.counts = pairs
    ans.facilities = {v: sorted(f) for v, f in by_val.items()}
    ans.n_facilities = len({f for s in by_val.values() for f in s})
    ans.disagreement = len(pairs) > 1
    # **한 시설 안에서 갈린 것과 시설끼리 갈린 것은 뜻이 다르다.**
    #   `계단실` 이 그랬다 - 같은 시설에 NC 계단과 CNC 계단이 둘 다 있다.
    #   이건 발주처 취향 차이가 아니라 **이름만으로는 등급이 안 정해진다**는 뜻이다
    fac_vals: dict = defaultdict(set)
    for v, fs in by_val.items():
        for f in fs:
            fac_vals[f].add(v)
    if num:
        ans = _summarize_numeric(ans, fac_vals)
    else:
        ans.within = sorted(f for f, vs in fac_vals.items() if len(vs) > 1)

    lead = ", ".join(f"{v} {n}곳" for v, n in pairs)
    what = "등급" if key == "grade" else LABEL.get(key, key)
    # 조사는 **받침에 따라 갈린다.** `등급를`·`등급가` 가 나왔다.
    #   키를 늘릴 때마다 문장을 손보지 않으려면 여기서 정해야 한다
    eul, ga = _particles(what)
    if num:
        unit = UNIT.get(key, "")
        lead = (f"{lead}. 시설 대표값 {ans.low}~{ans.high}{unit}, "
                f"중앙값 {ans.median}{unit}(**평균이 아니다**)")
    if ans.n_facilities < MIN_FACILITIES:
        ans.verdict = (f"{lead}. **시설 {ans.n_facilities}곳뿐이라 관례라고 못 한다** - "
                       "사례일 뿐이다. 발주처 값이 있으면 그것을 쓴다")
    elif ans.mixed_sign:
        ans.verdict = (f"{lead}. **양압과 음압이 섞였다.** 가까운 값이 아니라 "
                       "반대 설계다 - 제형이 다르거나(분진 봉쇄) 한쪽이 오독이다. "
                       "**절대 섞어서 평균 내지 마라**")
    elif ans.within:
        ans.verdict = (f"{lead}. **한 시설 안에서도 갈린다**"
                       f"({', '.join(ans.within)}). 방 이름만으로는 {what}{ga} "
                       "안 정해진다는 뜻이다 - 어느 구역에 붙었는지가 정한다. "
                       f"**이름으로 {what}{eul} 배정하면 안 되는 방이다**")
    elif num and ans.tight and ans.disagreement:
        ans.verdict = (f"{lead}. 값은 갈리지만 폭이 {TIGHT[key]}{UNIT[key]} "
                       "안쪽이라 **같은 관행으로 본다**. 이 폭은 우리가 정한 것이다 - "
                       "발주처 관리 폭이 더 좁으면 여기서 갈릴 수 있다")
    elif ans.disagreement:
        ans.verdict = (f"{lead}. **시설마다 다르다** - 시설 안에서는 하나로 "
                       "통일돼 있는데 시설끼리 다르다. 발주처 정책 차이다. "
                       "이런 방일수록 발주처에 먼저 물어야 한다")
    else:
        ans.verdict = (f"{lead}. 본 시설이 전부 같았다. "
                       "**그래도 제안이다** - 발주처 값이 있으면 그것이 이긴다")
    return ans


def _summarize_numeric(ans: Answer, fac_vals: dict) -> Answer:
    """숫자 답에 대표값·폭·부호를 채운다.

    **시설 하나가 여러 값을 냈을 때 대표값을 먼저 정한다.** 안 그러면 방을 열
    개 가진 시설이 폭을 혼자 벌려 놓는다([함정 1]과 같은 이유다).

    한 시설 안 퍼짐은 `TIGHT` 를 넘을 때만 `within` 으로 올린다. 같은 시설이
    `12.5` 와 `15` 를 같이 쓴 것은 갈린 것이 아니라 도면마다 반올림이 다른
    것이다. 이걸 충돌로 세면 숫자는 전부 충돌이 된다.
    """
    band = TIGHT.get(ans.key, 0.0)
    rep: dict = {}
    for f, vs in fac_vals.items():
        nums = [float(v) for v in vs]
        rep[f] = _median_low(nums)
        if max(nums) - min(nums) > band:
            ans.within.append(f)
    ans.within.sort()
    vals = list(rep.values())
    ans.low, ans.high = _fmt(min(vals)), _fmt(max(vals))
    ans.median = _fmt(_median_low(vals))
    ans.tight = (max(vals) - min(vals)) <= band
    # 부호가 방향이다. 0 은 "기준방"이라 어느 쪽도 아니다 - 방향 충돌로 안 센다
    signs = {(v > 0) - (v < 0) for v in vals}
    ans.mixed_sign = 1 in signs and -1 in signs
    if ans.mixed_sign:
        ans.tight = False
    return ans


def near_duplicates(cp: Corpus, key: str = "grade") -> list[tuple[str, str, int]]:
    """**한 글자만 다른 이름 짝.** OCR 오독일 가능성이 높다.

    실제로 `달의실` 이 나왔다 - `탈의실` 의 OCR 오독이다. 이걸 다른 방으로 세면
    두 이름 다 시설 수가 모자라 관례에서 탈락한다. **증거가 조용히 사라진다.**

    그런데 **자동으로 합치지는 않는다.** `제1창고` 와 `제2창고` 도 한 글자 차이고
    그건 진짜 다른 방이다. 숫자가 다른 짝은 빼고, 나머지는 사람이 보게 내놓는다.
    """
    names: dict = defaultdict(set)
    for o in cp.obs:
        if o.key == key:
            names[o.name].add(o.facility)
    keys = sorted(names)
    out = []
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if len(a) != len(b):
                continue
            diff = [(x, y) for x, y in zip(a, b, strict=True) if x != y]
            if len(diff) != 1:
                continue
            x, y = diff[0]
            if x.isdigit() or y.isdigit():
                continue          # `제1창고` vs `제2창고` 는 진짜 다른 방이다
            out.append((a, b, len(names[a]) + len(names[b])))
    return sorted(out, key=lambda t: -t[2])


def conventions(cp: Corpus, key: str = "grade",
                min_facilities: int = MIN_FACILITIES) -> list[Answer]:
    """**여러 시설이 똑같이 한 것**만 모은다. 이것이 관례 후보다."""
    names = sorted({o.name for o in cp.obs if o.key == key})
    out = []
    for nm in names:
        a = ask(cp, nm, key)
        if a.n_facilities >= min_facilities and a.agreed:
            out.append(a)
    return sorted(out, key=lambda a: -a.n_facilities)


def conflicts(cp: Corpus, key: str = "grade",
              min_facilities: int = MIN_FACILITIES) -> list[Answer]:
    """**시설마다 다르게 한 것.** 잡음이 아니라 질문거리다."""
    names = sorted({o.name for o in cp.obs if o.key == key})
    out = []
    for nm in names:
        a = ask(cp, nm, key)
        if a.n_facilities >= min_facilities and not a.agreed:
            out.append(a)
    return sorted(out, key=lambda a: (-len(a.counts), -a.n_facilities))


def palette(cp: Corpus, key: str = "grade",
            min_facilities: int = MIN_FACILITIES) -> list[tuple[str, int, list]]:
    """**방 이름을 무시하고 값만 센다.** "이 바닥이 쓰는 값" 사전이다.

    방 이름별로는 시설이 모자라 관례가 안 나오는데(`천장고` 가 그랬다) 값
    자체는 여러 시설에서 반복된다. `2.7m` 과 `3.0m` 이 계속 나오고 `2.85m` 는
    안 나온다 - **어느 방이냐를 못 정해도 "값 후보"는 좁힐 수 있다.**

    조심할 것. 같은 설계사가 쓴 **범례표가 시설마다 복사돼 있으면** 여기서
    시설 수가 부풀려진다. 실제로 환기횟수 `600/44/33/22/11/7` 한 벌이 시설
    열 곳에 토씨까지 똑같이 들어 있었다. 그건 열 번의 결정이 아니라 **한 번의
    결정이 열 번 복사된 것**이다. 값이 통째로 같은 시설이 여럿이면 의심해라.
    """
    by_val: dict = defaultdict(set)
    for o in cp.obs:
        if o.key == key:
            by_val[o.value].add(o.facility)
    num = key in NUMERIC_KEYS
    rows = [(v, len(f), sorted(f)) for v, f in by_val.items()
            if len(f) >= min_facilities]
    return sorted(rows, key=(lambda t: (-t[1], float(t[0]))) if num
                  else (lambda t: (-t[1], t[0])))


def to_json(cp: Corpus, key: str = "grade") -> dict:
    """납품용. **관례와 충돌을 나란히 낸다** - 충돌을 숨기면 거짓말이 된다."""
    con = conventions(cp, key)
    cfl = conflicts(cp, key)
    dup = near_duplicates(cp, key)
    num = key in NUMERIC_KEYS

    def _one(a: Answer) -> dict:
        # 숫자 관례는 값이 하나가 아니다. `12.5` 와 `15` 가 같은 관행이라
        #   최빈값만 적으면 나머지 시설이 사라진다. **분포째로 싣는다**
        d = {"방": a.name, "값": a.top, "시설수": a.n_facilities,
             "시설": sorted({f for fs in a.facilities.values() for f in fs})}
        if num:
            # **최빈값만 적으면 되읽을 때 값이 바뀐다.** `12.5` 쓴 시설이
            #   `15` 쓴 것으로 둔갑한다. 시설별 값을 그대로 싣는다
            d |= {"중앙값": a.median, "폭": f"{a.low}~{a.high}",
                  "단위": UNIT.get(key, ""), "분포": a.counts,
                  "시설별": a.facilities}
        return d

    out = {
        "값종류": key,
        "관찰": len(cp.obs),
        "시설": sorted(cp.facilities()),
        "이름_한글자차이": [{"A": a, "B": b, "합계시설": n} for a, b, n in dup[:40]],
        "관례": [_one(a) for a in con],
        "시설마다_다름": [{"방": a.name, "분포": a.counts,
                     "시설별": a.facilities, "왜": a.verdict} for a in cfl],
        "주의": cp.notes + [
            "**이 표는 값을 정하지 않는다.** 남들이 어떻게 했는지만 센다. "
            "발주처 값이 있으면 그것이 이긴다",
            f"시설 {MIN_FACILITIES}곳 미만에서만 나온 방은 관례에서 뺐다 - "
            "한두 곳은 사례지 관례가 아니다",
            "`이름_한글자차이` 는 **자동으로 안 합쳤다.** OCR 오독일 수도 있고 "
            "진짜 다른 방일 수도 있다 - 합치는 것은 사람이 정한다",
        ],
    }
    if num:
        out["값_팔레트"] = [{"값": v, "시설수": n, "시설": fs}
                        for v, n, fs in palette(cp, key)]
        out["주의"] += [
            f"**평균은 안 냈다.** 중앙값이다 - {LABEL[key]} 평균은 어느 시설도 "
            "쓴 적 없는 값을 만든다",
            f"값이 {TIGHT[key]}{UNIT[key]} 안쪽으로 갈린 것은 같은 관행으로 묶었다. "
            "**이 폭은 우리가 정했다** - 발주처 관리 폭이 다르면 결과가 바뀐다",
            f"허용 범위 {PLAUSIBLE[key]} 밖은 오독으로 보고 뺐다",
        ]
        if key == "pressure":
            out["주의"].append(
                "**부호는 방향이다.** `0` 은 빈 값이 아니라 기준방이라는 관찰이다")
    return out


# 질의서 방에서 값을 어디서 읽나. 숫자는 `attrs` 에 들어 있다
#   (`questionnaire.parse_remark` 가 채운다)
ROOM_ATTR = {"grade": "grade", "ceiling": "ceiling_height_m",
             "pressure": "pressure_pa", "ach": "ach"}


def _room_value(room, key: str):
    """질의서 방에서 값 하나. 속성에도 `attrs` 에도 있을 수 있다."""
    attr = ROOM_ATTR.get(key, key)
    v = getattr(room, attr, None)
    if v is None:
        v = (getattr(room, "attrs", None) or {}).get(attr)
    return v


def missing_rooms(rooms, cp: Corpus, key: str = "grade",
                  min_share: float = 0.6) -> list[dict]:
    """**남들은 다 있는데 이번 질의서에 없는 방**을 짚는다.

    근거: Eisenstadt et al., *Autocompletion of Architectural Spatial
    Configurations*, ICCBR 2024. 빠진 공간을 예측하는 연구다.

    지금 질의서에 폐기물실·세탁실·시험실이 없어서 동선 5장을 못 그린다.
    우리는 그걸 "없다"고 보고만 했다. 이제 **빠졌을 가능성을 짚는다.**

    ## 방을 만들어 넣지 않는다

    `review()` 가 등급에 대해 하는 일과 똑같은 구조다 - 고치지 않고 짚는다.
    없는 방을 우리가 추가하면 **없는 방을 그리는 것**이 된다. 질의서가 이긴다.

    ## 왜 GNN 도 군집화도 안 쓰나

    논문은 부분그래프 매칭 + 그래프 신경망을 쓴다. 우리는 **세기만 하면 된다** -
    "시설 N곳 중 M곳에 있던 방이 이번엔 없다". 근거를 말할 수 있고 키가 필요 없다.

    ## [한계] 시설 유형을 모른다

    주사제 시설에 폐기물실이 있다고 내용고형제에도 있어야 하는 것이 아니다.
    지금 코퍼스에는 **시설 유형 태그가 없다.** 그래서 이 결과는 후보일 뿐이고,
    유형이 다른 시설이 섞여 있으면 헛짚는다. `판단` 에 그렇게 적는다.
    """
    have = {normalize(getattr(r, "name", "")) for r in rooms}
    n_fac = len(cp.facilities())
    if n_fac < MIN_FACILITIES:
        return []
    by_name: dict = defaultdict(set)
    for o in cp.obs:
        if o.key == key:
            by_name[o.name].add(o.facility)

    out = []
    for nm, facs in by_name.items():
        if nm in have:
            continue
        share = len(facs) / n_fac
        if share < min_share:
            continue
        out.append({
            "빠진 방": nm,
            "있던 시설": f"{len(facs)}/{n_fac}곳",
            "시설": sorted(facs)[:8],
            "판단": (f"도면 {n_fac}곳 중 {len(facs)}곳에 있던 방인데 이번 "
                   "질의서엔 없다. **빠뜨린 것인지 확인이 필요하다** - "
                   "우리가 방을 만들어 넣지는 않는다. "
                   "코퍼스에 **시설 유형 태그가 없어** 제형이 다른 시설이 "
                   "섞였으면 헛짚은 것일 수 있다"),
        })
    return sorted(out, key=lambda d: -int(d["있던 시설"].split("/")[0]))


def review(rooms, cp: Corpus, key: str = "grade") -> list[dict]:
    """질의서 값이 **남들이 한 것과 다른가**를 짚는다.

    **값을 고치지 않는다.** 질의서가 이겼고 앞으로도 이긴다. 다만 20개 시설이
    전부 CNC 로 한 방을 이번 질의서만 D 로 했다면, 그건 발주처가 일부러 그런
    것일 수도 있고 질의서 오타일 수도 있다. **물어볼 거리로 내놓는다.**

    한 시설 안에서도 갈리는 방(`계단실`)은 아예 짚지 않는다 - 이름만으로
    값이 안 정해지는 방이라 다르다고 말할 근거가 없다.

    숫자는 **값이 다르다고 다 짚지 않는다.** 12.5 와 15 를 짚기 시작하면
    전부가 지적이 되어 아무도 안 읽는다. 남들이 쓴 폭(`low~high`)에 관리
    폭(`TIGHT`)까지 얹은 밖으로 벗어났을 때만 짚는다.
    """
    num = key in NUMERIC_KEYS
    what = LABEL.get(key, key)
    out = []
    for r in rooms:
        g = _room_value(r, key)
        if g is None or g == "":
            continue
        a = ask(cp, getattr(r, "name", ""), key)
        if a.n_facilities < MIN_FACILITIES or a.within:
            continue                      # 근거가 얇거나 이름으로 안 정해지는 방
        if num:
            mine = parse_number(key, str(g))
            if mine is None:
                continue                  # 못 읽은 값을 다르다고 하면 안 된다
            band = TIGHT.get(key, 0.0)
            if float(a.low) - band <= mine <= float(a.high) + band:
                continue                  # 남들이 쓴 폭 안이다
            shown, seen = f"{_fmt(mine)}{UNIT[key]}", f"{a.low}~{a.high}{UNIT[key]}"
        else:
            if g in a.facilities:
                continue                  # 남들도 한 적이 있다
            shown, seen = g, str(a.top)
        out.append({
            "방": r.name, "질의서": g,
            "도면에서 본 것": [{what: v, "시설수": n} for v, n in a.counts],
            "판단": (f"질의서는 {shown} 인데 도면 {a.n_facilities}곳에서는 "
                   f"{seen} 였다. **틀렸다는 뜻이 아니다** - 발주처가 일부러 "
                   "그랬을 수도 있고 질의서 오타일 수도 있다. 확인만 하면 된다"),
        })
    return out


def load(path: str | Path) -> Corpus | None:
    """저장해 둔 코퍼스를 읽는다. **없으면 None** - 없다고 멈추지 않는다.

    코퍼스 파일은 **저장소 밖**에 둔다. 고객 시설의 방 이름이 들어 있다.
    """
    p = Path(path)
    if not p.exists():
        return None
    data = json.loads(p.read_text(encoding="utf-8"))
    # 예전 파일에는 `값종류` 가 없다. 그때는 등급뿐이었다
    key = data.get("값종류") or "grade"
    cp = Corpus(notes=list(data.get("주의", [])))
    for item in list(data.get("관례", [])) + list(data.get("시설마다_다름", [])):
        # **`시설별` 이 있으면 그쪽이 원본이다.** 숫자 관례는 값이 하나가 아니라
        #   최빈값만 되읽으면 `12.5` 쓴 시설이 `15` 쓴 것으로 둔갑한다
        per = item.get("시설별") or {}
        if not per:
            per = {item["값"]: item.get("시설", [])}
        for val, facs in per.items():
            for fac in facs:
                cp.obs.append(Observation(facility=fac, name=item["방"],
                                          raw_name=item["방"], key=key,
                                          value=val))
    return cp


def save(cp: Corpus, path: str | Path, key: str = "grade") -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(to_json(cp, key), ensure_ascii=False, indent=1),
                 encoding="utf-8")
    return p


# --- 인접 관례 -----------------------------------------------------------
#
# 근거: Sabri et al., *Semantic Pattern-based Retrieval of Architectural Floor
# Plans*, ICPRAM 2017. 세 방식을 비교해 **정확 그래프 매칭이 이겼다.**
# 그래서 임베딩을 안 쓴다 - 근거를 말할 수 있고 키가 필요 없다.
#
# 지금까지 관례를 **방 이름 하나**로만 물었다. "칭량실은 보통 D 다".
# 그런데 진짜 궁금한 것은 관계다. "칭량실 옆에 보통 뭐가 붙나".
# 개구부 귀속 3,207쌍이 이미 있어서 세기만 하면 된다.

@dataclass(frozen=True)
class Edge:
    """도면에서 본 방 이웃 한 쌍. **어느 시설인지가 핵심인 것은 똑같다.**"""
    facility: str
    a: str                 # 정규화한 이름. a <= b 로 정렬해 넣는다
    b: str
    via: str = ""          # 무엇으로 이어졌나(문·패스박스·표기)


def build_edges(rows, *, facility_key="폴더", a_key="room_a", b_key="room_b",
                via_key="종류", conf_key="신뢰도",
                min_conf: tuple = ("높음", "")) -> tuple:
    """개구부 귀속 표 -> 이웃 목록. **신뢰도가 낮은 것은 뺀다.**

    귀속이 틀린 쌍을 넣으면 "이런 방이 붙어 있더라"가 거짓이 된다.
    뺀 건수를 같이 돌려준다 - 조용히 사라지면 안 된다.
    """
    out: list[Edge] = []
    dropped = {"신뢰도": 0, "시설불명": 0, "이름아님": 0, "자기자신": 0}
    for r in rows:
        if conf_key and (r.get(conf_key) or "") not in min_conf:
            dropped["신뢰도"] += 1
            continue
        fac = facility_from_path((r.get(facility_key) or "").strip())
        if not fac:
            dropped["시설불명"] += 1
            continue
        a = normalize((r.get(a_key) or "").replace("\xa0", " "))
        b = normalize((r.get(b_key) or "").replace("\xa0", " "))
        if not (a and b and is_room_name(a) and is_room_name(b)):
            dropped["이름아님"] += 1
            continue
        if a == b:
            dropped["자기자신"] += 1     # 같은 방 두 번. 인접이 아니다
            continue
        lo, hi = (a, b) if a <= b else (b, a)
        out.append(Edge(facility=fac, a=lo, b=hi,
                        via=(r.get(via_key) or "").strip()))
    return out, dropped


def neighbours(edges, name: str) -> list[dict]:
    """`이 방 옆에 남들은 뭘 뒀나`. **시설 수로 센다.**

    행으로 세면 도면 한 장에 문이 많은 방이 이긴다 - 등급에서 겪은 것과 같다.
    """
    want = normalize(name)
    by: dict = defaultdict(set)
    facs: set = set()
    for e in edges:
        if e.a == want:
            by[e.b].add(e.facility)
        elif e.b == want:
            by[e.a].add(e.facility)
        else:
            continue
        facs.add(e.facility)
    pairs = sorted(((k, len(v)) for k, v in by.items()),
                   key=lambda t: (-t[1], t[0]))
    return [{"이웃": k, "시설수": n, "시설": sorted(by[k]),
             "본 시설": len(facs)} for k, n in pairs]


def chain(edges, names: list[str]) -> dict:
    """`A-B-C 순으로 붙은 시설이 몇 곳인가`. **부분그래프 질의의 최소판.**

    논문이 말하는 부분그래프 매칭인데 사슬(경로)만 본다. 우리가 지금 묻고
    싶은 것이 사슬이다 - `복도-전실-갱의실-칭량실` 이 실제로 그렇게 붙나.

    **가지가 갈라지는 모양은 못 본다.** 필요해지면 그때 넓힌다.
    """
    want = [normalize(n) for n in names]
    if len(want) < 2:
        return {"사슬": want, "시설수": 0, "시설": [],
                "판단": "두 방 이상이어야 사슬이다"}
    nbr: dict = defaultdict(lambda: defaultdict(set))
    for e in edges:
        nbr[e.facility][e.a].add(e.b)
        nbr[e.facility][e.b].add(e.a)

    hit, partial = [], {}
    for fac, g in nbr.items():
        ok = all(want[i + 1] in g.get(want[i], ()) for i in range(len(want) - 1))
        if ok:
            hit.append(fac)
        else:
            n = sum(1 for i in range(len(want) - 1)
                    if want[i + 1] in g.get(want[i], ()))
            if n:
                partial[fac] = n
    total = len(nbr)
    return {
        "사슬": want, "시설수": len(hit), "시설": sorted(hit),
        "일부만 맞는 시설": dict(sorted(partial.items(), key=lambda t: -t[1])[:6]),
        "본 시설": total,
        "판단": (f"도면 {total}곳 중 {len(hit)}곳이 이 순서로 붙어 있다. "
               "**가지가 갈라지는 모양은 안 본다** - 사슬만 본다. "
               + ("이 순서를 쓴 시설이 없다 - 우리가 만든 사슬이 "
                  "관례와 다르다는 뜻일 수도, 이름이 다르게 적혔을 수도 있다"
                  if not hit else "")),
    }


def copied_sets(cp: Corpus, key: str) -> list[dict]:
    """**값 묶음이 통째로 같은 시설**을 찾는다. 복사된 범례표다.

    시설 수로 세는 것만으로는 부족하다는 것을 환기횟수에서 알았다.

        시설 14곳 중 9곳이 `{7, 11, 22, 33, 44, 600}` 로 **완전히 같았다**

    등급별 환기횟수 범례표 한 벌이 아홉 번 복사된 것이지 아홉 번의 독립된
    결정이 아니다. 그런데 우리 집계는 9표로 센다 - **관례가 아닌 것을
    가장 강한 관례로 만든다.**

    주석에만 적어 뒀던 것을 코드가 잡게 한다. **합치지는 않는다** -
    같은 설계사가 같은 표를 쓴 것인지, 업계 표준이라 같은 것인지 우리가 모른다.
    사람이 판정할 거리로 내놓는다.
    """
    by_fac: dict = defaultdict(set)
    for o in cp.obs:
        if o.key == key:
            by_fac[o.facility].add(o.value)
    groups: dict = defaultdict(list)
    for fac, vals in by_fac.items():
        if len(vals) < 2:
            continue          # 값 하나짜리가 같은 건 우연이다. 묶음이 아니다
        groups[tuple(sorted(vals))].append(fac)
    out = []
    for vals, facs in groups.items():
        if len(facs) < 2:
            continue
        out.append({
            "값 묶음": list(vals),
            "시설수": len(facs),
            "시설": sorted(facs),
            "판단": (f"시설 {len(facs)}곳의 {LABEL.get(key, key)} 값 묶음이 "
                   "**토씨까지 같다**. 한 번의 결정이 여러 번 복사된 것일 수 "
                   "있다 - 그러면 집계에서 여러 표로 세는 것이 부풀리기다. "
                   "**합치지는 않았다** - 같은 설계사가 쓴 표인지 업계 표준인지 "
                   "우리가 모른다. 사람이 정할 일이다"),
        })
    return sorted(out, key=lambda d: -d["시설수"])
