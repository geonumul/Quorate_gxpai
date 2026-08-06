# -*- coding: utf-8 -*-
"""완결성 점검 - **목표는 전부 100% 다.**

    python scripts/1_운영/completeness.py [facility_id ...]

## 왜 만들었나

지표가 흩어져 있어서 "어디가 몇 % 모자란지" 한눈에 안 보였다.
그러다 보니 문 검출률 80% 임계값 같은 걸 **품질 목표가 아니라 켜고 끄는 스위치**로만
쓰게 됐다. 86% 를 보고 "임계값 넘었으니 됐다"고 넘어갈 뻔했다.

실무에서 20% 를 놓치면 그만큼 **위반이 조용히 안 잡힌다.**
특히 문은 실패 방향이 나쁘다. 문을 못 보면 ADJ-003(화장실 직결 금지)이
"문이 없으니 위반 아님"으로 나온다. **진짜 위반을 숨긴다.**

## 100% 가 안 되는 두 가지 이유를 반드시 가른다

    우리 결함    코드나 프로파일이 못 잡은 것          -> 고친다
    도면 부재    도면에 애초에 없는 것                 -> 이름 붙여 남기고 발주처에 묻는다

이 둘을 안 가르면 **없는 데이터를 추정으로 채우게 된다.** 그게 제일 위험하다.
그래서 이 점검은 숫자만 내지 않고 **모자란 것의 목록**을 같이 낸다.
목록이 있어야 하나씩 지울 수 있다.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.stdout.reconfigure(encoding="utf-8")

from gxpai.core.db import connect  # noqa: E402

# 100% 를 요구하는 지표. 못 미치면 사유를 대야 한다.
#   (라벨, SQL, 무엇이 100%여야 하는지)
CHECKS = [
    ("방번호 부여", """
        SELECT count(*) FILTER (WHERE room_no IS NOT NULL), count(*)
        FROM room WHERE run_id=%s"""),
    ("방 경계(면적)", """
        SELECT count(*) FILTER (WHERE area_m2 IS NOT NULL), count(*)
        FROM room WHERE run_id=%s AND room_no IS NOT NULL"""),
    ("방 이름", """
        SELECT count(*) FILTER (WHERE name IS NOT NULL AND name<>''), count(*)
        FROM room WHERE run_id=%s AND room_no IS NOT NULL"""),
    ("압력 유형(regime)", """
        SELECT count(*) FILTER (WHERE regime IS NOT NULL), count(*)
        FROM room WHERE run_id=%s AND room_no IS NOT NULL"""),
    ("청정등급", """
        SELECT count(*) FILTER (WHERE grade IS NOT NULL), count(*)
        FROM room WHERE run_id=%s AND room_no IS NOT NULL"""),
    ("등급 근거(도면/구역지정)", """
        SELECT count(*) FILTER (WHERE grade_source IN ('drawing','zone')), count(*)
        FROM room WHERE run_id=%s AND room_no IS NOT NULL"""),
    ("천장고", """
        SELECT count(*) FILTER (WHERE ceiling_height_m IS NOT NULL), count(*)
        FROM room WHERE run_id=%s AND room_no IS NOT NULL"""),
    ("절대압력(Pa)", """
        SELECT count(*) FILTER (WHERE pressure_pa IS NOT NULL), count(*)
        FROM room WHERE run_id=%s AND room_no IS NOT NULL"""),
    ("급기 풍량", """
        SELECT count(*) FILTER (WHERE airflow_cmh IS NOT NULL), count(*)
        FROM room WHERE run_id=%s AND room_no IS NOT NULL"""),
    # room_adjacency.room_a/b 는 **room.id(bigint)** 다. room_no(text) 가 아니다.
    # 처음에 room_no 로 조인했다가 타입 오류가 났다. 오류가 안 났으면
    # 조용히 0건이 나왔을 것이고 "문이 하나도 없다"고 오해했을 것이다.
    ("문이 닿은 방", """
        SELECT count(*) FILTER (WHERE EXISTS (
                   SELECT 1 FROM room_adjacency a
                    WHERE a.run_id=r.run_id AND a.via_door
                      AND (a.room_a=r.id OR a.room_b=r.id))),
               count(*)
        FROM room r WHERE r.run_id=%s AND r.room_no IS NOT NULL"""),
]

# 모자란 것의 **목록**을 뽑는 질의. 숫자만 보면 못 고친다.
GAPS = {
    "방 경계(면적)": "SELECT room_no, name FROM room WHERE run_id=%s AND room_no IS NOT NULL AND area_m2 IS NULL ORDER BY room_no",
    "방 이름": "SELECT room_no, name FROM room WHERE run_id=%s AND room_no IS NOT NULL AND (name IS NULL OR name='') ORDER BY room_no",
    "천장고": "SELECT room_no, name FROM room WHERE run_id=%s AND room_no IS NOT NULL AND ceiling_height_m IS NULL ORDER BY room_no",
    "문이 닿은 방": """SELECT room_no, name FROM room r WHERE run_id=%s AND room_no IS NOT NULL
        AND NOT EXISTS (SELECT 1 FROM room_adjacency a WHERE a.run_id=r.run_id AND a.via_door
                          AND (a.room_a=r.id OR a.room_b=r.id)) ORDER BY room_no""",
}


def main(facs: list[str]) -> int:
    worst = 1.0
    with connect() as c, c.cursor() as cur:
        if not facs:
            cur.execute("SELECT id FROM facility ORDER BY id")
            facs = [r[0] for r in cur.fetchall()]

        for fac in facs:
            cur.execute("SELECT id FROM run WHERE facility_id=%s "
                        "ORDER BY started_at DESC LIMIT 1", (fac,))
            row = cur.fetchone()
            if not row:
                print(f"\n{fac}: 적재 이력 없음")
                continue
            rid = row[0]
            cur.execute("SELECT name, product_type FROM facility WHERE id=%s", (fac,))
            nm, pt = cur.fetchone()
            print(f"\n{'=' * 74}\n{fac}  {nm}  ({pt or '제형 미상'})\n{'=' * 74}")

            gaps_to_show = []
            for label, sql in CHECKS:
                try:
                    cur.execute(sql, (rid,))
                    got, tot = cur.fetchone()
                except Exception as exc:                      # noqa: BLE001
                    print(f"  {label:22s}  질의 실패: {str(exc)[:50]}")
                    cur.execute("ROLLBACK")
                    continue
                if not tot:
                    print(f"  {label:22s}  대상 없음")
                    continue
                pct = (got or 0) / tot
                worst = min(worst, pct)
                mark = "OK  " if pct >= 1.0 else "모자람"
                print(f"  {label:22s}  {got:4d}/{tot:<4d}  {pct:6.1%}  {mark}")
                if pct < 1.0 and label in GAPS:
                    gaps_to_show.append(label)

            for label in gaps_to_show:
                cur.execute(GAPS[label], (rid,))
                rows = cur.fetchall()
                print(f"\n  [{label}] 모자란 {len(rows)}개")
                for no, name in rows[:40]:
                    print(f"      {no}  {name}")
                if len(rows) > 40:
                    print(f"      ... 외 {len(rows) - 40}개")

    print(f"\n{'=' * 74}")
    print(f"가장 낮은 지표: {worst:.1%}   목표 100%")
    print("100% 가 아닌 항목은 **우리 결함인지 도면 부재인지** 반드시 가른다.")
    print("도면 부재면 docs/20_발주처_확인요청서.md 에 항목이 있어야 한다.")
    return 0 if worst >= 1.0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
