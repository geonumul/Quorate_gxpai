"""**실시도면 수준 점검표.** 무엇이 없는지를 센다.

## 왜 필요한가

`gxpai plan` 이 DXF 를 내놓는다. 그런데 그것이 **실시도면인가?** 아니다.
"돌아갔다"와 "쓸 수 있다" 사이의 거리를 재는 자가 없으면, 우리는 계속
"생성 완료"라고 말하면서 실무에서 못 쓰는 것을 만든다.

그래서 실제 도면 세트에서 본 항목을 점검표로 만들었다.
**항목은 우리가 만든 것이 아니라 정독한 602장에서 뽑은 것**이다.

## 세 단계로 나눈다

    개념설계(CD)   발주처 승인을 받는 단계. 방·등급·차압·동선의 뼈대
    기본설계(BD)   계통·장비·치수가 들어간다
    실시설계(실시)  시공할 수 있는 수준. 일람표·상세도·간섭검토

각 항목에 **어느 단계에서 필요한지**와 **우리가 지금 내는지**를 적는다.
점수를 매기는 것이 목적이 아니라, **빠진 것의 목록**을 만드는 것이 목적이다.

## 채점기가 거짓말을 했다

2026-07-31 에 실제 산출물로 재채점했더니 **13개가 과대평가**였다.
원인은 둘이다.

    레이어 이름만 봤다   `'구조' in layers` - 레이어는 7장 전부에 정의돼
                        있고 **엔티티는 0개**다. 주석은 "기둥이 실제로
                        그려졌을 때만 낸 것으로 친다"고 적어 놨는데
                        코드가 그렇게 안 했다
    파일 이름만 봤다     `'실시도면_일람.json' in files` - 도면번호 7행이
                        **전부 빈 문자열**인 것을 못 본다

그리고 더 깊은 원인이 하나 더 있다. **판정 칸이 셋뿐이었다.**
`부분` 과 `빈 표` 를 담을 칸이 없으니 애매한 것이 전부 `낸다` 로 올라갔다.
칸을 늘리는 것이 검사 방법을 고치는 것보다 먼저다.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

# ── 판정 여섯 가지 ──────────────────────────────────────────────
#   **`낸다` 와 `못 냄` 사이가 넓다.** 그 사이를 비워 두면 전부 `낸다` 로 올라간다.
OK = "ok"                # 낸다        - 항목이 요구한 값이 실제로 도면에 있다
PARTIAL = "partial"      # 부분        - 일부만 있다. 요구한 열 중 빈 것이 있다
EMPTY = "empty"          # 빈 표       - 파일·레이어·키는 있는데 내용이 0건 (제일 위험)
DATA_ONLY = "data_only"  # 자료만 있음  - JSON 에는 있는데 도면에 안 들어간다
MISSING = "missing"      # 못 냄       - 아예 없다
MANUAL = "manual"        # 사람 판정    - 우리가 판정할 수 없다

STATES = (OK, PARTIAL, EMPTY, DATA_ONLY, MISSING, MANUAL)
STATE_KO = {OK: "낸다", PARTIAL: "부분", EMPTY: "빈 표",
            DATA_ONLY: "자료만 있음", MISSING: "못 냄", MANUAL: "사람 판정"}
# **점수로 세는 것은 `낸다` 하나뿐이다.** `부분` 을 반 점으로 세고 싶어지는데,
#   그러면 다시 "몇 점"이 목적이 되고 빠진 것의 목록이 흐려진다.

# 검사 방법. **`dxf_layer` 는 없앴다** - 레이어 이름은 아무것도 증명하지 않는다.
CHECKS = ("dxf_entity", "dxf_text", "json_fill", "manual", "none")


@dataclass(frozen=True)
class Item:
    stage: str          # CD | BD | 실시
    key: str
    what: str
    evidence: str       # 어느 도면에서 봤나
    check: str          # 무엇으로 확인하나 (CHECKS 중 하나)


# 정독한 도면 602장에서 뽑은 항목. **우리가 만든 목록이 아니다.**
CHECKLIST: tuple[Item, ...] = (
    # ── 개념설계 ────────────────────────────────────────────
    Item("CD", "plan", "평면(방 경계)", "모든 세트의 `-001 평면도`", "dxf_entity"),
    Item("CD", "room_name", "방 이름", "모든 세트", "dxf_entity"),
    Item("CD", "grade", "청정도 등급", "`-004/-005 청정도 구분도`", "dxf_text"),
    Item("CD", "grade_legend", "등급 범례(색-등급 대응)",
         "청정도 구분도 우측 REMARKS", "dxf_text"),
    Item("CD", "frame", "도곽", "모든 세트", "dxf_entity"),
    Item("CD", "titleblock", "표제란(Project/Drawing Title, Rev)",
         "979 차압표시도 등", "dxf_text"),
    Item("CD", "grid", "그리드 축선 + 스팬 치수",
         "1116 `X1~X10 / 18000 6000 12000`", "dxf_text"),
    Item("CD", "pressure", "실간차압(방별 Pa)",
         "979 `45Pa` `57.5Pa`, 5개 도면 772방", "dxf_text"),
    Item("CD", "airflow_arrow", "기류방향 화살표(차압 요구 구간)",
         "1068/1089 범례 2종", "dxf_entity"),
    Item("CD", "airlock_type", "에어락 유형(Cascade/Bubble/Sink)",
         "859/771/994/1077 범례", "dxf_text"),
    Item("CD", "ach", "환기횟수", "`-005/-006 환기횟수 표시도`", "dxf_text"),
    Item("CD", "hvac_zone", "공조 구분(AHU 계통)",
         "`-006 공조구분도` + AHU 표", "dxf_text"),
    Item("CD", "importance", "중요도 구분(LEVEL 1~5)",
         "1116/1010/864/920/796 범례", "dxf_text"),
    Item("CD", "height", "천장고/슬라브고", "`-003 높이표시도`", "dxf_text"),
    Item("CD", "interlock", "도어인터락 위치",
         "`-009 도어인터락 설치위치도`", "dxf_entity"),
    Item("CD", "flow_person", "인동선", "`-010 인동선`", "dxf_entity"),
    Item("CD", "flow_material", "원자재동선", "`-011`", "dxf_entity"),
    Item("CD", "flow_product", "제품동선", "`-012`", "dxf_entity"),
    Item("CD", "flow_waste", "폐기물동선", "`-013`", "dxf_entity"),
    Item("CD", "flow_wash", "세척동선", "`-014`", "dxf_entity"),
    Item("CD", "flow_laundry", "세탁동선", "`-015`", "dxf_entity"),
    Item("CD", "flow_sample", "검체동선", "`-016/-017`", "dxf_entity"),
    Item("CD", "flow_escape", "비상탈출동선", "`-017/-018`", "dxf_entity"),
    Item("CD", "flow_equip", "장비반입동선", "`-018/-019`", "dxf_entity"),
    Item("CD", "usepoint", "사용점 위치(유틸리티)",
         "`-019/-020 사용점 위치도`", "json_fill"),
    # ── 기본설계 ────────────────────────────────────────────
    Item("BD", "equipment", "장비 배치(규격 포함)",
         "`-002 장비배치도`, `BSC 4ft (1300x800mm)`", "none"),
    Item("BD", "opening", "개구부(패스박스·마우스홀·에어커튼)",
         "`P/B 600*600`, `Mouse Hole`", "dxf_entity"),
    Item("BD", "temp_humid", "온습도(공정/설계 요구)",
         "1068 `공정 20~25℃, 디자인 22±2℃`", "json_fill"),
    Item("BD", "gauge", "차압계 위치", "참고도면 시트3(아날로그21/디지털7)", "dxf_entity"),
    Item("BD", "fumigation", "훈증구역", "1089 A09 / 920 B1F-011", "json_fill"),
    Item("BD", "contaminant", "오염도 구분(Level 1~5)",
         "1073 A09 / 920 B1F-005", "none"),
    Item("BD", "observation", "관찰설비(견시창·CCTV)",
         "1089 A01 주기 + 견시창 45건", "json_fill"),
    # ── 실시설계 ────────────────────────────────────────────
    Item("실시", "dim", "치수선(실 크기·통로폭·개구부 폭)",
         "건축도면 전체. `2,400` `11.0m`", "dxf_entity"),
    Item("실시", "wall_type", "벽체 타입 일람(두께·심재)",
         "`THK150 64K그라스울 판넬`, 클린판넬 t50", "json_fill"),
    Item("실시", "door_schedule", "문 일람표(번호·크기·재질·인터락)",
         "`AIR LOCK (3000x4000H) SPEED DOOR`, `Airtight Door`", "json_fill"),
    Item("실시", "finish", "마감 일람표(바닥·벽·천장)",
         "`몰탈위 지정색 수성페인트`", "json_fill"),
    Item("실시", "level", "레벨(FH/EL)", "화장품 `FH+48.0 (EL+200)`", "dxf_text"),
    Item("실시", "structure", "구조 종류·기둥",
         "`철근콘크리트 라멘조`, `일반철골조`", "dxf_entity"),
    Item("실시", "duct", "덕트 루트(SA/RA/EA)",
         "1089 `RA Duct(리턴풍도) 위치`", "none"),
    Item("실시", "utility_route", "유틸리티 배관 루트(PW/WFI/CA)",
         "1010 사용점위치표시도 7종", "none"),
    Item("실시", "section", "단면도", "건축도면 세트", "none"),
    Item("실시", "detail", "상세도(벽-천장 접합, 개구부 상세)",
         "건축도면 세트", "none"),
    # **`면적표(용적률 산정)` 이 아니다.** 우리가 내는 것은 벽 두께·코어가 빠진
    #   실면적이고, `실시도면_일람.json` 스스로 "용적률 산정에 쓰면 안 된다"고
    #   적어 놨다. 항목 문구가 산출물보다 큰 것을 요구하면 영영 `부분` 이다.
    #   용적률 연면적은 **따로 세울 항목**이지 이 항목이 아니다
    Item("실시", "area_table", "실면적표",
         "`용적률산정용 연면적 3,926.32㎡` (우리는 실면적만)", "json_fill"),
    Item("실시", "clash", "간섭 검토(구조-덕트-배관)",
         "1089 `RA Duct 위치가 결정되지 않았으므로 변경될 수 있음`", "manual"),
    Item("실시", "sheet_index", "도면 목록(시트 인덱스)",
         "건축도면 `명 축척 NONE 1/100`", "json_fill"),
)

STAGES = ("CD", "BD", "실시")

# 점검표 항목 -> 동선 레이어. `flows.FLOWS` 의 `layer` 와 맞춰야 한다.
#   **한쪽만 고치면 조용히 어긋난다** - 시험이 둘을 맞대 본다.
_FLOW_LAYERS: dict[str, str] = {
    "flow_person": "동선-인", "flow_material": "동선-자재",
    "flow_product": "동선-제품", "flow_waste": "동선-폐기물",
    "flow_wash": "동선-세척", "flow_laundry": "동선-세탁",
    "flow_sample": "동선-검체", "flow_escape": "동선-비상",
    "flow_equip": "동선-장비",
}

# **아직 아무것도 안 만드는 항목.** 판정기를 안 붙인 것이 아니라 재료가 없다.
#   만들기 시작하면 여기서 빼고 판정기를 붙여야 한다 - 시험이 둘을 맞대 본다.
NOT_PRODUCED: dict[str, str] = {
    "equipment": "장비 배치는 범위 밖이다. 질의서 장비수량은 면적·문폭에만 쓴다",
    "contaminant": "오염도(독성 노출)는 중요도(제품 품질)와 다른 축이다. "
                   "중요도로 대신 세면 안 된다",
    "duct": "덕트 루트를 안 그린다. 레이어도 없다",
    "utility_route": "배관 루트 선을 안 그린다. 사용점 글자는 별도 항목이다",
    "section": "단면도를 안 그린다",
    "detail": "상세도를 안 그린다",
}

# 표제란. **라벨은 값이 없어도 늘 찍힌다** - `'Drawing Title:' in texts` 하나로
#   통과시켰더니 Rev 값이 0개인 도면이 `낸다` 가 됐다.
#   라벨 낱말은 표제란 양식이 바뀌면 같이 바뀐다(영문 -> 국영문 병기를 겪었다).
#   **여기 하나만 늘리면 되게** 목록으로 둔다 - 판정 규칙은 안 건드린다.
_TITLE_LABELS = ("Drawing Title:", "DRAWING TITLE", "도면명")

# 표를 담은 JSON. 최상위 키를 그대로 표 이름으로 쓴다.
_TABLE_FILES = ("실시도면_일람.json", "기류_에어락_인터락.json")
# 최상위가 목록인 파일은 이름을 우리가 붙인다.
_LIST_FILES = {"문_일람표.json": "문 일람표"}


# ── 표 채움률 ──────────────────────────────────────────────────
def _rows(tables: dict, name: str):
    """표를 꺼낸다. **키가 없는 것과 비어 있는 것은 다르다** - `None` 과 `[]`.

    `[]` 는 파일에 키가 나갔는데 행이 0개라는 뜻이고, 받는 사람은 키가 있으니
    있다고 읽는다. 그것이 `빈 표` 다. 둘을 합치면 제일 위험한 상태가 사라진다.
    """
    if name not in tables:
        return None
    v = tables[name]
    if isinstance(v, list):
        return v
    if isinstance(v, dict):
        # `표` 가 없는 묶음도 있다(훈증구역). **첫 목록 값**을 내용으로 본다 -
        #   `읽을 때`(주의 문장)는 늘 있으므로 그것으로 세면 안 된다
        r = v.get("표")
        if r is None:
            r = next((x for k, x in v.items()
                      if isinstance(x, list) and k not in ("읽을 때", "주의")), None)
        return r
    return None


def _filled(row: dict, col: str) -> bool:
    """`None`·빈 문자열·빈 목록은 **안 채운 것**이다.

    도면번호 7행이 전부 `""` 였다. `if row.get(col)` 로는 잡히지만
    `if col in row` 로는 안 잡힌다 - 그것이 파일 존재 검사와 같은 실수다.
    """
    return row.get(col) not in (None, "", [], {})


def fill_rate(rows, cols) -> dict[str, int]:
    return {c: sum(1 for r in rows if isinstance(r, dict) and _filled(r, c))
            for c in cols}


def _by_fill(rows, cols) -> str:
    """요구한 열이 **전부** 채워졌을 때만 `낸다`."""
    if rows is None:
        return MISSING
    if not rows:
        return EMPTY
    got = fill_rate(rows, cols)
    n = len(rows)
    if all(v == n for v in got.values()):
        return OK
    if not any(got.values()):
        return EMPTY
    return PARTIAL


def _is_date(t: str) -> bool:
    """`2022-09-23` 꼴. 구분자는 `-` `.` `/` 셋 다 봤다."""
    return (len(t) == 10 and t[4] == t[7] and t[4] in "-./"
            and t[:4].isdigit() and t[5:7].isdigit() and t[8:].isdigit())


def _titleblock(sheet_frames: list[list[str]]) -> str:
    """표제란. **개정 이력은 날짜로 확인한다.**

    처음엔 값 칸 수를 세려 했는데 안 된다 - 그리드 축선 라벨(`X1` `12,000`)과
    축척·도면번호가 **같은 `도곽` 레이어에 있다.** 칸 수는 늘 넘는다.
    922 에서 본 개정 줄은 `A 2022-09-23 For Review` 다. 날짜 없는 개정 이력은
    개정 이력이 아니므로 날짜를 신호로 쓴다.

    **한 시트씩 본다** - 한 벌을 합치면 어느 시트에 뭐가 있는지 섞인다.
    """
    seen = False
    for ts in sheet_frames:
        if not any(lb in ts for lb in _TITLE_LABELS):
            continue
        seen = True
        if any(_is_date(t) for t in ts):
            return OK
    return PARTIAL if seen else MISSING


def _shown(drawn: bool, rows, cols=()) -> str:
    """도면에 글자로 나갔나, JSON 에만 있나.

    **JSON 에 값이 있어도 도면에 없으면 낸 것이 아니다.** 에어락 유형·온습도·
    관찰설비가 전부 이 함정이었다 - 파일이 있으니 `낸다` 가 나왔다.
    """
    if drawn:
        return _by_fill(rows, cols) if (rows and cols) else OK
    if rows is None:
        return MISSING
    if not rows:
        return EMPTY
    return DATA_ONLY


# ── 산출물 읽기 ────────────────────────────────────────────────
def _walk(msp, doc, ents, kinds, texts, tlayer, depth=0):
    """모델스페이스를 훑는다. **블록 안까지 판다.**

    `INSERT` 를 그냥 세면 블록 안의 선·글자를 통째로 놓친다. 지금 생성기는
    블록을 안 쓰지만, 쓰기 시작하는 날 채점기가 조용히 0을 세게 된다.
    블록 안에서 레이어 `0` 인 엔티티는 CAD 규칙대로 **INSERT 의 레이어**로 친다.
    """
    if depth > 8:       # 자기 자신을 품은 블록에서 안 돌아 나오는 것을 막는다
        return
    for e in msp:
        t = e.dxftype()
        lyr = e.dxf.layer
        if t == "INSERT":
            blk = doc.blocks.get(e.dxf.name) if doc is not None else None
            if blk is not None:
                sub_e: dict[str, int] = {}
                sub_k: dict[tuple[str, str], int] = {}
                sub_t: list[str] = []
                sub_tl: dict[str, list[str]] = {}
                _walk(blk, doc, sub_e, sub_k, sub_t, sub_tl, depth + 1)
                for k, v in sub_e.items():
                    ents[lyr if k == "0" else k] = (
                        ents.get(lyr if k == "0" else k, 0) + v)
                for (lk, kk), v in sub_k.items():
                    key = (lyr if lk == "0" else lk, kk)
                    kinds[key] = kinds.get(key, 0) + v
                texts.extend(sub_t)
                for k, v in sub_tl.items():
                    tlayer.setdefault(lyr if k == "0" else k, []).extend(v)
                continue
        ents[lyr] = ents.get(lyr, 0) + 1
        kinds[(lyr, t)] = kinds.get((lyr, t), 0) + 1
        if t in ("TEXT", "MTEXT"):
            # **보이지 않는 공백을 먼저 없앤다.** 안 그러면 `Grade\xa0D` 가
            # `Grade D` 와 다른 등급으로 세진다. 정독에서 실제로 나왔다
            from gxpai.ingest.dxftext import normalize_text
            s = normalize_text(e.text if t == "MTEXT" else e.dxf.text)
            texts.append(s)
            tlayer.setdefault(lyr, []).append(s)


def _load_tables(data_dir: Path) -> dict:
    """곁딸린 JSON 을 읽는다. **표 이름이 겹치면 나중 파일이 이긴다** -
    지금 겹치는 것은 `읽을 때`(주의 문장)뿐이고 판정에 안 쓴다."""
    out: dict = {}
    for fn in _TABLE_FILES:
        p = data_dir / fn
        if not p.exists():
            continue
        try:
            got = json.loads(p.read_text(encoding="utf-8"))
        except Exception:      # noqa: BLE001
            continue
        if isinstance(got, dict):
            out.update(got)
    for fn, name in _LIST_FILES.items():
        p = data_dir / fn
        if not p.exists():
            continue
        try:
            out[name] = json.loads(p.read_text(encoding="utf-8"))
        except Exception:      # noqa: BLE001
            continue
    return out


def grade_dxf(dxf_path, produced_layers: set[str] | None = None,
              nonempty: set[str] | None = None,
              produced_texts=None,
              produced_files: set[str] | None = None,
              produced_entities: dict[str, int] | None = None,
              produced_kinds: dict[tuple[str, str], int] | None = None,
              sheet_frames: list[list[str]] | None = None,
              tables: dict | None = None,
              data_dir=None) -> dict:
    """생성 산출물을 점검표에 대 본다.

    **판정은 여섯 가지다** - `낸다 / 부분 / 빈 표 / 자료만 있음 / 못 냄 / 사람 판정`.
    셋뿐이던 때는 `부분` 과 `빈 표` 를 담을 칸이 없어 전부 `낸다` 로 올라갔다.

    **레이어 이름은 아무것도 증명하지 않는다.** `구조` 레이어는 7장 전부에
    정의돼 있었고 엔티티는 0개였다. 그래서 엔티티 수를 센다.
    **파일 이름도 아무것도 증명하지 않는다.** 도면번호 7행이 전부 빈 문자열인
    `실시도면_일람.json` 이 파일 존재만으로 두 항목을 통과시켰다.

    `dxf_path` 는 파일 하나여도 되고 **한 벌(목록)** 이어도 된다.
    한 벌로 주는 것이 맞다 - 차압은 차압도에 있고 환기횟수는 환기횟수도에 있다.
    한 장만 보면 나머지 시트에 있는 것을 '못 냄'으로 찍는다.

    표는 곁딸린 JSON 에서 읽는다. `data_dir` 를 안 주면 **DXF 가 있는 폴더**에서
    찾는다 - 부르는 쪽을 안 고쳐도 되게 하려는 것이다.
    """
    # `produced_layers` 와 `produced_files` 는 **일부러 판정에 안 쓴다.**
    #   인자를 없애면 부르는 쪽이 깨지고, 쓰면 옛 거짓말이 되살아난다.
    #   지우지 말고 여기 남겨 둬라 - 왜 안 쓰는지가 적혀 있어야 다시 안 쓴다
    del produced_layers, produced_files
    ents: dict[str, int] = dict(produced_entities or {})
    kinds: dict[tuple[str, str], int] = dict(produced_kinds or {})
    texts: list[str] = list(produced_texts or ())
    frames: list[list[str]] = list(sheet_frames or [])
    sheets: set[str] = set()
    # 옛 인자. 표를 직접 읽게 된 뒤로는 **표가 없을 때의 대비책**으로만 쓴다
    full = set(nonempty or ())

    paths = ([] if dxf_path is None else
             list(dxf_path) if isinstance(dxf_path, (list, tuple, set))
             else [dxf_path])
    if paths:
        import ezdxf

        for p in paths:
            doc = ezdxf.readfile(p)
            sheets.add(Path(p).name)
            # **시트마다 따로 세고 나서 합친다.** 표제란은 한 시트분을 봐야 하는데
            #   한 벌을 합쳐 놓으면 시트 수만큼 곱해져서 늘 통과한다.
            #   `doc.layers` 는 안 읽는다 - 거기 이름이 있다는 것이 아무것도
            #   증명하지 않는다는 것이 이 채점기가 고친 바로 그 버그다
            pe: dict[str, int] = {}
            pk: dict[tuple[str, str], int] = {}
            pt: list[str] = []
            ptl: dict[str, list[str]] = {}
            _walk(doc.modelspace(), doc, pe, pk, pt, ptl)
            for k, v in pe.items():
                ents[k] = ents.get(k, 0) + v
            for kk, v in pk.items():
                kinds[kk] = kinds.get(kk, 0) + v
            texts.extend(pt)
            frames.append(ptl.get("도곽", []))

    if tables is None:
        d = Path(data_dir) if data_dir else (
            Path(paths[0]).parent if paths else None)
        tables = _load_tables(d) if d else {}

    tset = set(texts)

    def n_ent(*names: str) -> int:
        return sum(ents.get(n, 0) for n in names)

    def n_kind(layer: str, kind: str) -> int:
        return kinds.get((layer, kind), 0)

    def n_txt(pred) -> int:
        return sum(1 for t in texts if pred(t))

    def _pa(t: str) -> bool:
        # `45Pa` `57.5Pa`. **범례 주기의 'Pascal' 은 세지 않는다** - 방에 붙은 값만이 값이다
        return t.endswith("Pa") and t[:-2].replace(".", "", 1).isdigit()

    def has(*subs: str) -> bool:
        return any(s in t for t in tset for s in subs)

    # ── 재료 ──────────────────────────────────────────────────
    area = _rows(tables, "면적표")
    # 등급을 매길 방의 수. 계단·기계실처럼 등급이 없는 방은 빼야 한다 -
    #   안 빼면 다 그려도 영영 `부분` 이다
    graded = ([r for r in area if isinstance(r, dict) and r.get("grade")]
              if area else [])
    n_graded = len(graded) or n_txt(lambda t: t.startswith("(Grade "))
    zones = {r["grade"] for r in graded} or {
        t[7:-1] for t in tset if t.startswith("(Grade ") and t.endswith(")")}

    ahu_rows = _rows(tables, "AHU 일람")
    ahu = ({r.get("AHU") for r in ahu_rows if isinstance(r, dict)}
           if ahu_rows else {t for t in tset if t.startswith("AHU-")})
    ahu.discard(None)

    up = _rows(tables, "사용점")
    fumi = _rows(tables, "훈증구역")
    obs = _rows(tables, "관찰설비")
    doors = _rows(tables, "문 일람표")
    walls = _rows(tables, "벽체 일람")
    idx = _rows(tables, "도면 목록")
    alock = _rows(tables, "에어락 유형")
    struct = tables.get("구조")

    # ── 항목별 판정 ────────────────────────────────────────────
    have: dict[str, str] = {}

    def put(key: str, state) -> None:
        have[key] = state if isinstance(state, str) else (OK if state else MISSING)

    put("plan", n_ent("크린판넬", "1-판넬벽(내벽)") > 0)
    put("room_name", n_ent("RoomName", "TXT", "ROOMNAME") > 0)
    put("grade", any(t.startswith("(Grade ") for t in tset))
    put("grade_legend", any(t.startswith("Grade ") for t in tset))
    put("frame", n_ent("도곽") > 0)
    put("titleblock", _titleblock(frames))
    put("grid", any(t.startswith("X") and t[1:].isdigit() for t in tset))
    put("pressure", any(_pa(t) for t in tset))
    put("ach", any(t.endswith("회/hr 이상") for t in tset))
    put("airflow_arrow", n_ent("기류") > 0)
    put("interlock", n_ent("인터락") > 0)
    put("gauge", n_ent("차압계") > 0)
    put("level", any(t.startswith(("EL.", "EL+", "FH+")) for t in tset))

    # 공조 구분. **계통이 하나면 구분도가 아니다.** 등급 구역보다 계통이
    #   적으면 나눈 것이 아니라 통째로 묶은 것이다
    put("hvac_zone", MISSING if not ahu else
        (PARTIAL if len(ahu) < len(zones) else OK))

    # 중요도. **방마다 붙어야 한다.** 글자가 하나라도 있으면 통과시키면
    #   전실 2실이 빠진 것을 못 본다
    n_level = n_txt(lambda t: t.startswith("(LEVEL "))
    put("importance", MISSING if not n_level else
        (PARTIAL if n_graded and n_level < n_graded else OK))

    # 천장고. **빈 시트가 파일로 나가고 도면 목록에도 올라간다** - 받는 사람은
    #   시트가 있으니 있다고 읽는다. 그래서 `못 냄` 이 아니라 `빈 표` 다
    n_h = n_txt(lambda t: t.startswith("H=") and t.endswith("m"))
    put("height", OK if n_h else
        (EMPTY if any("높이" in s for s in sheets) else MISSING))

    # 구조. **레이어는 7장 전부에 정의돼 있고 엔티티는 0개였다.**
    #   구조 종류는 발주처가 주므로 기둥이 그려졌는지만 본다
    if n_ent("구조") > 0:
        put("structure", OK)
    elif isinstance(struct, dict):
        put("structure", EMPTY)
    else:
        put("structure", MISSING)

    # 치수선. **DIMENSION 엔티티가 0개다** - 글자만 찍고 치수보조선·화살표가 없다.
    #   치수 레이어에 엔티티가 있다는 것은 '적었다'는 뜻이지 '쟀다'는 뜻이 아니다
    if n_kind("치수", "DIMENSION") > 0:
        put("dim", OK)
    else:
        put("dim", PARTIAL if n_ent("치수") > 0 else MISSING)

    # 개구부. 항목이 셋을 요구한다 - 패스박스·마우스홀·에어커튼
    if n_ent("패스박스") > 0:
        put("opening", OK if has("Mouse", "마우스홀", "에어커튼", "Air Curtain")
            else PARTIAL)
    else:
        put("opening", MISSING)

    # 사용점. 자리는 찍었는데 **수량·설치 위치가 전부 null** 이다
    put("usepoint", MISSING if n_ent("사용점") == 0 else
        _by_fill(up, ("유틸리티", "수량", "설치 위치")) if up is not None else OK)

    # 도면에 안 나가면 낸 것이 아니다 - 셋 다 JSON 에만 있었다
    put("airlock_type", _shown(has("Cascade", "Bubble", "Sink"), alock))
    put("temp_humid", _shown(has("℃", "%RH"), ahu_rows,
                             ("온도_공정", "온도_디자인",
                              "습도_공정", "습도_디자인")))
    put("observation", _shown(has("CCTV", "견시"), obs))

    # 훈증. 대상 방이 없어 0건인 것이 정상일 수 있지만, **표가 '해당 없음'이라고
    #   말하지 않는다.** 그러면 받는 사람은 못 채운 것과 구별할 수 없다
    put("fumigation", MISSING if fumi is None else (OK if fumi else EMPTY))

    # 표 채움률. **파일이 있는지가 아니라 항목이 요구한 열이 찼는지**를 본다
    put("wall_type", _by_fill(walls, ("구분", "두께(mm)", "심재", "마감", "내화등급")))
    put("door_schedule", _by_fill(
        doors, ("번호", "위치", "폭(mm)", "높이(mm)", "종류", "재질", "인터락")))
    put("area_table", _by_fill(
        area, ("room_no", "name", "area_m2", "width_mm", "depth_mm")))
    put("sheet_index", _by_fill(idx, ("순번", "도면명", "도면번호", "축척")))
    put("finish", _by_fill(_rows(tables, "마감 일람"),
                           ("구분", "바닥", "벽", "천장")))

    # 동선 9종. **레이어가 아니라 그 안에 선이 있는지**를 본다
    for k, lyr in _FLOW_LAYERS.items():
        put(k, n_ent(lyr) > 0)

    # 표를 못 읽었을 때의 대비책. 옛 `nonempty` 인자만 온 경우다
    if not tables:
        for k, name in (("observation", "관찰설비"), ("fumigation", "훈증구역")):
            if name in full:
                have[k] = OK

    rows = []
    for it in CHECKLIST:
        if it.check == "manual":
            state = MANUAL
        elif it.key in have:
            state = have[it.key]
        else:
            # **판정기가 없는 것이 아니라 재료가 없는 것이다.** 만들기 시작하면
            #   `NOT_PRODUCED` 에서 빼고 판정기를 붙여야 한다 - 시험이 잡는다
            state = MISSING
        rows.append({"stage": it.stage, "key": it.key, "what": it.what,
                     "evidence": it.evidence, "state": state})

    summary = {}
    for st in STAGES:
        sub = [r for r in rows if r["stage"] == st]
        d = {"total": len(sub)}
        d.update({s: sum(1 for r in sub if r["state"] == s) for s in STATES})
        summary[st] = d
    return {"items": rows, "summary": summary}


def to_markdown(result: dict) -> str:
    lines = ["# 실시도면 수준 점검표", "",
             "항목은 우리가 만든 것이 아니라 **정독한 도면 602장에서 뽑은 것**이다.",
             "",
             "판정은 여섯 가지다. **`낸다` 만 점수로 센다.**", "",
             "    낸다        항목이 요구한 값이 도면에 있다",
             "    부분        일부만 있다. 요구한 열 중 빈 것이 있다",
             "    빈 표       파일·레이어·키는 있는데 내용이 0건 - **제일 위험하다**",
             "    자료만 있음  JSON 에는 있는데 도면에 안 들어간다",
             "    못 냄       아예 없다",
             "    사람 판정    우리가 판정할 수 없다",
             ""]
    for st in STAGES:
        s = result["summary"][st]
        lines.append(
            f"## {st}  -  {s[OK]}/{s['total']} 낸다"
            f" (부분 {s[PARTIAL]}, 빈 표 {s[EMPTY]}, 자료만 {s[DATA_ONLY]},"
            f" 못 냄 {s[MISSING]}, 사람 판정 {s[MANUAL]})")
        lines.append("")
        lines.append("| 상태 | 항목 | 근거(어느 도면에서 봤나) |")
        lines.append("|---|---|---|")
        for r in result["items"]:
            if r["stage"] != st:
                continue
            ko = STATE_KO[r["state"]]
            # 0점인 것을 굵게. 눈으로 훑을 때 빠진 것이 먼저 보여야 한다
            if r["state"] in (EMPTY, MISSING):
                ko = f"**{ko}**"
            lines.append(f"| {ko} | {r['what']} | {r['evidence']} |")
        lines.append("")
    return "\n".join(lines)
