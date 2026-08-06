"""**도메인 프로파일 - 가지를 한 곳에 모은다.** 신규 (2026-07-31).

설계: [docs/47_확장설계_도메인가지](../../docs/47_확장설계_도메인가지_2026-07-31.md)

## 왜 필요한가 - 가지가 코드에 흩어져 있다

    등급 순위      `pipeline.DEFAULT_RULE_CFG` 와 `csp.RANK`
    환기횟수 표    `assign.DESIGN_ACH`
    차압 계단      `assign.STEP_PA`
    갱의실 낱말    `adj_002.GOWN_WORDS`
    에어락 낱말    `adj_005.AIRLOCK_WORDS`
    공정 흐름      `csp.PROCESS_FLOW`

**한국 GMP 내용고형제 하나에 맞춰진 값들이다.** 반도체는 등급이 ISO 1~9 고
식품은 청결/준청결/일반이다. 지금 구조로 새 산업을 받으려면 **코드를 여러 파일
고쳐야 한다** - 그게 확장이 아니다.

## 확장성 시험은 반도체가 아니라 무균이다

먼저 **같은 산업 안에서** 가지가 되는지 본다. 내용고형제와 주사제는 같은 GMP 인데
값이 다르다(A/B 등급이 쓰이고, 환기횟수가 훨씬 높고, 에어락이 필수다).

**무균 프로파일이 코드 수정 없이 들어가지 않으면 반도체는 더 안 된다.**
가까운 데서 먼저 시험한다.

## [원칙] 기본값을 만들지 않는다

`GMP_OSD` 를 기본으로 두면 프로파일을 빠뜨렸을 때 조용히 그것으로 돈다.
반도체 도면에 GMP 표를 씌우면 결과가 나오는데 전부 틀린다. **명시해야 한다.**

## 무엇이 몸통이고 무엇이 가지인가

`grade_rank` 처럼 **구조는 몸통, 내용은 가지**다. 순위가 있는 라벨 집합이라는
구조는 어느 산업이나 같고, 라벨과 순위만 다르다. 그래서 이 파일은
**값만 담고 판단을 담지 않는다.**
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Profile:
    """한 도메인의 값 묶음. **판단은 안 담는다. 값만 담는다.**"""
    name: str
    industry: str = ""            # gmp | semiconductor | food
    note: str = ""

    # --- 등급 체계 ---
    grade_rank: dict = field(default_factory=dict)      # 라벨 -> 순위(클수록 깨끗)
    clean_min: str = ""           # 이 등급 이상이면 '청정실'
    grade_floor: str = ""         # 실간차압을 설정하는 최저 등급

    # --- 값 표 ---
    design_ach: dict = field(default_factory=dict)      # 등급 -> 회/h
    step_pa: float | None = None                        # 차압 계단
    conditions: dict = field(default_factory=dict)      # 온습도

    # --- 낱말 사전 ---
    #   `words` 가 새 방식이다. `{"gowning": {"extend": [...]}}` 처럼
    #   더하는지 바꾸는지 명시한다 - `core/words.py` 참조.
    #   아래 셋은 예전 방식이라 남겨 두되 `words` 가 이긴다
    words: dict = field(default_factory=dict)
    gowning_words: tuple = ()
    airlock_words: tuple = ()
    not_airlock: tuple = ()
    process_flow: tuple = ()

    # --- 치수 ---
    corridor_w_mm: float | None = None
    airlock_w_mm: float | None = None

    # --- 규칙 ---
    rules_on: tuple = ()          # 켤 규칙 id
    rule_cfg: dict = field(default_factory=dict)

    def rank_of(self, grade: str | None) -> int | None:
        if not grade:
            return None
        return self.grade_rank.get(str(grade).strip().upper())

    def missing(self) -> list[str]:
        """**없는 것을 세어 준다.** 채워지지 않은 칸이 곧 못 하는 판정이다."""
        out = []
        if not self.grade_rank:
            out.append("grade_rank(등급-순위 표). 등급을 보는 규칙 전부가 판정 못 함")
        if not self.design_ach:
            out.append("design_ach(등급별 환기횟수). 환기횟수를 못 배정한다")
        if self.step_pa is None:
            out.append("step_pa(차압 계단). 차압을 못 배정한다")
        if not self.clean_min:
            out.append("clean_min(청정실 최저 등급). ADJ-002·PRES-005 가 판정 못 함")
        return out

    def to_rule_cfg(self) -> dict:
        """규칙에 넘길 설정. **프로파일이 준 것만 넣는다.**

        없는 칸을 기본값으로 채우지 않는다. 규칙이 `missing_ranks()` 로
        "판정 못 함"을 내게 두는 것이 맞다.
        """
        base: dict = {}
        if self.grade_rank:
            base["grade_rank"] = dict(self.grade_rank)
        if self.clean_min and self.grade_rank:
            r = self.rank_of(self.clean_min)
            if r is not None:
                base["clean_min_rank"] = r
        if self.grade_floor:
            base["grade_floor"] = self.grade_floor
        if self.gowning_words:
            base["gowning_words"] = list(self.gowning_words)
        if self.airlock_words:
            base["airlock_words"] = list(self.airlock_words)
        out = {rid: {**base, **self.rule_cfg.get(rid, {})}
               for rid in (self.rules_on or self.rule_cfg)}
        return out


def load(path: str | Path) -> Profile:
    """JSON 프로파일을 읽는다. **모르는 칸이 있으면 알려 준다.**

    조용히 무시하면 오타 하나로 값이 통째로 빠지고, 그러면 규칙이
    판정을 포기하는데 왜인지 모른다.
    """
    p = Path(path)
    data = json.loads(p.read_text(encoding="utf-8"))
    known = {f for f in Profile.__dataclass_fields__}
    unknown = sorted(set(data) - known)
    kw = {k: v for k, v in data.items() if k in known}
    for t in ("gowning_words", "airlock_words", "not_airlock",
              "process_flow", "rules_on"):
        if t in kw and kw[t] is not None:
            kw[t] = tuple(kw[t])
    prof = Profile(**kw)
    if unknown:
        prof.note = ((prof.note + " / ") if prof.note else "") + (
            f"**모르는 칸 {len(unknown)}개를 무시했다**: {', '.join(unknown[:6])}. "
            "오타면 그 값이 통째로 빠진 것이다")
    return prof


def save(prof: Profile, path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    d = {k: (list(v) if isinstance(v, tuple) else v)
         for k, v in prof.__dict__.items() if v not in ((), {}, "", None)}
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return p
