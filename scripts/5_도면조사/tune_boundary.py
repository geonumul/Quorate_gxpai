# -*- coding: utf-8 -*-
"""경계 파라미터를 경계, 문, 복도면적을 **함께** 보며 조율한다. 신규 (2026-07-25).

지표 하나만 보면 속는다. CENTER 중심선을 벽으로 태웠을 때 경계가 232 -> 256 으로
올랐지만 복도가 28㎡ 로 조각나 있었다. 방 개수만 봤으면 못 잡았다.
"""
import copy
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import collections

import ezdxf
import yaml

from gxpai.geometry import boundaries as B
from gxpai.ingest.extractors.floorplan import FloorplanExtractor

PROF, DXF = sys.argv[1], sys.argv[2]
base = yaml.safe_load(open(PROF, encoding="utf-8"))
doc = ezdxf.readfile(DXF)
rooms = [r.payload for r in FloorplanExtractor().extract(doc, base) if r.kind == "room"]
N = len(rooms)
nm = {r["room_no"]: r.get("name") for r in rooms if r.get("room_no")}
b = (base.get("sheet") or {}).get("bbox")


def run(pad, gap, label):
    p = copy.deepcopy(base)
    if pad and b:
        p["sheet"]["bbox"] = [b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad]
    p["boundaries"]["close_gap_mm"] = gap
    res = B.build(doc, rooms, p)
    touched = {x for pr in res.door_adjacency for x in pr}
    ar = sorted(r.area_m2 for r in res.rooms if r.area_m2)
    cor = sorted(round(r.area_m2) for r in res.rooms if "복도" in (nm.get(r.room_no) or ""))
    k = collections.Counter("면적초과" if "안 닫힘" in f else "같은덩어리" if "같은 공간" in f
                            else "기타" for f in res.failed)
    dc = len(touched) / len(res.rooms) if res.rooms else 0
    print(f"  {label:16s} 경계{len(res.rooms):3d}({len(res.rooms)/N:4.0%}) "
          f"문쌍{len(res.door_adjacency):3d} 문닿음{dc:4.0%} 최대{ar[-1] if ar else 0:5.0f} "
          f"복도최대{cor[-1] if cor else 0:4d} 실패{dict(k)}", flush=True)


print(f"\n{DXF.split('/')[-1]}  (방 {N})", flush=True)
for pad in ([0] if not b else [0, 20000, 30000]):
    for gap in (200, 400):
        run(pad, gap, f"pad{pad//1000 if pad else 0}m gap{gap}")
