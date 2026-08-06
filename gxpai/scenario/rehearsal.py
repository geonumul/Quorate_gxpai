"""리허설 실행 - 가상 발주 전 과정을 돌리고 **심은 결함을 잡았는지 센다.**

    시나리오 -> 파싱 -> 배치 -> 자기검증 -> DXF -> 점검표 -> 채점

## 채점이 핵심이다

"돌아갔다"는 성과가 아니다. 두 가지를 센다.

    잡은 결함 / 심은 결함        <- 규칙이 일하고 있나
    낸 항목 / 실시도면 항목       <- 실무에서 쓸 수 있나

**심었는데 못 잡은 결함**이 곧 다음에 만들 규칙이다.
그리고 `code=""` 로 심은 것은 **규칙이 아니라 양식의 한계**다 - 질의서에 압력 칸이
없으면 압력 규칙은 애초에 판정할 재료가 없다. 그 구분을 결과에 적는다.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from ..generate.pipeline import generate_from_questionnaire
from ..generate.sheet_frame import GridSpec
from .cases import ALL, Case
from .grade import grade_dxf, to_markdown


@dataclass
class CaseResult:
    case: Case
    out_dir: Path
    violations: list[dict] = field(default_factory=list)
    caught: list[str] = field(default_factory=list)      # 잡은 planted code
    missed: list[str] = field(default_factory=list)      # 규칙 잘못(재료 있는데 못 잡음)
    need_form: list[str] = field(default_factory=list)   # 질의서 양식을 고쳐야
    need_gen: list[str] = field(default_factory=list)    # 생성기를 고쳐야
    need_layout: list[str] = field(default_factory=list)  # 배치가 상황을 안 만듦
    prevented: list[str] = field(default_factory=list)   # CSP 배치가 결함 자체를 막음
    checklist: dict = field(default_factory=dict)
    frame: dict = field(default_factory=dict)
    place: dict = field(default_factory=dict)
    rooms: int = 0


def _rules_for(case: Case):
    """시나리오가 요구하는 규칙만 켠다. **없는 설정은 켜지 않는다.**"""
    from ..compliance.checks import adj_001, adj_007, fd_001, obs_001

    out = []
    cfg = case.rule_cfg
    if "ADJ-001" in cfg:
        out.append(("ADJ-001", lambda p, v, c: adj_001.evaluate(p, v, c)))
    if "ADJ-007" in cfg:
        out.append(("ADJ-007", lambda p, v, c: adj_007.evaluate(p, v, c)))
    if "OBS-001" in cfg:
        out.append(("OBS-001",
                    lambda p, v, c: obs_001.evaluate(
                        v, c, c.get("observation_count"))))
    if "FD-001" in cfg:
        out.append(("FD-001", lambda p, v, c: fd_001.evaluate(p, v, c)))
    return out


def run_case(case: Case, out_root: str | Path) -> CaseResult:
    out = Path(out_root) / case.key
    kw = dict(project_title=case.title, project_owner=case.owner,
              drawing_title="청정도 구분도",
              drawing_no=f"GX-{case.key.upper()}-CD-004",
              paper="A1",
              grid=GridSpec(x_spans=[12_000] * 4, y_spans=[10_000] * 4),
              rules=_rules_for(case), rule_cfg=case.rule_cfg)

    # 산출물은 **CSP 배치**로 낸다. 그것이 우리가 내놓는 도면이다
    # **무균은 프로파일이 있어야 낱말을 다 잡는다.** 없으면 코드 기본값이고
    #   그러면 `동결건조`·`적재` 같은 무균 공정을 덜 잡는다
    prof = None
    if getattr(case, "profile", ""):
        from ..core.profile import load as load_profile
        pf = Path(__file__).resolve().parent.parent.parent / "profiles"
        pp = pf / f"{case.profile}.json"
        if pp.exists():
            prof = load_profile(pp)
    # **격자 대조판에도 같은 프로파일을 준다.** 한쪽만 주면 두 판이 다른
    #   낱말표로 돌아 비교가 무의미해진다
    kw["profile"] = prof
    res = generate_from_questionnaire(case.questionnaire, out, **kw)

    # 그런데 채점은 그것만으로 안 된다. **CSP 가 결함을 막아 버리면 규칙이
    #   잡을 것이 없어진다** - 그것을 '규칙 잘못'으로 세면 거꾸로 읽는 것이다.
    #   그래서 격자 배치로 한 번 더 돌린다. 격자는 결함을 그대로 두므로
    #   거기서 규칙이 우는지를 본다. 두 판이 서로 다른 것을 증명한다.
    #
    #       격자에서 울었나   -> **규칙이 일하나**
    #       CSP 에서 사라졌나 -> **배치가 막나**
    #
    #   둘 다 성과다. 그런데 **섞으면 둘 다 못 센다.**
    raw = generate_from_questionnaire(
        case.questionnaire, out / "_격자대조", placer="grid", **kw)

    fired = {v.get("rule_id", "") for v in res.selfcheck.violations}
    fired_grid = {v.get("rule_id", "") for v in raw.selfcheck.violations}
    caught, missed, need_form, need_gen, need_layout = [], [], [], [], []
    prevented: list[str] = []
    for p in case.planted:
        if p.code and p.code in fired:
            caught.append(p.code)
        elif p.code and p.code in fired_grid:
            # 규칙은 일한다(격자에서 울었다). CSP 가 그 상황을 없앴을 뿐이다
            prevented.append(p.code)
        elif p.needs == "질의서":
            need_form.append(p.what)
        elif p.needs == "생성물":
            need_gen.append(p.what)
        elif p.needs == "배치":
            need_layout.append(p.what)
        elif not p.code:
            need_form.append(p.what)
        else:
            # **규칙도 있고 재료도 있는데 못 잡았다.** 이것만 진짜 문제다
            missed.append(p.code)

    # **한 벌 전체를 채점한다.** 차압은 차압도에, 환기횟수는 환기횟수도에 있다.
    #   일람표는 DXF 가 아니라 곁딸린 파일로 나오므로 **파일 이름도 같이 준다** -
    #   안 주면 이미 내는 것을 '못 냄'으로 찍는다
    dxfs = [p for p in res.files if p.suffix == ".dxf"]
    others = {p.name for p in res.files if p.suffix != ".dxf"}
    # **내용이 있는 표만** 낸 것으로 친다. 빈 표를 '냈다'로 세면 못 그린 것이
    #   낸 것으로 둔갑한다 - 동선 시트에서 이미 겪은 함정이다
    full: set[str] = set()
    for fn in ("실시도면_일람.json", "기류_에어락_인터락.json"):
        f = out / fn
        if not f.exists():
            continue
        try:
            got = json.loads(f.read_text(encoding="utf-8"))
        except Exception:      # noqa: BLE001
            continue
        for k, v in got.items():
            if isinstance(v, list):
                rows = v
            elif isinstance(v, dict):
                # `표` 가 없는 묶음도 있다(훈증구역). **첫 목록 값**을 내용으로 본다 -
                #   `읽을 때`(주의 문장)는 늘 있으므로 그것으로 세면 안 된다
                rows = v.get("표")
                if rows is None:
                    rows = next((x for kk, x in v.items()
                                 if isinstance(x, list) and kk != "읽을 때"), None)
            else:
                rows = None
            if isinstance(rows, list) and rows:
                full.add(k)
    chk = (grade_dxf(dxfs, produced_files=others, nonempty=full) if dxfs
           else {"items": [], "summary": {}})
    (out / "점검표.md").write_text(to_markdown(chk), encoding="utf-8")

    return CaseResult(case=case, out_dir=out,
                      violations=res.selfcheck.violations,
                      caught=caught, missed=missed,
                      need_form=need_form, need_gen=need_gen,
                      need_layout=need_layout, prevented=prevented,
                      checklist=chk, frame=res.frame, place=res.place,
                      rooms=res.drawn_count)


def run_all(out_root: str | Path, cases: list[Case] | None = None
            ) -> list[CaseResult]:
    return [run_case(c, out_root) for c in (cases or ALL)]


def report(results: list[CaseResult]) -> str:
    lines = ["# 가상 발주 리허설 결과", "",
             "실무에 쓰기 전에 전 과정을 돌려 본 기록. "
             "**시나리오·발주처는 전부 가상이다.**", ""]

    tot_planted = sum(len(r.case.planted) for r in results)
    tot_caught = sum(len(r.caught) for r in results)
    tot_missed = sum(len(r.missed) for r in results)
    tot_form = sum(len(r.need_form) for r in results)
    tot_gen = sum(len(r.need_gen) for r in results)
    tot_layout = sum(len(r.need_layout) for r in results)
    tot_prev = sum(len(r.prevented) for r in results)
    lines += [
        f"- 시나리오 {len(results)}건, 심은 결함 {tot_planted}건",
        f"- **잡음 {tot_caught}**",
        f"- **배치가 막음 {tot_prev}** (격자에서는 규칙이 울었는데 CSP 배치에는 "
        "그 상황이 아예 없다)",
        f"- **규칙 잘못 {tot_missed}** (규칙도 있고 재료도 있는데 못 잡음) "
        "<- 이것만 진짜 문제다",
        f"- 질의서 양식을 고쳐야 {tot_form}건",
        f"- 생성기를 고쳐야 {tot_gen}건",
        f"- 배치(CSP)가 있어야 보장 {tot_layout}건",
        "",
        "**못 잡은 이유를 섞지 않는다.** 질의서에 압력 칸이 없으면 압력 규칙은",
        "애초에 판정할 재료가 없고, 우리가 문을 안 만들면 문을 보는 규칙도 그렇다.",
        "규칙 잘못과 재료 부족은 고칠 곳이 다르다.",
        "",
        "**'배치가 막음'을 '잡음'과 합치지 않는다.** 두 판을 따로 돌려서 센다.",
        "",
        "    격자 배치   결함을 그대로 둔다 -> 여기서 규칙이 우는지가 **규칙의 증거**",
        "    CSP 배치    결함을 막는다     -> 여기서 사라지는 것이 **배치의 증거**",
        "",
        "CSP 판만 보면 위반 0건이 나오는데, 그것은 규칙이 옳다는 증거가 아니다.",
        "규칙이 아예 안 돌았어도 0건이다. 그 함정을 피하려고 두 판을 돌린다.",
        "",
    ]

    for r in results:
        c = r.case
        lines += [f"## {c.title}  (`{c.key}`)", "",
                  f"- 발주처(가상): {c.owner}",
                  f"- 방 {r.rooms}개, 용지 {r.frame.get('paper')} "
                  f"축척 1/{r.frame.get('scale_denom')}",
                  f"- 위반 {len(r.violations)}건",
                  f"- 배치 {r.place.get('placer')} (solver "
                  f"`{r.place.get('solver')}`), 등급 구역 "
                  f"{len(r.place.get('zones') or [])}개",
                  f"- 심은 결함 {len(c.planted)} -> 잡음 {len(r.caught)} / "
                  f"배치가 막음 {len(r.prevented)} / "
                  f"규칙 잘못 {len(r.missed)} / 질의서 {len(r.need_form)} / "
                  f"생성기 {len(r.need_gen)} / 배치 {len(r.need_layout)}",
                  ""]
        if c.note:
            lines += [f"> {c.note}", ""]
        lines += ["### 심은 결함", ""]
        for p in c.planted:
            if p.code and p.code in r.caught:
                state = "잡음"
            elif p.code and p.code in r.prevented:
                state = "배치가 막음(격자에서는 규칙이 울었다)"
            elif p.needs == "질의서" or not p.code:
                state = "질의서 양식 필요"
            elif p.needs == "생성물":
                state = "생성기 필요"
            elif p.needs == "배치":
                state = "배치(CSP) 필요"
            else:
                state = "**규칙 잘못(못 잡음)**"
            code = p.code or "(규칙 없음)"
            lines += [f"- [{state}] `{code}` {p.what}", f"  - 근거: {p.why}"]
        lines += [""]
        if r.violations:
            lines += ["### 실제로 난 위반", ""]
            for v in r.violations[:20]:
                lines.append(f"- `{v.get('rule_id')}` "
                             f"[{v.get('severity')}] {v.get('message','')}")
            if len(r.violations) > 20:
                lines.append(f"- … 그리고 {len(r.violations)-20}건 더")
            lines += [""]
        s = r.checklist.get("summary", {})
        if s:
            lines += ["### 실시도면 수준", ""]
            for st in ("CD", "BD", "실시"):
                if st in s:
                    d = s[st]
                    lines.append(f"- {st}: {d['ok']}/{d['total']} 낸다 "
                                 f"(못 냄 {d['missing']}, 사람 판정 {d['manual']})")
            lines += ["", f"자세한 목록: `{r.out_dir.name}/점검표.md`", ""]
    return "\n".join(lines) + "\n"


def write_report(results: list[CaseResult], out_root: str | Path) -> Path:
    out = Path(out_root)
    out.mkdir(parents=True, exist_ok=True)
    md = out / "리허설_결과.md"
    md.write_text(report(results), encoding="utf-8")
    (out / "리허설_결과.json").write_text(json.dumps({
        "cases": [{
            "key": r.case.key, "title": r.case.title, "rooms": r.rooms,
            "violations": len(r.violations),
            "planted": len(r.case.planted),
            "caught": r.caught, "missed": r.missed,
            "need_form": r.need_form, "need_gen": r.need_gen,
            "need_layout": r.need_layout, "prevented": r.prevented,
            "place": r.place,
            "checklist": r.checklist.get("summary", {}),
        } for r in results]}, ensure_ascii=False, indent=1), encoding="utf-8")
    return md
