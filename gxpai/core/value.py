"""**값에는 출처가 붙는다.** 신규 (2026-07-31).

근거: Schlenger et al., *Reference architecture and ontology framework for digital
twin construction*, Automation in Construction 174, 2025.
설계: [docs/47_확장설계_도메인가지](../../docs/47_확장설계_도메인가지_2026-07-31.md) 2절.

## 왜 필요한가 - 지금 세 가지가 한 칸에 섞여 있다

    질의서가 준 값        발주처가 정한 것
    도면에서 읽은 값      실제로 그려진 것
    우리가 배정한 값      **제안일 뿐인 것**

셋이 `Room` 의 같은 속성으로 들어가고, 출처는 주기 문장으로만 적는다.
그러면 산출물을 받은 사람이 **어느 것이 확정이고 어느 것이 제안인지 모른다.**

[[generated-values-are-proposals]] 를 **관행이 아니라 자료구조로** 강제한다.

## 논문에서 가져온 것: 의도와 상태를 나눈다

논문은 계획(intent)과 실적(status)을 **속성 두 벌이 아니라 클래스 계층 둘**로
나눈다. 이유 넷 중 우리에게 결정적인 것은 셋째다.

> 특정 맥락(의도/상태)에 대한 클래스를 정의하면 **스키마 수준에서 검증 규칙을
> 다르게 걸 수 있다.** 예를 들어 `결함` 클래스는 상태에만 쓰이는지 검사할 수 있다.

## 우리는 둘이 아니라 셋이다

    ① 요구 requirement   질의서, 법규, 발주처 기준. **발주처가 정한 것**
    ② 설계 design        도면에 그려진 것. 우리 생성물 또는 발주처 도면
    ③ 실측 measured      IOQ 시험 결과. **실제로 지어진 것**

우리 값어치는 **비교**에 있다. ①↔② 는 규칙 검증, ②↔③ 은 IOQ 대조.

## 근거(basis) - 무엇을 믿고 넣었나

    client      발주처가 줬다.        **언제나 이긴다**
    code        법령 조문에서 나왔다.  발주처 값과 어긋나면 그것이 발견이다
    extracted   도면에서 읽었다
    precedent   남들이 그렇게 했다.    관례 사전
    proposal    **우리가 정했다.**     제일 약하다

`proposal` 은 **다른 어떤 것도 밀어내지 못한다.** 이건 예의가 아니라 규칙이다.

## [함정] 평균을 내지 않는다

값이 둘이면 고르는 것이지 섞는 것이 아니다. 12.5 와 15 의 평균 13.75 는
**아무도 쓴 적 없는 값**이다. 관례 사전에서 이미 겪었다.

## [함정] 진 값을 버리지 않는다

발주처가 15Pa 를 줬고 우리가 12.5Pa 를 제안했으면, 이긴 것은 15 지만
**12.5 를 지우면 안 된다.** 어긋났다는 사실 자체가 발주처에 물을 거리다.
`Resolved.rejected` 에 남긴다.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# 어느 세계의 값인가
ORIGINS = ("requirement", "design", "measured")
ORIGIN_KR = {"requirement": "요구", "design": "설계", "measured": "실측"}

# 무엇을 믿고 넣었나. **앞이 셀수록 강하다**
BASES = ("client", "code", "extracted", "precedent", "proposal")
BASIS_KR = {"client": "발주처", "code": "법령", "extracted": "도면추출",
            "precedent": "관례", "proposal": "우리제안"}
_STRENGTH = {b: len(BASES) - i for i, b in enumerate(BASES)}

# **결함은 실측에만 있다.** 계획에 결함을 적을 수는 없다 - 논문의 이유 셋째.
#   키가 어느 세계에 올 수 있는지 스키마가 정한다
ORIGIN_ONLY = {
    "defect": ("measured",),          # 결함
    "test_result": ("measured",),     # 시험 결과
    "proposal_note": ("design",),     # 제안 사유
}


@dataclass(frozen=True)
class Value:
    """값 하나. **출처 없이는 만들 수 없다.**"""
    key: str                  # pressure_pa | ach | ceiling_m | grade | ...
    value: Any
    origin: str               # requirement | design | measured
    basis: str                # client | code | extracted | precedent | proposal
    source: str = ""          # 사람이 읽을 한 줄. 어느 도면 어느 조문인지
    room_no: str = ""

    def __post_init__(self) -> None:
        if self.origin not in ORIGINS:
            raise ValueError(f"모르는 origin: {self.origin!r}. {ORIGINS} 중 하나여야 한다")
        if self.basis not in BASES:
            raise ValueError(f"모르는 basis: {self.basis!r}. {BASES} 중 하나여야 한다")
        ok = ORIGIN_ONLY.get(self.key)
        if ok and self.origin not in ok:
            raise ValueError(
                f"`{self.key}` 는 {ok} 에만 올 수 있는데 {self.origin!r} 로 왔다. "
                "결함을 계획에 적거나 제안을 실측에 적으면 산출물이 거짓말이 된다")
        # **제안을 발주처 값인 척할 수 없다.** 이건 실수로도 못 하게 막는다
        if self.basis == "proposal" and self.origin == "requirement":
            raise ValueError(
                "우리 제안을 `requirement`(발주처가 정한 것)로 넣을 수 없다. "
                "요구는 발주처·법령에서만 온다")

    @property
    def strength(self) -> int:
        return _STRENGTH[self.basis]

    def label(self) -> str:
        """도면·표에 적을 한 줄. **값과 출처를 떼어 놓지 않는다.**"""
        return f"{self.value} ({ORIGIN_KR[self.origin]}/{BASIS_KR[self.basis]})"


@dataclass
class Resolved:
    """여러 후보 중 고른 결과. **진 값도 들고 있는다.**"""
    key: str
    room_no: str = ""
    winner: Value | None = None
    rejected: list = field(default_factory=list)
    conflict: bool = False        # 근거 세기가 같은데 값이 다르다
    disagree: bool = False        # 이긴 값과 진 값이 다르다. **물어볼 거리**
    why: str = ""

    @property
    def value(self):
        return self.winner.value if self.winner else None


def resolve(values: list[Value]) -> Resolved:
    """값 후보들 중 하나를 고른다. **평균 내지 않는다. 고른다.**

    `client` 가 있으면 언제나 그것이다. 같은 세기가 여럿이고 값이 다르면
    **고르지 않고 충돌로 올린다** - 동전 던지기를 하면 안 된다.
    """
    vals = [v for v in values if v is not None]
    if not vals:
        return Resolved(key="", why="후보가 없다")
    key = vals[0].key
    room = next((v.room_no for v in vals if v.room_no), "")
    res = Resolved(key=key, room_no=room)

    top = max(v.strength for v in vals)
    best = [v for v in vals if v.strength == top]
    distinct = {_norm(v.value) for v in best}

    if len(distinct) > 1:
        # **같은 세기인데 값이 다르다.** 우리가 고를 근거가 없다
        res.conflict = True
        res.rejected = list(vals)
        res.why = (f"{BASIS_KR[best[0].basis]} 근거가 여럿인데 값이 갈린다"
                   f"({', '.join(str(v.value) for v in best)}). "
                   "**우리가 고르지 않는다** - 세기가 같으면 고를 근거가 없다. "
                   "발주처가 정해야 한다")
        return res

    res.winner = best[0]
    res.rejected = [v for v in vals if v is not res.winner]
    others = {_norm(v.value) for v in res.rejected}
    res.disagree = bool(others - distinct)

    if not res.rejected:
        res.why = f"{BASIS_KR[res.winner.basis]} 값 하나뿐이다"
    elif res.disagree:
        lost = ", ".join(f"{v.value}({BASIS_KR[v.basis]})"
                         for v in res.rejected if _norm(v.value) not in distinct)
        res.why = (f"{BASIS_KR[res.winner.basis]} 값 {res.winner.value} 을 썼다. "
                   f"**다른 값이 있었다: {lost}.** 지웠다는 뜻이 아니다 - "
                   "어긋났다는 사실 자체가 발주처에 물을 거리다")
    else:
        res.why = f"{BASIS_KR[res.winner.basis]} 값을 썼고 나머지도 같았다"
    return res


def _norm(v):
    """비교용. 숫자는 숫자로, 나머지는 문자열로. **1 과 1.0 을 다르다고 하면 안 된다.**"""
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return round(float(v), 6)
    return str(v).strip()


def to_table(resolved: list[Resolved]) -> list[dict]:
    """산출물용. **이긴 값만 내면 거짓말이 된다.**"""
    out = []
    for r in resolved:
        out.append({
            "방": r.room_no,
            "항목": r.key,
            "값": r.value,
            "출처": (f"{ORIGIN_KR[r.winner.origin]}/{BASIS_KR[r.winner.basis]}"
                   if r.winner else None),
            "근거 문장": r.winner.source if r.winner else "",
            "확정인가": bool(r.winner and r.winner.basis in ("client", "code")),
            "다른 값이 있었나": [
                {"값": v.value, "출처": BASIS_KR[v.basis], "근거": v.source}
                for v in r.rejected] or None,
            "충돌": r.conflict or None,
            "판단": r.why,
        })
    return out


def unresolved(resolved: list[Resolved]) -> list[dict]:
    """**발주처에 물어야 하는 것만** 추린다. 충돌이거나 값이 갈린 것."""
    return [t for t, r in zip(to_table(resolved), resolved, strict=True)
            if r.conflict or r.disagree]
