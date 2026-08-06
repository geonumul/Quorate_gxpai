# -*- coding: utf-8 -*-
"""발주처 지시: **"해치된 부분을 제외한 구역을 학습에 참고하시기 바랍니다."**

우리가 지금 해치 안의 방을 읽고 있는가. 그걸 센다.

읽는 것과 안 읽는 것은 전혀 다른 두 가지다.
    ① 해치 **색상으로 등급을 매기는 것**   -> 프로파일에 hatch_color_to_grade 가 없어 안 한다(확인됨)
    ② 해치 **영역 안의 방을 뽑는 것**      -> 막은 적이 없다. 이 스크립트가 그걸 잰다

해치는 종류가 섞여 있다. 리턴 덕트 표시도 해치고, 차압 구역 색칠도 해치다.
그러니 개수만 세면 안 되고 **레이어, 패턴, 넓이**로 갈라 봐야 한다.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.stdout.reconfigure(encoding="utf-8")

import collections
import ezdxf
from ezdxf.path import from_hatch

from gxpai.core.config import load_profile, raw_dir
from gxpai.ingest.blockwalk import walk
from gxpai.ingest.extractors.floorplan import FloorplanExtractor

STUDY = Path(__file__).resolve().parents[2].parent / "23_도면공부"


def hatch_polys(doc):
    """(레이어, 패턴, 색, 넓이mm2, 점열) 목록. 호(arc) 경계도 평탄화해서 받는다."""
    out = []
    for e, mat, lay in walk(doc):
        if e.dxftype() != "HATCH":
            continue
        pat = e.dxf.pattern_name if e.dxf.hasattr("pattern_name") else "?"
        try:
            paths = list(from_hatch(e))
        except Exception:                       # noqa: BLE001
            paths = []
        for p in paths:
            if mat is not None:
                p = p.transform(mat)
            pts = [(v.x, v.y) for v in p.flattening(distance=50)]
            if len(pts) < 3:
                continue
            out.append((lay, pat, e.dxf.color, poly_area(pts), pts))
    return out


def poly_area(pts):
    a = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2.0


def inside(pt, poly):
    """레이 캐스팅. 경계 위는 신경 쓰지 않는다(방 라벨이 경계에 정확히 얹힐 일은 없다)."""
    x, y = pt
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i - 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def report(tag, dxf_path, profile_id):
    print(f"\n{'='*72}\n{tag}  <- {dxf_path}")
    doc = ezdxf.readfile(str(dxf_path))
    polys = hatch_polys(doc)
    print(f"해치 경계 폴리곤 {len(polys)}개")

    # 레이어x패턴별로 개수와 넓이 분포
    g = collections.defaultdict(list)
    for lay, pat, col, area, pts in polys:
        g[(lay, pat, col)].append(area)
    print(f"\n  {'레이어':<20}{'패턴':<12}{'색':>4}{'개수':>6}{'최소m2':>10}{'최대m2':>12}{'합m2':>12}")
    for k, areas in sorted(g.items(), key=lambda kv: -sum(kv[1])):
        lay, pat, col = k
        print(f"  {str(lay)[:19]:<20}{str(pat)[:11]:<12}{col:>4}{len(areas):>6}"
              f"{min(areas)/1e6:>10.1f}{max(areas)/1e6:>12.1f}{sum(areas)/1e6:>12.1f}")

    # 우리가 뽑은 방
    prof = load_profile(profile_id)
    rooms = [r.payload for r in FloorplanExtractor().extract(doc, prof)
             if r.kind == "room"]
    named = [r for r in rooms if r.get("room_no")]
    print(f"\n우리가 뽑은 방 {len(rooms)}개 (방번호 있는 것 {len(named)}개)")

    # 방이 어느 해치 안에 들어가나
    hit = collections.defaultdict(list)
    for r in rooms:
        pt = (r["plan_x"], r["plan_y"])
        for lay, pat, col, area, pts in polys:
            if area < 1e6:            # 1 m2 미만은 기호(리턴 그릴 등)로 본다
                continue
            if inside(pt, pts):
                hit[(lay, pat, col)].append(r)
    if not hit:
        print("  -> 1m2 이상 해치 안에 들어간 방: **0개**")
    for k, rs in sorted(hit.items(), key=lambda kv: -len(kv[1])):
        print(f"  -> {k}: {len(rs)}개")
        for r in rs[:40]:
            print(f"       {str(r.get('room_no')):8s} {str(r.get('name'))[:26]:28s}"
                  f" ({r['plan_x']:.0f}, {r['plan_y']:.0f})")
        if len(rs) > 40:
            print(f"       ... 외 {len(rs)-40}개")


if __name__ == "__main__":
    # 엔진이 실제로 먹는 파일
    report("참고도면 평면도 (엔진 입력)", raw_dir() / "_ref2f" / "평면도.dxf", "ref_2f_2026")
    # 공부용 사본 - 같은 것이 나와야 정상이다
    report("참고도면 평면도 (공부용 사본)",
           STUDY / "02_참고도면" / "변환_dxf" / "평면도.dxf", "ref_2f_2026")
    # 기준 시설. 여기 방이 걸리면 기준값 113방이 흔들린다
    report("내용고형제 평면도(증축후)",
           raw_dir() / "f_1ae3a266" / "A-201~207 평면도(증축후).dxf", "osd_hs_2025")
