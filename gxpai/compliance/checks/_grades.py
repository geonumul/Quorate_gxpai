"""**등급 체계는 도메인이 준다.** 코드가 갖고 있으면 안 된다. 신규 (2026-07-31).

## 왜 만들었나 - 되돌림 기본값이 조용히 틀린다

규칙 세 곳이 이렇게 돼 있었다.

    DEFAULT_RANK = {"A": 5, "B": 4, "C": 3, "D": 2, "CNC": 1, "NC": 0}
    rank = cfg.get("grade_rank") or DEFAULT_RANK

GMP 안에서는 편했다. 그런데 이건 **한국 GMP 등급표가 코드에 박힌 것**이고,
프로파일이 빠지면 **아무 말 없이 GMP 로 판정한다.**

반도체 팹은 등급이 ISO 14644 클래스(ISO 1~9)다. **깨끗할수록 숫자가 작다** -
GMP 와 방향이 반대다. 식품 HACCP 은 청결/준청결/일반 셋이다.

여기에 GMP 표를 씌우면 어떻게 되나. `ISO5` 도 `ISO7` 도 사전에 없으니 둘 다
순위를 못 얻고, 규칙은 **판정할 방이 없다며 0건**을 낸다. 예외도 안 나고
경고도 없다. **0건은 "다 통과"처럼 보인다.** [[silent-failure-patterns]]

## 그래서 규칙을 바꾼다: 없으면 판정하지 않는다

    등급표가 없다 -> 판정 안 함. **그리고 왜 안 했는지 낸다**

"판정 안 함"이 "통과"로 안 보이게 하는 것이 이 모듈의 절반이다.
`missing_ranks()` 가 그 사유 항목을 만든다.

## 등급 체계의 공통 뼈대

산업이 달라도 구조는 같다. 다른 것은 표의 내용뿐이다.

    순위가 있는 라벨 집합       A>B>C>D>CNC>NC  /  ISO1>ISO2>..>ISO9
    라벨마다 붙는 값            차압, 환기, 온습도
    라벨 사이의 관계 규칙       몇 단계까지 붙어도 되나

**이 모듈은 첫 번째만 다룬다.** 나머지는 프로파일과 `assign` 쪽이다.

## 하지 않는 것

- **등급 이름을 해석하지 않는다.** `A` 가 무엇인지 모른다. 순위만 안다.
  그래서 `ISO5` 든 `청결` 든 그대로 돈다
- 순위를 추측하지 않는다. `ISO7` 이 `ISO5` 보다 더럽다는 것을 **프로파일이 적어야**
  안다. 숫자를 보고 짐작하면 GMP 의 `D`(2)와 충돌한다
"""
from __future__ import annotations

# 프로파일이 반드시 줘야 하는 칸. 이름을 여기 한 곳에만 적는다
RANK_KEY = "grade_rank"


def grade_ranks(cfg: dict) -> dict:
    """등급 -> 순위. **없으면 빈 사전이다.** 기본값을 만들지 않는다."""
    r = (cfg or {}).get(RANK_KEY) or {}
    if not isinstance(r, dict):
        return {}
    out = {}
    for k, v in r.items():
        try:
            out[str(k).strip().upper()] = int(v)
        except (TypeError, ValueError):
            continue          # 숫자가 아닌 순위는 버린다. 추측하지 않는다
    return out


def rank_of(cfg: dict, grade: str | None) -> int | None:
    """한 방의 순위. 등급이 없거나 표에 없으면 `None`.

    **`None` 과 `0` 은 다르다.** `0` 은 가장 낮은 등급(NC)이고
    `None` 은 모르는 것이다. `int` 로 뭉개면 NC 로 둔갑한다.
    """
    if not grade:
        return None
    return grade_ranks(cfg).get(str(grade).strip().upper())


def missing_ranks(cfg: dict, rule_id: str, what: str = "") -> list[dict]:
    """등급표가 없을 때 낼 **사유 항목**. 빈 목록을 돌려주면 안 된다.

    규칙이 그냥 `[]` 를 내면 산출물에서 **통과와 구별되지 않는다.**
    무엇이 없어서 못 했는지 적어야 발주처가 프로파일을 채워 준다.
    """
    if grade_ranks(cfg):
        return []
    return [{
        "rule": rule_id,
        "severity": "blocked",
        "판정": "못 함",
        "이유": (f"프로파일에 `{RANK_KEY}`(등급-순위 표)가 없다. "
               f"{what or '이 규칙'}은 등급 순위로 판정하는데 순위를 모른다. "
               "**통과한 것이 아니다** - 등급 체계는 산업마다 다르므로"
               "(GMP A~NC / 반도체 ISO 1~9 / 식품 청결~일반) "
               "코드가 기본값을 갖지 않는다"),
    }]


def unknown_grades(cfg: dict, grades) -> list[str]:
    """등급표에 **없는 등급**을 모은다. 있으면 프로파일이 모자란 것이다.

    표가 있는데 이번 도면의 등급이 표에 없으면, 그 방들은 판정에서 조용히
    빠진다. 그것도 0건이 되어 통과처럼 보인다. **세어서 내놓는다.**
    """
    tbl = grade_ranks(cfg)
    if not tbl:
        return []
    seen, out = set(), []
    for g in grades:
        if not g:
            continue
        k = str(g).strip().upper()
        if k not in tbl and k not in seen:
            seen.add(k)
            out.append(k)
    return sorted(out)
