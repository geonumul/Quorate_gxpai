# -*- coding: utf-8 -*-
"""gxpai - 단일 진입점 CLI (Stage 5 API의 전신).

모든 기능은 CLI로 노출된다. cli.py는 core 함수를 얇게 감싸기만 하며,
그래야 나중에 FastAPI가 껍데기만 추가해 동일 함수를 호출할 수 있다 (docs/34_API_계약.md).

명령 계약(B.3):
  gxpai facility add <zip> --name ... --profile ...
  gxpai inventory <facility_id> [--dxf <name>]
  gxpai profile wizard <facility_id>
  gxpai ingest <facility_id>
  gxpai graph build <facility_id>
  gxpai validate <facility_id> --rules gmp_osd_v1
  gxpai report <facility_id>
  gxpai generate --spec spec.yaml --refs <fid1,fid2>
  gxpai export dxf <run_id>
  gxpai run all <facility_id>
"""
from __future__ import annotations

import argparse
import sys

__version__ = "0.1.0"


def _force_utf8_output() -> None:
    """Windows 콘솔 기본 코드페이지(cp949)에서 한글 출력이 깨지는 것을 막는다.

    Python 은 stdout 인코딩을 콘솔 코드페이지로 잡아, UTF-8 터미널에서 한글이 mojibake 로
    보인다(발주처가 CLI 를 쓸 때도 동일). 진입점에서 UTF-8 로 고정해 항상 정상 출력.
    스트림이 reconfigure 를 지원 안 하면(리다이렉트 등) 조용히 넘어간다.
    """
    import io
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        except (AttributeError, ValueError, io.UnsupportedOperation):
            pass


def _todo(name: str) -> int:
    print(f"[gxpai] '{name}' 은 아직 skeleton 입니다. docs/01_진행상황.md 참조.", file=sys.stderr)
    return 2


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="gxpai", description="GXPAI 도면 자동화 엔진")
    p.add_argument("--version", action="version", version=f"gxpai {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    fac = sub.add_parser("facility", help="시설 등록/관리").add_subparsers(dest="sub", required=True)
    add = fac.add_parser("add", help="zip 등록 + 해제 + 매니페스트")
    add.add_argument("zip")
    add.add_argument("--name", required=True)
    add.add_argument("--profile", required=True)

    inv = sub.add_parser("inventory", help="DXF 레이어/텍스트/블록 인벤토리")
    inv.add_argument("facility_id")
    inv.add_argument("--dxf")

    prof = sub.add_parser("profile", help="프로파일 관리").add_subparsers(dest="sub", required=True)
    prof.add_parser("wizard", help="인벤토리 → 프로파일 초안").add_argument("facility_id")

    sub.add_parser("ingest", help="전체 추출 → DB 적재 (run_id 발급)").add_argument("facility_id")
    sub.add_parser("graph", help="온톨로지 → Neo4j").add_subparsers(dest="sub", required=True)\
        .add_parser("build").add_argument("facility_id")

    val = sub.add_parser("validate", help="violations 검증")
    val.add_argument("facility_id")
    val.add_argument("--rules", default="gmp_osd_v1")

    sub.add_parser("report", help="HTML 리포트").add_argument("facility_id")

    gen = sub.add_parser("generate", help="레퍼런스 기반 배치")
    gen.add_argument("--spec", required=True)
    gen.add_argument("--refs", required=True)

    # 질의서 한 장으로 도면 한 장 (모듈 1 + 3). CSP 전 단계다.
    q = sub.add_parser("plan", help="질의서 -> 배치 -> 자기검증 -> DXF")
    q.add_argument("questionnaire", help="질의서 텍스트 파일(.txt)")
    q.add_argument("-o", "--out", required=True, help="산출물 폴더")
    q.add_argument("--title", default="", help="Project Title")
    q.add_argument("--owner", default="", help="Project Owner")
    q.add_argument("--drawing-title", default="청정도 구분도")
    q.add_argument("--drawing-no", default="")
    q.add_argument("--paper", default="A1", help="A4/A3/A2/A1/A0")
    q.add_argument("--band-mm", type=float, default=48000.0,
                   help="한 띠의 가로 길이(mm)")

    # 가상 발주 리허설. 실무에 쓰기 전에 전 과정을 돌려 본다.
    reh = sub.add_parser("rehearse", help="가상 발주 시나리오로 전 과정 리허설")
    reh.add_argument("-o", "--out", required=True, help="산출물 폴더")
    reh.add_argument("--case", default="", help="한 건만 (sterile_vial 등)")

    exp = sub.add_parser("export", help="산출물 내보내기").add_subparsers(dest="sub", required=True)
    exp.add_parser("dxf").add_argument("run_id")

    run = sub.add_parser("run", help="파이프라인 묶음 실행").add_subparsers(dest="sub", required=True)
    run.add_parser("all", help="ingest→graph→validate→report").add_argument("facility_id")

    return p


def _cmd_facility_add(args) -> int:
    from pathlib import Path

    from .core import registry
    result = registry.add_facility(Path(args.zip), name=args.name, profile_id=args.profile)
    print(f"[facility add] 시설 등록됨: {result['facility_id']}  ({result['name']})")
    print(f"  프로파일: {result['profile_id']}")
    print(f"  도면 {len(result['drawings'])}건:")
    for d in result["drawings"]:
        print(f"    - {d['kind']:9s} {d['filename']}  (지문 {d['sha256'][:12]}…)")
    return 0


def _cmd_inventory(args) -> int:
    from .core import registry
    from .core.config import raw_dir
    from .ingest.inventory import inventory, print_report
    fac = registry.get_facility(args.facility_id)
    if not fac:
        print(f"시설 없음: {args.facility_id}")
        return 1
    raw = raw_dir() / args.facility_id
    for d in fac["drawings"]:
        if args.dxf and args.dxf not in d["filename"]:
            continue
        path = raw / d["filename"]
        if path.exists():
            print_report(inventory(str(path)))
    return 0


def _cmd_profile_wizard(args) -> int:
    import yaml

    from .core import registry
    from .core.config import raw_dir, repo_root
    from .ingest.profile_wizard import build_draft
    fac = registry.get_facility(args.facility_id)
    if not fac:
        print(f"시설 없음: {args.facility_id}")
        return 1
    raw = raw_dir() / args.facility_id
    fp = next((raw / d["filename"] for d in fac["drawings"] if d["kind"] == "floorplan"), None)
    pr = next((raw / d["filename"] for d in fac["drawings"] if d["kind"] == "pressure"), None)
    if not fp:
        print("평면도 도면이 없어 초안을 만들 수 없습니다.")
        return 1
    draft = build_draft(f"{args.facility_id}_draft", str(fp), str(pr) if pr else None)
    out = repo_root() / "profiles" / f"_draft_{args.facility_id}.yaml"
    out.write_text(yaml.safe_dump(draft, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"[profile wizard] 초안 생성: {out}")
    print(f"  방 레이어 후보: {draft['floorplan']['room_layers']}")
    print(f"  번호 패턴: {draft['floorplan']['room_no_regex']}")
    print(f"  층: {draft['floors']}")
    print(f"  장비 레이어 후보: {draft['equipment']['layers']}")
    print("  ※ 초안입니다. 검토, 수정 후 profiles/ 에 정식 배치하세요.")
    return 0


def _cmd_run_all(args) -> int:
    """ingest → graph build → validate → report 순차 실행 (B.3)."""
    from .compliance import engine
    from .core import run
    from .ontology import builder
    from .render import report
    r = run.ingest(args.facility_id)
    print(f"[run all] ingest run_id={r['run_id']} (방 {r['n_merged_rooms']}, 인접 {r['n_adjacency']}, "
          f"화살표↔방 {r['n_pressure_links']})")
    g = builder.build(args.facility_id, run_id=r["run_id"])
    print(f"[run all] graph 노드={g['nodes']} 관계={g['relationships']}")
    v = engine.validate(args.facility_id, ruleset="gmp_osd_v1", run_id=r["run_id"])
    print(f"[run all] violations {v['total']}건 {v['by_rule']}")
    path = report.generate(args.facility_id, run_id=r["run_id"])
    print(f"[run all] report {path}")
    return 0


def _cmd_graph_build(args) -> int:
    from .ontology import builder
    r = builder.build(args.facility_id)
    print(f"[graph build] run_id={r['run_id']}")
    print(f"  노드: {r['nodes']}")
    print(f"  관계: {r['relationships']}")
    return 0


def _cmd_report(args) -> int:
    from .render import report
    path = report.generate(args.facility_id)
    print(f"[report] 생성: {path}")
    return 0


def _cmd_validate(args) -> int:
    from .compliance import engine
    r = engine.validate(args.facility_id, ruleset=args.rules)
    print(f"[validate] run_id={r['run_id']} ruleset={r['ruleset']}")
    print(f"  위반 총 {r['total']}건")
    for rule_id, n in r["by_rule"].items():
        print(f"    {rule_id}: {n}")
    # "0건"과 "잠김"과 "적용 대상 아님"은 **완전히 다르다.**
    #   구분하지 않으면 읽는 사람이 "검사했는데 깨끗하다"로 오해한다.
    if r.get("gated"):
        print(f"  게이트 잠김(컨설턴트 미검수 - 검사 안 함): {', '.join(r['gated'])}")
    if r.get("not_applicable"):
        print("  ⊘ 적용 대상 아님 (제형이 다른 조문):")
        for m in r["not_applicable"]:
            print(f"      {m}")
    if r["skipped"]:
        print(f"  건너뜀(미구현): {', '.join(r['skipped'])}")
    return 0


def _cmd_ingest(args) -> int:
    from .core import run
    r = run.ingest(args.facility_id)
    print(f"[ingest] run_id={r['run_id']}")
    print(f"  처리 도면: {r['drawings_processed']}")
    print(f"  평면도 방 {r['n_floorplan_rooms']} / 차압도 방 {r['n_pressure_rooms']} "
          f"→ 병합 {r['n_merged_rooms']}개 방을 DB에 적재")
    return 0


def _cmd_plan(args) -> int:
    """질의서 -> 도면 한 장. **위반이 있어도 0 을 돌려준다.**

    위반은 실패가 아니다. 산출물이 만들어졌으면 성공이고, 위반 수는 요약에 적힌다.
    도면을 못 만들었을 때만 1 을 돌려준다.
    """
    from pathlib import Path as _P

    from .generate.pipeline import generate_from_questionnaire

    src = _P(args.questionnaire)
    if not src.exists():
        print(f"[없음] {src}")
        return 1
    text = src.read_text(encoding="utf-8-sig", errors="replace")
    res = generate_from_questionnaire(
        text, args.out,
        project_title=args.title, project_owner=args.owner,
        drawing_title=args.drawing_title, drawing_no=args.drawing_no,
        paper=args.paper, band_width_mm=args.band_mm)
    sev = res.selfcheck.by_severity()
    print(f"방 {res.room_count}실 -> 그린 방 {res.drawn_count}개 / "
          f"인접쌍 {res.selfcheck.pairs}")
    print(f"용지 {res.frame['paper']} 축척 1/{res.frame['scale_denom']}")
    print("자기검증: " + ("위반 없음" if not sev else
                       " / ".join(f"{k} {v}" for k, v in sev.items())))
    for w in res.frame.get("warnings", []):
        print(f"  [경고] {w}")
    for f in res.files:
        print(f"  {f}")
    print("  ※ 위반 0건은 '안전하다'가 아니다. 요약.md 의 '읽을 때 조심할 것'을 볼 것")
    return 0


def _cmd_rehearse(args) -> int:
    """가상 발주 리허설. **규칙 잘못이 있으면 1 을 돌려준다.**

    질의서 양식·생성기·배치 때문에 못 잡은 것은 실패가 아니다(고칠 곳이 다르다).
    규칙도 있고 재료도 있는데 못 잡은 것만 실패다.
    """
    from .scenario.cases import ALL, by_key
    from .scenario.rehearsal import run_all, write_report

    cases = ALL
    if args.case:
        c = by_key(args.case)
        if c is None:
            print(f"[없음] 시나리오 '{args.case}'. "
                  f"쓸 수 있는 것: {', '.join(x.key for x in ALL)}")
            return 1
        cases = [c]

    results = run_all(args.out, cases)
    md = write_report(results, args.out)
    missed = sum(len(r.missed) for r in results)
    print(f"시나리오 {len(results)}건")
    for r in results:
        s = r.checklist.get("summary", {})
        cd = s.get("CD", {})
        print(f"  {r.case.key:<14} 방 {r.rooms:>3} 위반 {len(r.violations):>2} "
              f"| 잡음 {len(r.caught)} 배치가막음 {len(r.prevented)} "
              f"규칙잘못 {len(r.missed)} "
              f"질의서 {len(r.need_form)} 생성기 {len(r.need_gen)} "
              f"배치 {len(r.need_layout)} "
              f"| CD {cd.get('ok', 0)}/{cd.get('total', 0)}")
    print(f"  -> {md}")
    if missed:
        print(f"  [실패] 규칙 잘못 {missed}건 - 규칙도 있고 재료도 있는데 못 잡았다")
    return 1 if missed else 0


def main(argv: list[str] | None = None) -> int:
    _force_utf8_output()
    args = build_parser().parse_args(argv)
    sub = getattr(args, "sub", "") or ""
    if args.command == "facility" and sub == "add":
        return _cmd_facility_add(args)
    if args.command == "inventory":
        return _cmd_inventory(args)
    if args.command == "profile" and sub == "wizard":
        return _cmd_profile_wizard(args)
    if args.command == "ingest":
        return _cmd_ingest(args)
    if args.command == "validate":
        return _cmd_validate(args)
    if args.command == "report":
        return _cmd_report(args)
    if args.command == "graph" and sub == "build":
        return _cmd_graph_build(args)
    if args.command == "run" and sub == "all":
        return _cmd_run_all(args)
    if args.command == "plan":
        return _cmd_plan(args)
    if args.command == "rehearse":
        return _cmd_rehearse(args)
    # 나머지는 아직 골격.
    return _todo(f"{args.command} {sub}".strip())


if __name__ == "__main__":
    raise SystemExit(main())
