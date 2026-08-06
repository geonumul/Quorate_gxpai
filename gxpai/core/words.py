"""**낱말 사전을 한 곳에.** 프로파일이 덮어쓴다. 신규 (2026-07-31).

## 왜 모으나

방 이름으로 무엇인지 알아내는 낱말표가 여섯 군데에 흩어져 있었다.

    checks/adj_002.GOWN_WORDS          갱의실·에어락
    checks/_regime.AIRLOCK_WORDS       에어락
    checks/_regime.NOT_AIRLOCK         **에어락이 아닌 것**(충전실)
    generate/importance.EXPOSED_*      의약품 노출 공정
    generate/observation.GMP_WORDS     관찰이 필요한 방
    generate/fumigation.BIO_WORDS      생물학적 취급

같은 낱말이 여러 곳에 복사돼 있고, 무균 도면을 돌려 보면 **어느 표에 빠졌는지
찾으려고 여섯 파일을 뒤져야 한다.** 게다가 표마다 따로 늙는다 -
`퇴실` 을 `adj_002` 에만 넣고 `_regime` 에는 안 넣은 적이 있다.

## [원칙] 코드 기본값을 지우지는 않는다

되돌림 기본값을 없앤 `_grades.py` 와 다르다. **등급표는 없으면 판정을 못 하지만
낱말표는 없어도 판정이 된다** - 다만 덜 잡을 뿐이다. 그리고 GMP 낱말표는
602장을 정독해 만든 것이라 버릴 이유가 없다.

    등급표    없으면 **판정 안 함**. 산업마다 라벨이 다르다
    낱말표    있는 것을 쓰고, 프로파일이 주면 **더한다**

## 더하나 바꾸나 - 둘 다 필요하다

    extend   기본에 **더한다.** 같은 산업의 다른 제형(무균에 `동결건조` 를 더한다)
    replace  통째로 **바꾼다.** 다른 산업(반도체는 `갱의` 대신 `개싱`)

프로파일이 `{"gowning": {"extend": [...]}}` 또는 `{"gowning": {"replace": [...]}}`
로 준다. **어느 쪽인지 명시해야 한다** - 기본을 정하면 반대쪽에서 조용히 틀린다.

## [함정] 부정 낱말을 같이 안 옮기면 망가진다

`AIRLOCK_WORDS` 에 `전실` 이 있고 `NOT_AIRLOCK` 에 `충전실` 이 있다.
`충전실` 은 `전실` 을 품으므로 부정 표가 없으면 **무균충전실이 에어락이 된다.**
실제로 그 버그를 겪었다. 낱말표를 옮길 때 **짝을 같이** 옮겨야 한다.
"""
from __future__ import annotations

# 낱말표 이름. 프로파일이 이 키로 준다
KEYS = ("gowning", "airlock", "not_airlock", "exposed_continuous",
        "exposed_partial", "prep_area", "support", "observe_gmp",
        "observe_safety", "not_observed", "bio", "passbox", "stair")


def merge(base: tuple, spec) -> tuple:
    """기본 낱말표에 프로파일을 적용한다.

    `spec` 이 없으면 기본 그대로. `{"extend": [...]}` 면 더하고,
    `{"replace": [...]}` 면 통째로 바꾼다. **어느 쪽인지 명시해야 한다** -
    목록만 주면 더하는 것인지 바꾸는 것인지 모른다.
    """
    if not spec:
        return tuple(base)
    if isinstance(spec, dict):
        if "replace" in spec:
            return tuple(spec["replace"])
        if "extend" in spec:
            seen, out = set(), []
            for w in [*base, *spec["extend"]]:
                k = str(w).replace(" ", "").upper()
                if k not in seen:
                    seen.add(k)
                    out.append(w)
            return tuple(out)
        raise ValueError(
            f"낱말표에 `extend` 도 `replace` 도 없다: {sorted(spec)}. "
            "더하는 것인지 바꾸는 것인지 **명시해야 한다** - "
            "기본을 정하면 반대쪽에서 조용히 틀린다")
    raise TypeError(
        f"낱말표는 `{{'extend': [...]}}` 또는 `{{'replace': [...]}}` 다: {spec!r}")


def words_of(profile, key: str, base: tuple) -> tuple:
    """프로파일에서 낱말표 하나를 꺼낸다. 없으면 기본."""
    if profile is None:
        return tuple(base)
    spec = (getattr(profile, "words", None) or {}).get(key)
    return merge(base, spec)


def check_pairs(profile) -> list[str]:
    """**짝을 같이 안 옮긴 것**을 잡는다.

    `airlock` 을 바꿨는데 `not_airlock` 을 안 바꾸면 부정이 안 맞아
    엉뚱한 방이 에어락이 된다. `충전실` 이 `전실` 을 품는 함정이다.
    """
    out = []
    w = (getattr(profile, "words", None) or {}) if profile else {}
    for a, b, why in (
        ("airlock", "not_airlock",
         "`충전실` 이 `전실` 을 품는다. 부정 표가 안 맞으면 무균충전실이 "
         "에어락이 된다 - 실제로 겪은 버그다"),
        ("gowning", "not_airlock",
         "갱의실 낱말도 같은 부정 표를 쓴다"),
    ):
        if a in w and "replace" in (w.get(a) or {}) and b not in w:
            out.append(
                f"**`{a}` 를 통째로 바꿨는데 `{b}` 는 그대로다.** {why}")
    return out
