# -*- coding: utf-8 -*-
"""문 장벽 길이 상한을 바꿔가며 경계, 문을 함께 본다."""
import copy, io, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import ezdxf, yaml
from gxpai.geometry import boundaries as B
from gxpai.ingest.extractors.floorplan import FloorplanExtractor
base = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
doc = ezdxf.readfile(sys.argv[2])
rooms = [r.payload for r in FloorplanExtractor().extract(doc, base) if r.kind == "room"]
N = len(rooms)
nm = {r["room_no"]: r.get("name") for r in rooms if r.get("room_no")}
for dm in (2000, 3000, 5000, 8000, 15000, 999999):
    p = copy.deepcopy(base); p["boundaries"]["door_barrier_max_mm"] = dm
    res = B.build(doc, rooms, p)
    touched = {x for pr in res.door_adjacency for x in pr}
    cor = sorted(round(r.area_m2) for r in res.rooms if "복도" in (nm.get(r.room_no) or ""))
    print(f"  문상한 {dm/1000:5.0f}m  경계{len(res.rooms):3d}({len(res.rooms)/N:4.0%}) "
          f"문쌍{len(res.door_adjacency):3d} 문닿음{len(touched)/len(res.rooms):4.0%} "
          f"복도최대{cor[-1] if cor else 0:4d}", flush=True)
