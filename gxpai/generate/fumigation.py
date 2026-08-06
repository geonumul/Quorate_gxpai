"""**훈증구역.** 과산화수소(VHP) 훈증 대상과 그 결과. 신규 (2026-07-31).

## 근거 - 범례가 대상과 조건을 적어 놓았다

1068 `병원 첨단바이오의약품` A09 범례 원문.

    과산화수소 훈증 구역
      (청정실: **Grade B구역(무균구역)**으로 청정실 및 Pass Box 훈증)
    과산화수소 훈증 구역
      (**생물학적 물질 간접 오염구역, Option**)
    과산화수소 훈증 시스템 적용 Pass Box
    **훈증구역의 클린판넬은 훈증에 적합한 규격을 적용하여야 한다.**

같은 세트 A02 는 등급 설명에 아예 이렇게 적었다.

    **Grade B(과산화수소 훈증구역)** (At rest - Class 100, In operation - Class 10,000)

**Grade B 가 훈증 대상이라는 것이 등급 정의에 붙어 있다.** 우리가 고른 것이 아니다.

## 두 가지가 다르다 - 필수와 선택

    vhp          Grade B 구역(무균). **한다**
    vhp_option   생물학적 물질 간접 오염구역. **할 수도 있다**

`_model.py` 가 이미 `fumigation: vhp | vhp_option` 두 값으로 나눠 뒀다.
한 칸에 담으면 "할 수도 있는 것"이 "하는 것"으로 굳는다.

## 훈증은 벽체 사양을 바꾼다 - 이게 진짜 중요한 부분

    훈증구역의 클린판넬은 **훈증에 적합한 규격**을 적용하여야 한다

훈증구역 표시는 도면 한 장이 아니라 **자재 사양의 입력**이다. 과산화수소가
닿는 벽은 재질이 달라야 한다. 그래서 이 결과를 벽체 일람이 읽어야 한다.

**다만 그 규격이 무엇인지는 우리가 모른다.** 판넬 제조사와 발주처가 정한다.
`벽체 사양 영향` 으로 표시만 하고 값은 비운다.

## 패스박스도 대상이다

범례가 `청정실 **및 Pass Box** 훈증` 이라고 적었다. 방만 보고 개구부를
빼면 절반만 하는 것이 된다.

## 하지 않는 것

- **훈증 장비(VHP Generator) 자리를 정하지 않는다.** 1077 도면에 여러 대가
  나오는데 대수와 위치는 용적과 장비 선정이 정한다
- 훈증 주기·농도를 정하지 않는다. 밸리데이션이 정한다
- 생물학적 취급 여부를 우리가 판단하지 않는다. **질의서나 발주처가 준다** -
  방 이름에 `배양`·`바이러스` 가 있으면 후보로만 올린다
"""
from __future__ import annotations

from dataclasses import dataclass, field

# 훈증이 **필수**가 되는 최저 등급. 1068 A02 가 `Grade B(과산화수소 훈증구역)` 이라
#   등급 정의에 붙여 놓았다. 프로파일이 바꿀 수 있다
DEFAULT_MIN_GRADE = "B"

# 생물학적 물질 간접 오염구역 후보. 범례가 `Option` 이라고 적었다 -
#   **우리가 정하지 않고 후보로만 올린다**
BIO_WORDS = ("배양", "바이러스", "세포", "균주", "접종", "감염", "BSL",
             "생물", "harvest", "수확")
# 패스박스. 범례가 `청정실 및 Pass Box 훈증` 이라고 적었다
PASSBOX_WORDS = ("패스박스", "PASS BOX", "PASSBOX", "P/B", "패스스루",
                 "PASS THROUGH", "P/T", "이송해치")


@dataclass
class FumigationZone:
    room_no: str
    room_name: str
    kind: str              # vhp | vhp_option
    basis: str = ""


@dataclass
class FumigationResult:
    zones: list = field(default_factory=list)
    pass_boxes: list = field(default_factory=list)
    wall_impact: list = field(default_factory=list)   # 벽체 사양이 달라지는 방
    notes: list = field(default_factory=list)


def _has(name: str, words) -> bool:
    n = (name or "").replace(" ", "").upper()
    return bool(n) and any(w.replace(" ", "").upper() in n for w in words)


def build(shapes, rank: dict | None = None, profile=None, openings=None,
          min_grade: str = DEFAULT_MIN_GRADE) -> FumigationResult:
    """훈증 대상 방과 패스박스. **필수와 선택을 나눈다.**"""
    from ..core.words import words_of
    from .csp import RANK

    rk = rank or RANK
    gmin = rk.get(min_grade.upper())
    bio_w = words_of(profile, "bio", BIO_WORDS)
    pb_w = words_of(profile, "passbox", PASSBOX_WORDS)
    res = FumigationResult()
    if gmin is None:
        res.notes.append(
            f"**등급표에 `{min_grade}` 가 없어 훈증 대상을 못 정했다.** "
            "훈증은 등급으로 정해지는데 그 등급을 모른다 - 통과가 아니다")
        return res

    for s in shapes:
        if getattr(s, "kind", "room") not in ("room", "gowning"):
            continue
        nm = s.name or ""
        r = rk.get((getattr(s, "grade", None) or "").strip().upper())
        if r is not None and r >= gmin:
            res.zones.append(FumigationZone(
                room_no=s.room_no, room_name=nm, kind="vhp",
                basis=(f"Grade {min_grade} 이상 무균구역. 1068 A02 가 등급 정의에 "
                       "`Grade B(과산화수소 훈증구역)` 이라고 붙여 놓았다")))
            res.wall_impact.append(s.room_no)
        elif _has(nm, bio_w):
            res.zones.append(FumigationZone(
                room_no=s.room_no, room_name=nm, kind="vhp_option",
                basis=("생물학적 물질 간접 오염구역 후보. 1068 A09 범례가 "
                       "**`Option`** 이라고 적었다 - **후보일 뿐이다.** "
                       "실제 여부는 취급 물질을 아는 발주처가 정한다")))

    for o in (openings or []):
        label = getattr(o, "raw_label", "") or getattr(o, "kind", "")
        if _has(str(label), pb_w):
            res.pass_boxes.append(getattr(o, "room_a", "") or str(label))

    res.notes = [
        "**훈증은 벽체 사양을 바꾼다.** 1068 A09 원문 - '훈증구역의 클린판넬은 "
        "훈증에 적합한 규격을 적용하여야 한다'. 도면 한 장이 아니라 자재 사양의 "
        "입력이다. **다만 그 규격이 무엇인지는 판넬 제조사와 발주처가 정한다** - "
        "표시만 하고 값은 비웠다",
        "**필수(vhp)와 선택(vhp_option)을 나눴다.** 한 칸에 담으면 "
        "'할 수도 있는 것'이 '하는 것'으로 굳는다",
        "**패스박스도 훈증 대상이다.** 범례가 '청정실 **및 Pass Box** 훈증' 이라 "
        "적었다 - 방만 보면 절반만 하는 것이 된다",
        "**훈증 장비(VHP Generator) 자리와 대수를 안 정했다.** 용적과 장비 선정이 "
        "정한다. 훈증 주기·농도도 밸리데이션이 정한다",
    ]
    if not res.zones:
        res.notes.append(
            f"훈증 대상이 없다. Grade {min_grade} 이상 구역이 없는 시설이면 맞다 - "
            "내용고형제는 보통 그렇다. **무균 시설인데 0건이면 등급 배정을 봐야 한다**")
    opt = [z for z in res.zones if z.kind == "vhp_option"]
    if opt:
        res.notes.append(
            f"**선택 대상 {len(opt)}개는 우리가 정한 것이 아니다.** 방 이름에 "
            "생물학적 취급 낱말이 있어 후보로 올렸을 뿐이다 - 발주처가 정한다")
    return res


def to_table(res: FumigationResult) -> dict:
    kr = {"vhp": "훈증(필수)", "vhp_option": "훈증(선택)"}
    return {
        "훈증구역": [{"방번호": z.room_no, "방": z.room_name,
                  "구분": kr[z.kind], "근거": z.basis} for z in res.zones],
        "훈증 패스박스": res.pass_boxes,
        "벽체 사양 영향": {
            "방": res.wall_impact,
            "규격": None,          # **판넬 제조사와 발주처가 정한다**
            "근거": ("1068 A09 - 훈증구역의 클린판넬은 훈증에 적합한 규격을 "
                   "적용하여야 한다"),
        } if res.wall_impact else None,
        "읽을 때": res.notes,
    }
