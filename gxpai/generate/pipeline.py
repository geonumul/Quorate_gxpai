"""질의서 -> 도면 한 장. **생성 사슬을 하나의 호출로 묶는다.** 신규 (2026-07-30).

    질의서(docx 텍스트) -> PlanSpec -> 격자 배치 -> 자기검증 -> DXF + 요약

## 왜 묶나

조각이 다 있는데 이어 붙이는 코드가 데모 스크립트에만 있었다. 그러면 CLI 에 붙일 수도,
시험으로 고정할 수도 없다. 그리고 **자기검증 결과를 산출물과 함께** 내놓아야 한다 -
DXF 만 주면 검수자가 "이게 규칙을 지키는지" 알 수 없다.

## 무엇을 내놓나

    <out>/청정도구분도.dxf      도면
    <out>/planspec.json        질의서에서 읽은 방 목록(원문 비고 포함)
    <out>/selfcheck.json       자기검증 결과(규칙별 위반)
    <out>/요약.md              사람이 먼저 읽을 것

## 하지 않는 것

- **위반이 있어도 DXF 를 만든다.** 만들지 않으면 무엇이 잘못됐는지 볼 수 없다.
  대신 요약 첫 줄에 위반 수를 적는다.
- 자기검증에 **규칙을 골라 끼우지 않는다.** 호출자가 준다. 기본값은
  `default_rules()` 가 주는 것이고 그것이 무엇인지 요약에 적는다.
- 축척·용지를 우리가 정하지 않는다. 주면 쓰고, 안 주면 `fit_scale` 이 계산한다.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from pathlib import Path

from ..ingest.llm_parse import parse as parse_any
from ..ingest.questionnaire import to_planspec
from .airflow import build as build_airflow
from .airflow import draw_arrows, draw_interlocks
from .assign import FIRST_STEP_PA, STEP_PA, ahu_table
from .assign import assign as assign_values
from .csp import place as csp_place
from .detail import area_summary, draw_dimensions
from .detail import build as build_detail
from .doors import place_doors, to_adjacency, to_schedule
from .dxf_writer import SheetSpec, save
from .egress import place_stairs
from .egress import to_shapes as stair_shapes
from .flows import build_flows, crossings, gowning_bypass
from .flows import build_sheet as build_flow_sheet
from .fumigation import build as build_fumigation
from .fumigation import to_table as fumigation_table
from .importance import build as build_importance
from .importance import to_table as importance_table
from .layout_grid import layout
from .observation import build as build_observation
from .observation import to_table as observation_table
from .openings import build as build_openings
from .openings import draw as draw_openings
from .selfcheck import SelfCheckResult
from .selfcheck import run as selfcheck_run
from .sheet_frame import GridSpec, TitleBlock, draw_frame
from .sheets import KINDS, build_sheet, count_values
from .structure import build as build_structure
from .structure import draw as draw_columns
from .structure import to_table as structure_table
from .utility import build as build_utility
from .utility import draw as draw_utility
from .utility import to_table as utility_table

# 함께 뽑는 시트. 실제 세트가 이 넷을 같은 평면 위에 얹는다(-004 ~ -008).
SHEET_ORDER = ("cleanliness", "pressure", "ach", "hvac", "height", "importance")

# 방별 값이 0건인 시트를 어떻게 할지. **조용히 넘어가는 선택지는 없다.**
#
#   skip  안 내보낸다. 대신 `안 낸 시트` 로 도면 일람과 요약에 적는다
#   mark  내보내되 도면 목록 비고와 범례에 `내용 없음` 을 박는다
#
# 기본은 `skip` 이다. 도곽·문·치수가 다 그려진 시트는 **파일만 보면 멀쩡해서**
# 받는 사람이 값도 있다고 읽는다. 목록에서 아예 빼고 뺐다는 사실을 적는 편이
# 오해가 적다. 평면이라도 필요하면 `mark` 로 부른다.
EMPTY_SHEET_POLICY = ("skip", "mark")
# 동선 종합도의 이름. **파일명·도곽·도면 목록·요약이 이 하나를 쓴다.**
#   문자열을 세 군데 따로 박아 뒀더니 이름이 서로 달라졌다
FLOW_SHEET_TITLE = "동선 종합도"
EMPTY_SHEET_NOTE = ("**내용 없음** - 이 시트에 적을 방별 값이 0건이다. "
                    "값이 없는 것이지 0 인 것이 아니다")


def default_rules():
    """기본 자기검증 규칙. **무엇을 켰는지 요약에 적힌다.**

    `PRES-002` 는 차압을 배정한 뒤에야 켤 수 있다. 그리고 켤 값이 있다.
    등급 두 칸 점프가 나면 25Pa 차가 생기고 그것은 `10~15Pascal(12.5±2.5)` 을
    벗어난다 - **배치의 문제를 압력이 드러낸다.** 자기 값을 자기가 확인하는
    시늉이 아니라, 인접이라는 다른 축이 배정을 반증하는 구조다.

    `ADJ-002`(갱의실 우회)는 **문을 놓은 뒤에야** 켤 수 있다. `via_door=True` 인
    쌍만 보기 때문이다. `doors.py` 가 생기기 전에는 켜도 0건이었고, 그 0건이
    '우회로가 없다'로 읽히면 안 됐다. 이제 재료가 있으니 켠다.

    `HVAC-001` 은 여전히 켜지 않는다. 우리가 등급에서 배정한 환기횟수를 풍량으로
    바꿔 넣고 다시 환기횟수로 나누면 **반드시 통과한다.** 그런 통과는 증거가 아니다.
    실제 급기 풍량(장비 선정)이 생기면 그때 켠다.
    """
    from ..compliance.checks import adj_001, adj_002, adj_007, pres_002

    return [
        ("ADJ-001", lambda p, v, c: adj_001.evaluate(p, v, c)),
        ("ADJ-002", lambda p, v, c: adj_002.evaluate(p, v, c)),
        ("ADJ-007", lambda p, v, c: adj_007.evaluate(p, v, c)),
        ("PRES-002", lambda p, v, c: pres_002.evaluate(p, v, c)),
    ]


GRADE_RANK = {"A": 5, "B": 4, "C": 3, "D": 2, "CNC": 1, "NC": 0}

DEFAULT_RULE_CFG: dict[str, dict] = {
    "ADJ-001": {"grade_rank": GRADE_RANK, "max_jump": 1},
    # 청정실로 볼 최저 서열. D 이상이 청정등급이 부여된 작업실이다
    "ADJ-002": {"grade_rank": GRADE_RANK, "clean_min_rank": GRADE_RANK["D"]},
    "ADJ-007": {"clean_grades": ["D"], "outside_grades": ["NC"]},
    # 1068·1089 주기: "청정도가 변경되는 구역의 실간차압 : 10~15Pascal"
    #   같은 등급끼리는 동압(0)이 정상이다 - `same_grade_equal_ok`.
    #
    #   `grade_floor` 를 처음에 CNC 로 뒀다가 NC<->CNC 경계에서 거짓 위반이 났다.
    #   도면 주기가 답을 갖고 있었다: **"실간차압 설정 구역: Grade D(At Rest)
    #   이상 구역에만 설정 (CNC 이하는 필요시 자가기준 관리)".**
    #   우리가 고를 값이 아니라 도면이 정한 값이다. D 로 바로잡았다.
    "PRES-002": {"diff_grade_pa": [10, 15], "same_grade_equal_ok": True,
                 "grade_rank": GRADE_RANK, "grade_floor": "D"},
}


def _pressure_step(cfg: dict) -> tuple[float, float]:
    """검사 기준에서 **생성기가 쓸 계단 값**을 뽑는다. `(첫 칸, 그다음 간격)`.

    ## 왜 이런 것이 필요한가

    생성기는 979 도면 실측 계단(첫 칸 7.5Pa)을 썼고 검사기는 1068·1089 주기의
    `10~15Pa` 로 봤다. **서로 다른 시설의 값이라 우리 도면이 우리 규칙에 걸렸다** -
    실제 발주처 질의서로 돌렸더니 CNC->D 경계에서 위반 9건이 났다.

    ## [주의] 이렇게 하면 **PRES-002 가 순환 검사가 된다**

    검사 기준에서 값을 만들어 놓고 그 값을 같은 기준으로 검사하면 **반드시 통과한다.**
    `HVAC-001` 을 못 켠 이유와 정확히 같다(환기횟수를 배정해 놓고 풍량으로 바꿔
    다시 나누면 언제나 맞는다).

    **그래서 통과를 자랑하면 안 된다.** 요약에 그렇게 적는다.
    이 검사가 뜻을 가지려면 **발주처가 준 압력**이나 **도면에서 읽은 압력**이라야 한다.

    범위 `[lo, hi]` 를 받으면 가운데를 쓴다 - 하한에 딱 붙이면 반올림 한 번에
    미달이 된다.

    ## [함정] `999` 는 상한이 아니라 "상한 없음" 이다

    발주처 프로파일이 `[12, 999]` 로 적는다(자사규정·URS 가 `12Pa 이상` 이라
    상한이 없어서다). 이걸 진짜 상한으로 읽으면 가운데가 **505.5Pa** 가 된다.
    시험이 잡았다. 실제 청정실 차압은 100Pa 를 넘지 않으므로 그 위는
    "상한 없음" 으로 본다.
    """
    # 실제 청정실 차압의 물리적 상한. 이보다 크면 "상한 없음" 표기다
    NO_CAP = 100.0
    rng = cfg.get("diff_grade_pa")
    if not rng:
        return FIRST_STEP_PA, STEP_PA          # 기준이 없으면 979 실측 그대로
    lo = float(rng[0])
    hi = float(rng[1]) if len(rng) > 1 and float(rng[1]) <= NO_CAP else lo * 1.25
    mid = round((lo + hi) / 2.0, 1)
    return mid, mid


@dataclass
class GenerateResult:
    out_dir: Path
    room_count: int
    drawn_count: int
    selfcheck: SelfCheckResult
    frame: dict
    files: list[Path] = field(default_factory=list)
    sheets: list[Path] = field(default_factory=list)
    place: dict = field(default_factory=dict)


def _value_report(assigns) -> dict:
    """값마다 출처를 적고 **발주처에 물을 것을 추린다.**

    발주처 값(`GXPAI_CLIENT_VALUES`, `{방번호:{키:값}}` JSON)이 있으면 우리
    제안을 밀어낸다. 없으면 전부 `proposal` 이라 **확정이 하나도 없다** -
    그 사실이 산출물에 그대로 나와야 한다.
    """
    import json
    import os
    from collections import defaultdict

    from ..core.value import resolve, to_table, unresolved
    from .assign import to_values

    client = {}
    p = os.environ.get("GXPAI_CLIENT_VALUES", "")
    if p and Path(p).exists():
        client = json.loads(Path(p).read_text(encoding="utf-8"))

    by = defaultdict(list)
    for v in to_values(assigns, client=client):
        by[(v.room_no, v.key)].append(v)
    rs = [resolve(g) for g in by.values()]
    tbl = to_table(rs)
    fixed = sum(1 for t in tbl if t["확정인가"])
    return {
        "발주처값": bool(client),
        "확정": fixed, "제안": len(tbl) - fixed,
        "물어볼 것": unresolved(rs),
        "표": tbl,
        "판단": (f"값 {len(tbl)}개 중 **확정 {fixed}개, 제안 {len(tbl) - fixed}개**. "
               + ("발주처 값이 없어 **전부 제안이다** - `GXPAI_CLIENT_VALUES` 로 "
                  "주면 그것이 이긴다" if not client else
                  "발주처 값이 우리 제안을 밀어냈다. **진 값도 남겼다** - "
                  "어긋난 것 자체가 물어볼 거리다")),
    }


def _precedent_review(spec_rooms) -> dict:
    """도면에서 배운 관례와 대조. **없으면 없다고 적는다.**"""
    import os

    from ..learn import precedent as P

    path = os.environ.get("GXPAI_PRECEDENT", "")
    if not path:
        return {"대조": False,
                "이유": "관례 코퍼스 경로(`GXPAI_PRECEDENT`)가 없다. "
                      "**대조를 안 했다** - 통과한 것이 아니다"}
    cp = P.load(path)
    if cp is None:
        return {"대조": False,
                "이유": f"관례 코퍼스 파일이 없다: {path}. **대조를 안 했다**"}
    found = P.review(spec_rooms, cp)
    gone = P.missing_rooms(spec_rooms, cp)
    return {"대조": True, "시설": sorted(cp.facilities()),
            "다른 것": found,
            # **빠진 방을 짚기만 한다.** 만들어 넣으면 없는 방을 그리는 것이 된다
            "빠진 방": gone,
            "이유": (f"도면 {len(cp.facilities())}곳과 대조했다. "
                   "**값을 고치지 않았고 방을 만들어 넣지도 않았다** - "
                   "질의서가 이긴다")}


def generate_from_questionnaire(
    text: str,
    out_dir: str | Path,
    *,
    project_title: str = "",
    project_owner: str = "",
    drawing_title: str = "청정도 구분도",
    drawing_no: str = "",
    paper: str = "A1",
    band_width_mm: float = 48_000.0,
    grid: GridSpec | None = None,
    sheet: SheetSpec | None = None,
    rules=None,
    rule_cfg: dict | None = None,
    sheet_kinds: tuple[str, ...] = SHEET_ORDER,
    empty_sheets: str = "skip",
    placer: str = "csp",
    allow_llm: bool = False,
    profile=None,
) -> GenerateResult:
    """질의서 텍스트 하나로 도면 **한 벌**과 검증 결과를 만든다.

    `profile` 을 주면 등급표·낱말표·규칙 설정이 그것에서 온다
    (`core/profile.py`). 안 주면 코드 기본값이다 - **낱말표는 없어도 돌지만
    덜 잡는다.** 무균 시설이면 `profiles/gmp_sterile_v1.json` 을 줘야 한다.

    `placer='csp'` 가 기본이다. 복도를 뼈대로 등급 구역을 잇는다.
    `'grid'` 는 CSP 앞의 첫 배치기다 - **일부러 나쁜 배치**를 볼 때만 쓴다
    (리허설이 "규칙이 잡나"를 확인할 때).

    `empty_sheets='skip'`(기본)이면 **방별 값이 0건인 시트를 안 낸다.**
    `'mark'` 면 내되 도면 목록 비고와 범례에 `내용 없음` 을 박는다.
    어느 쪽이든 뺐다는/비었다는 사실이 도면 일람과 요약에 적힌다 -
    **조용히 넘어가는 길은 없다.**
    """
    if empty_sheets not in EMPTY_SHEET_POLICY:
        raise ValueError(f"empty_sheets 는 {EMPTY_SHEET_POLICY} 중 하나여야 한다: "
                         f"{empty_sheets!r}")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # 표를 먼저 읽고, 못 읽었을 때만 LLM 으로 간다(`allow_llm=True` 일 때).
    #   **기본은 꺼져 있다** - 재현성이 기본값이어야 한다
    pr_parse = parse_any(text, allow_llm=allow_llm)
    spec_rooms = pr_parse.rooms
    planspec = to_planspec(spec_rooms, project=project_title)
    if placer == "grid":
        shapes = layout(spec_rooms, band_width_mm=band_width_mm)
        place_info: dict = {"placer": "grid", "solver": "", "warnings": [],
                            "zones": []}
    else:
        pr = csp_place(spec_rooms)
        shapes = pr.rooms
        place_info = {"placer": "csp", "solver": pr.solver,
                      "warnings": pr.warnings, "zones": pr.zones}
    # **검사 기준과 같은 계단을 쓴다.** 안 그러면 우리 도면이 우리 규칙에 걸린다
    _fs, _st = _pressure_step((rule_cfg or DEFAULT_RULE_CFG).get("PRES-002") or {})
    assigns = assign_values(shapes, step_pa=_st, first_step_pa=_fs)
    # 중요도 LEVEL 1~5. **등급이 아니라 노출 여부가 먼저 정한다**(864 범례 a-b-c).
    #   그래서 배정값이 아니라 도형에 싣는다
    imp = build_importance(shapes, profile=profile)
    obs = build_observation(shapes, profile=profile)
    # 기둥. **그리드 교점에 선다.** 크기와 구조 종류는 안 정한다
    st = build_structure(shapes, grid)
    # 훈증구역. **Grade B 가 대상**이고 벽체 사양을 바꾼다(1068 A09)
    fm = build_fumigation(shapes, profile=profile)
    _lv = {i.room_no: i.level for i in imp.items}
    for s in shapes:
        s.importance_level = _lv.get(s.room_no)

    # 문. **이것이 있어야 `via_door` 가 채워지고 문을 보는 규칙이 판정한다.**
    #   격자 배치에는 복도가 없어 문이 안 나온다 - 그때는 예전처럼 None 이다
    dr = place_doors(shapes)
    # 피난계단. **계단이 없으면 비상탈출동선도 EGR-001 도 못 돈다.**
    #   계단을 붙이고 문을 다시 놓는다 - 계단도 복도로 나가야 한다
    eg = place_stairs(shapes, dr.doors)
    if eg.stairs:
        shapes = [*shapes, *stair_shapes(eg)]
        assigns = assign_values(shapes, step_pa=_st, first_step_pa=_fs)
        dr = place_doors(shapes)
    place_info["parser"] = {"source": pr_parse.source, "이유": pr_parse.reason,
                            "버린 방": pr_parse.dropped, "관찰": pr_parse.note}
    place_info["stairs"] = len(eg.stairs)
    place_info["egress_far"] = eg.far_rooms
    place_info["warnings"] = [*place_info["warnings"], *(
        [n for n in eg.notes if n.startswith("**")] if eg.far_rooms else [])]
    place_info["doors"] = len(dr.doors)
    place_info["warnings"] = [*place_info["warnings"], *dr.warnings]
    pairs = to_adjacency(dr.doors, shapes) if dr.doors else None

    # 기류·에어락 유형·인터락. **셋 다 이미 가진 것에서 나온다**
    af = build_airflow(shapes, dr.doors, assigns)
    op = build_openings(shapes, dr.doors, assigns, af.arrows)
    ut = build_utility(shapes)

    # 같은 평면에 값만 갈아 끼운다. **도곽 번호는 시트마다 다르다.**
    sheets: list[Path] = []
    frame: dict = {}
    sheet_rows: list[dict] = []      # 낸 시트 (도면명, 값 수)
    empty_rows: list[dict] = []      # **값 0건인 시트.** 냈든 안 냈든 여기 남는다
    # **그리기 전에 다 센다.** 그린 뒤에 세면 이미 파일이 나가 있다
    n_of = {k: count_values(shapes, assigns, k) for k in sheet_kinds}
    # 전부 0건이면 첫 장만은 낸다. **도면 0장짜리 산출물은 산출물이 아니고**,
    #   용지·축척(도곽)이 첫 장에서 나온다. 대신 `내용 없음` 을 박는다.
    #   방이 아예 없을 때(질의서에 표가 없다) 여기로 온다
    keep_first = not any(n_of.values())
    for kind in sheet_kinds:
        sk = KINDS[kind]
        # **제목은 시트 종류에 붙인다.** 예전엔 내보내는 순서(i==0)에 붙였는데,
        #   빈 시트를 거르면 그 자리가 밀려 엉뚱한 시트가 호출자 제목을 쓴다
        first = kind == sheet_kinds[0]
        title = drawing_title if first else sk.title
        n_val = n_of[kind]
        if n_val == 0:
            emit = empty_sheets == "mark" or (keep_first and first)
            empty_rows.append({
                "도면명": title, "종류": kind, "값": 0, "낸다": emit,
                "이유": (f"방 {len(shapes)}개 중 이 시트에 적을 값이 **0건**이다. "
                       f"{sk.title} 값은 배정하지 않고 질의서·도면이 준 것만 쓴다"
                       + (" - 모든 시트가 0건이라 **도곽이라도 남기려고 첫 장만 냈다**"
                          if emit and empty_sheets != "mark" else "")),
            })
            if not emit:
                continue
        # 제목을 `SheetSpec` 에도 실어야 범례가 도곽과 같은 이름을 쓴다
        sp = replace(sheet, title=title) if (first and sheet) \
            else SheetSpec(title=title)
        i = len(sheets)              # 도면번호는 **실제로 낸 시트**를 따라 붙는다
        doc = build_sheet(shapes, assigns, kind, sp, doors=dr.doors,
                          empty_note=EMPTY_SHEET_NOTE if n_val == 0 else "")
        # **치수선은 모든 시트에 넣는다.** 실시도면 필수 항목이고,
        #   한 장에만 넣으면 나머지 시트가 시공에 못 쓰인다
        if shapes:
            for ly in ("치수", "기류", "인터락", "패스박스", "차압계", "사용점",
                       "구조"):
                if ly not in doc.layers:
                    doc.layers.add(ly)
            draw_dimensions(doc.modelspace(), shapes)
            draw_arrows(doc.modelspace(), af.arrows)
            draw_interlocks(doc.modelspace(), af.interlocks, shapes)
            draw_openings(doc.modelspace(), op)
            draw_utility(doc.modelspace(), ut, shapes)
            draw_columns(doc.modelspace(), st)
        f = draw_frame(
            doc, [s.polygon for s in shapes],
            TitleBlock(project_owner=project_owner, project_title=project_title,
                       drawing_title=title,
                       drawing_no=_sheet_no(drawing_no, i),
                       paper=paper),
            grid)
        if i == 0:
            frame = f
        # 파일명·도곽·도면 목록·범례가 **한 이름**을 쓴다. 예전엔 파일명만
        #   `title`, 범례는 종류 이름이라 한 파일에 제목이 둘이었다
        p = out / f"{title}.dxf"
        save(doc, p)
        sheets.append(p)
        sheet_rows.append({"도면명": title, "종류": kind, "값": n_val})

    # 동선 9종. **문 그래프 위의 경로**라 문이 있어야 나온다
    fr = build_flows(shapes, dr.doors)
    if fr.flows:
        fdoc = build_flow_sheet(shapes, fr.flows, FLOW_SHEET_TITLE,
                                doors=dr.doors)
        draw_frame(fdoc, [s.polygon for s in shapes],
                   TitleBlock(project_owner=project_owner,
                              project_title=project_title,
                              drawing_title=FLOW_SHEET_TITLE,
                              drawing_no=_sheet_no(drawing_no, len(sheets)),
                              paper=paper), grid)
        fp = out / f"{FLOW_SHEET_TITLE}.dxf"
        save(fdoc, fp)
        sheets.append(fp)
        # **동선 종합도도 낸 시트다.** 요약이 값 시트만 세는 바람에
        #   "6장" 이라 적고 파일은 7개가 나갔다
        sheet_rows.append({"도면명": FLOW_SHEET_TITLE, "종류": "flow",
                           "값": len(fr.flows)})
    place_info["sheets"] = sheet_rows
    place_info["sheets_empty"] = empty_rows
    place_info["empty_sheet_policy"] = empty_sheets
    place_info["flows"] = [f.key for f in fr.flows]
    place_info["flows_missing"] = [{"동선": t, "이유": w} for t, w in fr.missing]
    place_info["flow_review"] = [*gowning_bypass(fr.flows, shapes),
                                 *crossings(fr.flows)]
    # 관례 대조. **값을 고치지 않는다** - 질의서가 이긴다. 다를 때 짚기만 한다.
    #   코퍼스는 저장소 밖에 있다(고객 시설의 방 이름이 들어 있다).
    #   없으면 조용히 넘어가되, **없었다는 것을 적어 둔다** - 대조를 한 것처럼
    #   보이면 안 된다
    place_info["precedent"] = _precedent_review(spec_rooms)
    # 값의 출처. **이긴 값만 내면 거짓말이 된다** - 진 값과 충돌을 같이 낸다
    place_info["values"] = _value_report(assigns)

    res = selfcheck_run(shapes, rules or default_rules(),
                        rule_cfg or DEFAULT_RULE_CFG, assigns=assigns,
                        pairs=pairs)

    ps = out / "planspec.json"
    ps.write_text(json.dumps(planspec, ensure_ascii=False, indent=1),
                  encoding="utf-8")
    sc = out / "selfcheck.json"
    sc.write_text(json.dumps(
        {"rooms": res.rooms, "pairs": res.pairs,
         "by_severity": res.by_severity(),
         # **판정 못 한 것을 따로 낸다.** 안 내면 통과와 구별이 안 된다
         "판정": res.verdict(),
         "다 판정했나": res.complete,
         # **규칙마다 몇 건을 봤나.** 0 이면 "볼 것이 없었다" 는 뜻이고
         #   그건 통과가 아니다. `None` 은 "셈하는 법을 모른다" 다
         "규칙별_적용대상": res.scope,
         "볼_것이_없었던_규칙": res.blind(),
         "판정_못_함": res.blocked,
         "violations": res.violations}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    fj = out / "동선.json"
    fj.write_text(json.dumps({
        "낸 동선": [{"key": f.key, "제목": f.title, "경로": f.path,
                  "근거": f.basis, "왜": f.note} for f in fr.flows],
        "못 낸 동선": place_info["flows_missing"],
        "검토": place_info["flow_review"],
        "판단": ("**최단경로다.** 실제 설계자는 최단이 아니라 오염 흐름으로 정한다 - "
               "폐기물은 일부러 먼 길로 돌린다. 확정으로 읽으면 안 된다"),
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    det = build_detail(shapes, sheets, drawing_no,
                       frame.get("scale_denom"))
    dt = out / "실시도면_일람.json"
    dt.write_text(json.dumps({
        "면적표": [vars(a) for a in det.areas],
        "면적 합계": area_summary(det.areas),
        "벽체 일람": det.walls,
        # 구조. **기둥 자리만 안다** - 단면과 구조 종류는 우리가 안 정한다
        "구조": structure_table(st),
        "도면 목록": _mark_empty(det.sheets, sheet_rows),
        # **안 낸 시트를 목록 옆에 붙인다.** 목록에서 빠진 것을 아무도 못 보면
        #   빈 시트를 걸러 낸 것이 '그런 시트는 원래 없다'로 읽힌다
        "안 낸 시트": [r for r in empty_rows if not r["낸다"]],
        "읽을 때": [*det.notes, *_sheet_notes(empty_rows)],
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    aj = out / "기류_에어락_인터락.json"
    aj.write_text(json.dumps({
        "기류 화살표": [vars(a) for a in af.arrows],
        "에어락 유형": af.airlocks,
        "인터락": af.interlocks,
        "AHU 일람": ahu_table(assigns),
        "피난계단": [{"방번호": s.room_no, "이름": s.name,
                  "담당 실수": len(s.serves), "근거": s.basis}
                 for s in eg.stairs],
        "보행거리 초과": eg.far_rooms,
        "사용점": utility_table(ut),
        "중요도": {"표": importance_table(imp), "주의": imp.notes,
                 "못 정한 방": imp.unknown},
        # 관찰설비. **자리는 안 정한다** - 1089 주기가 기본설계에서 정한다고 적었다
        "관찰설비": {"표": observation_table(obs), "주의": obs.notes},
        # 훈증구역. **필수와 선택을 나눈다** - 한 칸에 담으면 선택이 필수로 굳는다
        "훈증구역": _fumigation_block(fm),
        "패스박스": [vars(x) for x in op.pass_boxes],
        "차압계": [vars(x) for x in op.gauges],
        "읽을 때": [*af.notes, *op.notes, *eg.notes, *ut.notes],
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    ds = out / "문_일람표.json"
    ds.write_text(json.dumps(to_schedule(dr.doors, shapes),
                             ensure_ascii=False, indent=1), encoding="utf-8")
    md = out / "요약.md"
    md.write_text(_summary(planspec, shapes, res, frame,
                           [rid for rid, _ in (rules or default_rules())],
                           sheet_kinds, place_info),
                  encoding="utf-8")

    return GenerateResult(out_dir=out, room_count=len(spec_rooms),
                          drawn_count=len(shapes), selfcheck=res,
                          frame=frame,
                          files=[*sheets, ps, sc, ds, fj, dt, aj, md],
                          sheets=sheets, place=place_info)


def _mark_empty(rows: list[dict], sheet_rows: list[dict]) -> list[dict]:
    """도면 목록의 `비고` 에 **내용 없음**을 박는다.

    `empty_sheets='mark'` 로 빈 시트를 그래도 냈을 때 쓴다. 목록에 줄만 있고
    비고가 비어 있으면 **받는 사람은 값이 있다고 읽는다.**
    `detail.sheet_index` 가 도면명으로 줄을 만드니 그 이름으로 맞춘다.
    """
    n_by = {r["도면명"]: r.get("값", 0) for r in sheet_rows}
    for row in rows:
        if n_by.get(row.get("도면명")) == 0:
            row["비고"] = EMPTY_SHEET_NOTE
    return rows


def _sheet_notes(empty_rows: list[dict]) -> list[str]:
    """빈 시트를 어떻게 했는지 한 줄로. **0건이면 아무 말도 안 한다.**

    `낸다` 로 가른다. 정책만 보고 가르면 '전부 0건이라 첫 장만 남긴' 시트가
    안 낸 것으로 적혀 목록과 어긋난다.
    """
    out = []
    gone = [r["도면명"] for r in empty_rows if not r["낸다"]]
    kept = [r["도면명"] for r in empty_rows if r["낸다"]]
    if gone:
        out.append(f"**값이 0건이라 안 낸 시트 {len(gone)}장: {', '.join(gone)}.** "
                   "도곽과 평면은 그릴 수 있지만 그 시트가 말하려는 값이 하나도 없다. "
                   "시트가 있으면 값도 있다고 읽히므로 목록에서 뺐다 - "
                   "**빼야 할 것이 아니라 채워야 할 것이면 그 값을 발주처가 줘야 한다**")
    if kept:
        out.append(f"**값이 0건인 채로 낸 시트 {len(kept)}장: {', '.join(kept)}.** "
                   "도면 목록 비고와 범례에 `내용 없음` 을 박아 뒀다 - "
                   "평면·문·치수는 맞지만 그 시트가 말하려는 값은 없다")
    return out


def _fumigation_block(fm) -> dict:
    """훈증 표 + **해당 없음 판정.**

    0건인데 아무 말이 없으면 '검토를 안 했다'와 구별이 안 된다. 묶음 키만
    있고 안이 빈 것을 받는 사람은 '아직 안 채운 칸'으로 읽는다.
    """
    t = fumigation_table(fm)
    n = len(t.get("훈증구역") or [])
    pb = len(t.get("훈증 패스박스") or [])
    if n == 0 and pb == 0:
        t["판정"] = ("**해당 없음.** 훈증 대상 구역 0건, 패스박스 0건, "
                    "벽체 사양 영향 없음. Grade B 이상 구역이 없는 시설이라 "
                    "**대상이 없는 것**이지 검토를 빠뜨린 것이 아니다. "
                    "무균 시설인데 0건이면 등급 배정부터 봐야 한다")
    else:
        t["판정"] = (f"훈증 대상 구역 {n}개, 패스박스 {pb}개. "
                    "**벽체 사양이 달라진다** - 규격은 발주처와 판넬 제조사가 정한다")
    return t


def _sheet_no(base: str, i: int) -> str:
    """도면번호 끝의 일련번호를 시트마다 올린다. `GX-CD-004` -> `-005`.

    끝이 숫자가 아니면 **손대지 않는다.** 발주처 번호 체계를 우리가 지어내면 안 된다.
    """
    if not base or i == 0:
        return base
    head, _, tail = base.rpartition("-")
    if not head or not tail.isdigit():
        return base
    return f"{head}-{int(tail) + i:0{len(tail)}d}"


def _summary(planspec: dict, shapes, res: SelfCheckResult, frame: dict,
             rule_ids: list[str], sheet_kinds=SHEET_ORDER,
             place_info: dict | None = None) -> str:
    sev = res.by_severity()
    # **"위반 없음"만 적으면 거짓말이 될 수 있다.** 판정 못 한 것을 같이 적는다
    head = ("위반 없음" if not res.violations
            else " / ".join(f"{k} {v}" for k, v in sev.items()))
    if res.blocked:
        head += f" (**판정 못 함 {len(res.blocked)}건**)"
    area = sum(getattr(s, "area_m2_est", 0.0) for s in shapes)
    lines = [
        "# 생성 결과 요약",
        "",
        f"- **자기검증: {head}**",
        f"- 질의서 방 {planspec['room_count']}실 "
        f"(필요 {planspec['needed_count']} / 등급있음 {planspec['graded_count']})",
        f"- 그린 방 {len(shapes)}개, 인접쌍 {res.pairs}개",
        f"- 추정 연면적 {area:,.0f} ㎡ "
        "(**추정이다.** 질의서가 면적을 주지 않아 인원수·장비수량·보관량으로 낸 값)",
        f"- 용지 {frame['paper']}, 축척 1/{frame['scale_denom']}, "
        f"평면 {frame['plan_w_mm']:,.0f} x {frame['plan_h_mm']:,.0f} mm",
        f"- 켠 규칙: {', '.join(rule_ids)}",
    ]
    pi = place_info or {}
    # **낸 시트를 실제로 센다.** 예전엔 `sheet_kinds` 길이를 적어 "6장" 이라
    #   써 놓고 동선 종합도까지 7개 파일이 나갔다. 세는 것과 내는 것이 달랐다
    rows = pi.get("sheets")
    if rows is None:                      # 옛 호출자(요약만 다시 그릴 때)
        rows = [{"도면명": KINDS[k].title, "값": -1} for k in sheet_kinds]
    lines.append(f"- 뽑은 시트 {len(rows)}장: "
                 + ", ".join(r["도면명"] for r in rows))
    empty = pi.get("sheets_empty") or []
    if empty:
        kept = [r for r in empty if r["낸다"]]
        gone = [r for r in empty if not r["낸다"]]
        if gone:
            lines.append(
                f"- **값이 0건이라 안 낸 시트 {len(gone)}장: "
                + ", ".join(r["도면명"] for r in gone) + ".** "
                "도곽·평면은 그릴 수 있지만 그 시트가 말하려는 값이 하나도 없다. "
                "시트가 있으면 값도 있다고 읽히므로 뺐다")
        if kept:
            lines.append(
                f"- **값이 0건인 채로 낸 시트 {len(kept)}장: "
                + ", ".join(r["도면명"] for r in kept) + ".** "
                "도면 목록 비고와 범례에 `내용 없음` 을 박아 뒀다")
        lines.append("  - 값이 없는 것이지 **0 인 것이 아니다.** "
                     "천장고·중요도 같은 값은 배정하지 않는다 - "
                     "질의서나 발주처가 줘야 채워진다")
    lines.append("")
    if pi.get("placer") == "csp":
        z = pi.get("zones") or []
        lines += [
            f"- 배치: **복도를 뼈대로 한 CSP**(solver `{pi.get('solver')}`), "
            f"등급 구역 {len(z)}개",
            "  " + " -> ".join(f"{d['grade']}({d['rooms']}실)" for d in z),
        ]
    else:
        lines += ["- 배치: **격자.** CSP 가 아니다"]
    lines += [
        "",
        "## 읽을 때 조심할 것",
        "",
    ]
    if pi.get("placer") == "csp":
        lines += [
            "- **위반이 없는 것은 배치가 그렇게 만들어졌기 때문이다.** 등급 구역을",
            "  서열 순으로 잇고 사이에 전실을 넣었으니 ADJ-001·ADJ-007 은 구조적으로",
            "  안 난다. 값을 맞춘 것이 아니라 **닿는 방식을 정한 것**이다.",
            "  그러니 이 0건을 '검증을 통과했다'로 읽으면 안 된다.",
            f"- 문 {pi.get('doors', 0)}개를 놓았다. 방은 **자기 구역 복도로만**",
            "  드나든다(작업실끼리 직접 잇는 문은 없다). 전실은 문이 둘이다.",
            "- **문 종류를 지어내지 않았다.** 자동문·기밀문·인터락 구분은 근거가",
            "  없어 문 일람표에 빈칸으로 둔다. 빈칸이 거짓말보다 낫다.",
            "- 문짝이 어느 쪽으로 열리는지는 **모른다.** 피난 방향이 정한다.",
        ]
    else:
        lines += [
            "- **배치는 격자다. CSP 가 아니다.** 동선도 등급 순서도 고려하지 않았다.",
            "  위반 목록이 곧 CSP 가 풀어야 할 제약 목록이다.",
            "- 복도를 만들지 않았다. 실제 도면은 복도가 뼈대다.",
        ]
    lines += [
        "- **차압·환기횟수·공조계통은 등급에서 배정한 제안값이다.** 질의서가 준 값이",
        "  아니다. 같은 등급이라도 오염 흐름 경로에 따라 압력이 달라진다",
        "  (979 에서 청정복도 32.5Pa, 퇴실복도 20Pa - 둘 다 Grade C).",
        "- **PRES-002 통과는 순환이다.** 차압 계단을 그 규칙의 기준값에서 만들어",
        "  놓고 같은 기준으로 검사한다 - 반드시 통과한다. 뜻을 가지려면",
        "  **발주처가 준 압력**이나 **도면에서 읽은 압력**이라야 한다.",
        "  (예전엔 979 실측 계단을 쓰다가 1068·1089 주기와 안 맞아 위반 9건이 났다.",
        "   맞춰 놓으니 0건이 됐는데, 그 0건은 설계가 옳다는 뜻이 아니다.)",
        "- **환기횟수는 자기검증하지 않는다.** 우리가 등급에서 배정한 수를 풍량으로",
        "  바꿔 넣고 다시 나누면 반드시 통과한다. 그 통과는 아무것도 증명하지 않는다.",
        "- **위반 0건은 '안전하다'가 아니다.** 켠 규칙이 볼 것이 없었을 수도 있다.",
        *([f"- **볼 것이 없었던 규칙: {', '.join(res.blind())}.** 적용 대상이 0건이라",
           "  아무것도 증명하지 않았다. 이 규칙들의 통과는 통과가 아니다."]
          if res.blind() else []),
        *([f"- 규칙별로 본 건수: "
           + ", ".join(f"{k} {v if v is not None else '모름'}"
                       for k, v in sorted(res.scope.items()))]
          if res.scope else []),
    ]
    # **질의서에 없어서 못 그린 것을 앞에 내놓는다.**
    #   이것이 발주처가 다음에 할 일이다. 산출물 뒤에 묻어 두면 아무도 안 본다.
    miss = pi.get("flows_missing") or []
    lack = [m for m in miss if "없다(" in m.get("이유", "")]
    if lack:
        lines += [
            "", "## 질의서에 방이 없어서 못 그린 동선", "",
            f"**동선 {len(lack)}종을 못 그렸다.** 우리 한계가 아니라 "
            "질의서에 그 방이 없어서다.", "",
        ]
        lines += [f"- {m['동선']}: {m['이유']}" for m in lack]
        lines += ["", "발주처에 이 방들의 유무를 확인해야 한다. "
                  "없는 시설이면 그 동선은 애초에 없는 것이고, "
                  "있는데 질의서에서 빠진 것이면 **방 목록부터 고쳐야 한다.**"]
    if pi.get("flow_review"):
        lines += ["", "## 동선 검토", ""]
        for r in pi["flow_review"]:
            lines.append(f"- {r.get('무엇이', r.get('동선', ''))}")
            if r.get("판단"):
                lines.append(f"  - {r['판단']}")
    if pi.get("warnings"):
        lines += ["", "## 배치 경고", ""]
        lines += [f"- {w}" for w in pi["warnings"]]
    if frame.get("warnings"):
        lines += ["", "## 도곽 경고", ""]
        lines += [f"- {w}" for w in frame["warnings"]]
    if res.violations:
        lines += ["", "## 위반", ""]
        for v in res.violations[:50]:
            lines.append(f"- `{v.get('rule_id','?')}` "
                         f"[{v.get('severity','?')}] {v.get('message','')}")
        if len(res.violations) > 50:
            lines.append(f"- … 그리고 {len(res.violations) - 50}건 더")
    return "\n".join(lines) + "\n"
