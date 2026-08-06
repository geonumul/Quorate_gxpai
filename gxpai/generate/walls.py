# -*- coding: utf-8 -*-
"""**벽체 타입 일람을 만든다.** 신규 (2026-07-31).

## 이게 왜 막혀 있었나

실시도면 점검표의 `벽체 타입 일람(두께·심재)` 이 `못 냄` 이었다.
도면에서 `THK150 64K그라스울 판넬`, `클린판넬 t50` 같은 표기를 봤지만
**우리가 그 값을 어디서 가져와야 하는지 몰랐다.**

발주처 특기시방서 두 장에 다 있었다. 옛 `.hwp` 라 안 열어 봤을 뿐이다.

## 근거 - 발주처 특기시방서 (실시설계 납품도서, 02. 특기시방서)

### 제 01 장 그라스울 판넬 (= 내화불연 PANEL)

    심재      유리면 보온재(Glass Wool). **밀도 48 kg/㎥ 이상**("불연전용 G/W - 48이상")
    내화등급   내화 1시간
    난연등급   불연(난연 1급)
    열전도율   0.032 ~ 0.034 W/m·K
    적용온도   -85 ~ 350 ℃
    표면재     도장용융 아연도금강판 (KS D 3520). 내판 **0.5mm**
    피막       프라이머 에폭시 3~5㎛ + 표면처리 실리콘수지 15~20㎛
    측면마감   상하좌우 브림(steel 또는 pvc)으로 밀폐
    기밀시험   정압 75Pa ~ 299Pa 에서 누기량 측정

### 제 02 장 클린룸패널 (AL 허니컴)

    두께      **50mm** 고정. 내부 AL HONEY COMB 충진(불연재)
    강판      KS D 3512. **0.6mm 이상** 냉간압연강판 + 용융/전기아연도금
    표면      폴리에스터 코팅 칼라강판
    불연      KS F ISO 1182 / KS F 2271
             (국토교통부 고시 제2015-744호 건축물 마감재료의 불연성능)
    실내공기질 TVOC·HCHO 농도 **우수등급**
    창        KS L 2012 B등급 **5.0mm 강화유리**, 두께 50mm(판넬과 같게),
             **고정창 모서리 R100 라운드 강화유리**
    문짝      두께 **40mm**, 내부충진은 판넬과 같은 AL HONEY COMB
    벽체코너   **ROUND 50R MOULD** - 먼지 고임 방지
    바닥걸레받이 BASE MOULD **12R** 상치형
    천장      T-BAR 비노출. 별도 CATWALK 없이 천장판넬을 밟고 다닐 수 있어야 한다

## [중요] 벽체 코너 라운드는 **GMP 요구사항**이지 마감 취향이 아니다

    「우수의약품 제조 및 품질관리 기준」 별표1
      "청소 및 소독이 용이하도록 ... 표면은 매끄럽고 틈이 없어야 한다"
    시방서 (2) "먼지고임방지를 위하여 ... 모서리 부분은 R100 ROUND"

-> 청정구역 벽체 코너에 라운드가 없으면 **규칙 위반 후보**다.
   아직 규칙으로 만들지 않았다 - 우리 도면에 코너 형상 데이터가 없다.
   `docs/53` 에 후보로 적어 뒀다.

## 단면도 13장이 시방서 값을 뒷받침한다 (2026-07-31 추가)

`01_발주처도면/*/dxf/*단면도*.dxf` 를 읽었다. 벽체 사양이 도면에 직접 적혀 있다
(`90_임시작업/extract_section.py`, 사양 133종 / 원시 756건).

### 청정 내벽은 **t50** 이다 - 시설 5곳

    03_주사제내용고형제   THK50 크린판넬     (43회 표기)
    11_HACCP           THK50 크린판넬     (3회)
    08_의료기기필러_C     THK50 허니컴판넬    (1회)
    10_건강기능식품       THK50 허니컴 판넬   (15회)
    15_관공서           THK50 허니컴판넬(불연)(7회)

**시방서(`제 02 장 클린룸패널` 두께 50mm)와 정확히 맞는다.**
근거가 둘이고 시설이 다섯이라 `CLEAN_PANEL["두께_mm"] = 50` 은 안전하다.

### 외벽은 **시설마다 다르다** - 그래서 비워 둔 것이 옳았다

    01_내용고형제_A     150 그라스울 48K 복합판넬(준불연)
    02_내용고형제_B     150 64K글라스울 판넬 / 100 판넬
    04_주사제필러       200 그라스울 보온판넬 / 125 그라스울 내화판넬
    06_의료기기필러_A    250 글라스울 48K 보온 판넬 / 200 글라스울 64K 메탈 판넬
    07_의료기기필러_B    200 그라스울 메탈판넬(내화불연) / 125 그라스울판넬(내화1시간)
    09_화장품          250 그라스울 판넬(내화불연/30분)
    10_건강기능식품      260 메탈판넬(내화불연(그라스울))
    11_HACCP          100 우레탄판넬

**100 부터 260 까지 흩어진다.** 심재 밀도도 48K 넷, 64K 둘로 갈린다.
시방서가 "판넬두께는 참조용 - 도면참조" 라고 적은 이유가 이것이다.
-> `FIRE_PANEL["두께_mm"] = None` 을 그대로 둔다. **짐작으로 채우면 안 된다.**

### 층 레벨은 아직 못 쓴다

같은 단면도에 `지상1층 FL EL. 118.30` 처럼 층 레벨이 있는데,
라벨과 값이 따로 있는 글자라 좌표로 짝지었더니 **한 층에 EL 이 여럿** 나왔다.
한 도면에 단면이 여러 개라 옆 단면 값을 물어 온다.
검산(층 순서 대 EL 순서)이 잡아서 **믿을 수 있는 세트 0 / 2** 로 나왔다.
**틀린 층고를 조용히 내놓는 것보다 못 냈다고 하는 편이 낫다.**

## 어느 방에 어느 판넬을 쓰나

**우리가 정하지 않는다.** 시방서 두 장 다 "도면 참조" 라고 적는다
(`조인트 형상(판넬두께는 참조용 - 도면참조)`).

우리가 하는 것은 **일람표를 만드는 것**이지 사양을 고르는 것이 아니다.
프로파일이 `wall_types` 를 주면 그것을 쓰고, 안 주면
**등급으로 나누되 `basis="proposal"` 로 표시한다.** 발주처가 확정할 값이다.

    청정구역(등급 있음)   클린판넬 t50 (AL 허니컴)
    비청정·외벽          내화불연 판넬 (그라스울 48K)

이건 도면 표기(`THK150 64K그라스울 판넬` / `클린판넬 t50`)와 같은 갈래다.
**다만 두께 150 과 밀도 64K 는 이 시방서에 없다** - 다른 프로젝트 값이다.
그래서 기본값으로 박지 않는다.

## 하지 않는 것

- **두께를 우리가 정하지 않는다.** 시방서가 50mm 라 한 것만 50 이다.
  그라스울은 두께를 안 적었다 - `None` 으로 둔다. 빈칸이 거짓말보다 낫다
- 색상을 정하지 않는다. "발주처에서 지정하는 색상" 이라고 적혀 있다
- 방화벽·내화구조를 여기서 판정하지 않는다. 그건 건축법이고 규칙이 따로 있다
"""
from __future__ import annotations

from dataclasses import dataclass, field

# ── 발주처 특기시방서에서 그대로 옮긴 값. **우리가 만든 값이 아니다** ──
#   출처를 코드에 박아 두는 이유: 나중에 이 숫자를 보고 "어디서 왔지" 하면
#   자료를 다시 찾아야 한다. 자료를 다시 못 읽는 일이 실제로 있다.
SPEC_SOURCE = "발주처 특기시방서 (실시설계 납품도서 / 02. 특기시방서)"

CLEAN_PANEL = {
    "이름": "클린룸패널(AL 허니컴)",
    "두께_mm": 50.0,                       # "두께는 50mm로 제작"
    "심재": "AL HONEY COMB (불연재)",
    "강판": "KS D 3512 냉간압연강판 + 아연도금",
    "강판두께_mm": 0.6,                     # "0.6mm 이상"
    "표면": "폴리에스터 코팅 칼라강판",
    "불연규격": "KS F ISO 1182 / KS F 2271 (국토부 고시 2015-744)",
    "코너": "ROUND 50R MOULD (먼지 고임 방지)",
    "걸레받이": "BASE MOULD 12R 상치형",
    "창": "KS L 2012 B등급 5.0mm 강화유리, t50, 모서리 R100 라운드",
    "문짝두께_mm": 40.0,
    "출처": SPEC_SOURCE + " 제 02 장",
}

FIRE_PANEL = {
    "이름": "내화불연 판넬(그라스울)",
    # **두께를 안 적는다.** 시방서가 "판넬두께는 참조용 - 도면참조" 라고 했다
    "두께_mm": None,
    "심재": "유리면 보온재(Glass Wool)",
    "심재밀도_kgm3": 48.0,                  # "불연전용 G/W - 48이상"
    "내화등급": "내화 1시간",
    "난연등급": "불연(난연 1급)",
    "열전도율_wmk": (0.032, 0.034),
    "적용온도_c": (-85.0, 350.0),
    "강판": "도장용융 아연도금강판 (KS D 3520)",
    "강판두께_mm": 0.5,                     # "내판-도장용융 아연도금강판 두께 0.5mm"
    "피막": "프라이머 에폭시 3~5㎛ + 실리콘수지 15~20㎛",
    "측면": "상하좌우 브림(steel/pvc) 밀폐",
    "기밀시험_pa": (75.0, 299.0),
    "출처": SPEC_SOURCE + " 제 01 장",
}


@dataclass(frozen=True)
class WallType:
    """벽체 타입 한 줄. 일람표의 한 행이다."""
    code: str
    spec: dict
    rooms: tuple[str, ...] = ()
    basis: str = "proposal"          # client | extracted | proposal
    note: str = ""

    @property
    def thickness_mm(self) -> float | None:
        return self.spec.get("두께_mm")


@dataclass
class WallSchedule:
    types: list[WallType] = field(default_factory=list)
    unassigned: list[str] = field(default_factory=list)   # 등급을 몰라 못 정한 방
    warnings: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        """**빈칸이 있으면 완성이 아니다.**

        두께가 `None` 인 타입이 있으면 일람표로서 불완전하다.
        그걸 숨기고 '냈다'고 하면 안 된다.
        """
        return not self.unassigned and all(
            t.thickness_mm is not None for t in self.types)


def build(rooms, cfg: dict | None = None) -> WallSchedule:
    """방 목록에서 벽체 타입 일람을 만든다.

    `rooms` 는 `room_no`, `name`, `grade` 를 가진 무엇이든 된다(RoomView 등).

    프로파일이 `wall_types` 를 주면 **그것이 이긴다.** 발주처가 준 값이라
    `basis="client"` 다. 안 주면 등급으로 나누되 `basis="proposal"` 이다 -
    **우리 제안이지 확정이 아니다**([[generated-values-are-proposals]]).
    """
    cfg = cfg or {}
    out = WallSchedule()

    given = cfg.get("wall_types")
    if given:
        for i, t in enumerate(given, 1):
            out.types.append(WallType(code=t.get("code") or f"W{i}",
                                      spec=dict(t), basis="client",
                                      rooms=tuple(t.get("rooms") or ()),
                                      note="발주처 프로파일이 준 값"))
        return out

    clean, plain = [], []
    for r in rooms:
        no = getattr(r, "room_no", None) or getattr(r, "no", None)
        if not no:
            continue
        g = getattr(r, "grade", None)
        if g is None:
            # **등급을 모르는 방을 비청정으로 밀어넣지 않는다.** 모르는 건 모른다
            out.unassigned.append(no)
            continue
        (clean if str(g).strip().upper() not in ("", "NC", "UC", "CNC")
         else plain).append(no)

    if clean:
        out.types.append(WallType(
            code="W1", spec=dict(CLEAN_PANEL), rooms=tuple(clean),
            note="청정구역. 시방서 값이지만 **어느 방에 쓸지는 우리 제안**이다"))
    if plain:
        out.types.append(WallType(
            code="W2", spec=dict(FIRE_PANEL), rooms=tuple(plain),
            note="비청정구역. 두께는 시방서가 '도면참조'라 비워 둔다"))
        out.warnings.append(
            "W2(그라스울) 두께가 비어 있다 - 시방서가 '판넬두께는 참조용, 도면참조'라 "
            "적었다. 발주처가 확정할 값이다. **짐작으로 채우지 않는다**")
    if out.unassigned:
        out.warnings.append(
            f"등급을 모르는 방 {len(out.unassigned)}개는 타입을 정하지 않았다 - "
            "비청정으로 밀어넣으면 청정구역에 값싼 판넬이 들어간다")
    return out
