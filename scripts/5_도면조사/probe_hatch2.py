# -*- coding: utf-8 -*-
"""probe_hatch.py 후속. **큰 해치가 어느 시트, 어느 층에 있는지**를 가른다.

probe_hatch 에서 나온 것
    기준 시설 3층 해치(HAT251/DOTS, 1689 m2) 안에 우리가 뽑은 방이 13개 들어 있다.
    전부 이름이 '(기존)' 이다.

그런데 A-201~207 은 **한 파일에 층 평면도가 여러 벌** 들어 있다.
해치를 파일 전체에서 세면 다른 층 것이 섞인다. 층별로 갈라야 말이 된다.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.stdout.reconfigure(encoding="utf-8")

import collections
import ezdxf

from gxpai.core.config import load_profile, raw_dir
from gxpai.ingest.extractors.floorplan import FloorplanExtractor
from probe_hatch import hatch_polys, inside          # noqa: E402


def bbox(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


doc = ezdxf.readfile(str(raw_dir() / "f_1ae3a266" / "A-201~207 평면도(증축후).dxf"))
prof = load_profile("osd_hs_2025")
rooms = [r.payload for r in FloorplanExtractor().extract(doc, prof) if r.kind == "room"]

# 층별 방 좌표 범위 - 시트가 어디 있는지 알려면 이게 먼저다
by_floor = collections.defaultdict(list)
for r in rooms:
    by_floor[r.get("floor")].append(r)
print("층별 방 좌표 범위")
for f, rs in sorted(by_floor.items(), key=lambda kv: str(kv[0])):
    xs = [r["plan_x"] for r in rs]; ys = [r["plan_y"] for r in rs]
    print(f"  {str(f):6s} {len(rs):4d}개   x {min(xs):9.0f}~{max(xs):9.0f}   y {min(ys):9.0f}~{max(ys):9.0f}")

print("\n넓이 100m2 이상 해치 - 어디에 얹혀 있나")
polys = [p for p in hatch_polys(doc) if p[3] >= 100e6]
polys.sort(key=lambda p: -p[3])
for lay, pat, col, area, pts in polys:
    x0, y0, x1, y1 = bbox(pts)
    ins = [r for r in rooms if inside((r["plan_x"], r["plan_y"]), pts)]
    fl = collections.Counter(str(r.get("floor")) for r in ins)
    kiz = sum(1 for r in ins if "기존" in (r.get("name") or ""))
    print(f"  {str(lay)[:14]:15s}{str(pat)[:10]:11s}{area/1e6:8.0f}m2  "
          f"x {x0:8.0f}~{x1:8.0f} y {y0:8.0f}~{y1:8.0f}  방 {len(ins):3d}개"
          f"  층 {dict(fl)}  이름에'(기존)' {kiz}개")

print("\n이름에 '(기존)' 이 붙었는데 해치 밖에 있는 방")
allpoly = [p for p in hatch_polys(doc) if p[3] >= 1e6]
for r in rooms:
    if "기존" not in (r.get("name") or ""):
        continue
    hit = any(inside((r["plan_x"], r["plan_y"]), p[4]) for p in allpoly)
    if not hit:
        print(f"  {str(r.get('room_no')):8s} {str(r.get('name'))[:34]:36s} 층 {r.get('floor')}"
              f"  ({r['plan_x']:.0f}, {r['plan_y']:.0f})")
