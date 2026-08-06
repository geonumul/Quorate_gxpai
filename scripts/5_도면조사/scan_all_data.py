# -*- coding: utf-8 -*-
"""15세트 전 도면을 하나씩 읽어 어떤 판정 데이터가 있는지 전수 조사한다.
   파일마다 결과를 즉시 출력(중간에 죽어도 어디까지 봤는지 남는다)."""
import io, sys, re, glob
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", write_through=True)
import ezdxf
from gxpai.ingest.blockwalk import walk
from gxpai.ingest.dxftext import normalize_dxf_text

PAT = {
    "급기풍량": re.compile(r"급기.*\d{2,4}|SA\s*\d{2,4}|\d{2,4}\s*CMH", re.I),
    "절대압력": re.compile(r"[+-]?\d+(?:\.\d+)?\s*(?:Pa|㎩)\b"),
    "천장고": re.compile(r"(?:CH|C\.H|천장고|천정고)\s*[:=]?\s*\d|약\s*\d(?:\.\d)?\s*M\b", re.I),
    "ACH": re.compile(r"\d+\s*회/(?:h|hr)|\bACH\b", re.I),
    "등급": re.compile(r"Grade\s*[A-D]\b|\(\s*(?:A|B|C|D|CNC|NC)\s*\)", re.I),
    "차압계": re.compile(r"차압계|DPG|magnehelic|마그네", re.I),
    "인터락": re.compile(r"인터?락|interlock|I/L", re.I),
    "온습도": re.compile(r"\d+\s*±\s*\d+\s*[℃%]|RH", re.I),
}

for p in sorted(glob.glob("../01_발주처도면/*/dxf/*.dxf")):
    rel = p.replace("\\", "/").split("01_발주처도면/")[-1]
    try:
        doc = ezdxf.readfile(p)
    except Exception as e:
        print(f"[읽기실패] {rel}  {str(e)[:40]}", flush=True)
        continue
    cnt = {k: 0 for k in PAT}
    # ★레이어 이름으로도 본다. 세트마다 표기가 달라(기준 시설은 'Pa' 와 '30' 이
    #   별도 텍스트, 풍량은 'CMH' 접미 없이 숫자만) 텍스트 정규식만으론 놓친다.
    #   이걸 안 하면 데이터가 있는데도 '없음' 으로 잘못 보고한다.
    LAYPAT = {
        "차압레이어": re.compile(r"차압|RM|pressuriz", re.I),
        "풍량레이어": re.compile(r"풍량|TA|air\s*flow|CMH|급기", re.I),
        "등급레이어": re.compile(r"청정|grade|등급", re.I),
        "차압계레이어": re.compile(r"차압계|gauge|DPG|magne", re.I),
        "인터락레이어": re.compile(r"인터?락|interlock", re.I),
        "천정기구레이어": re.compile(r"천정|천장|디퓨저|헤파|hepa|diffuser", re.I),
    }
    laycnt = {k: 0 for k in LAYPAT}
    for _l in doc.layers:
        _n = _l.dxf.name
        for k, rx in LAYPAT.items():
            if rx.search(_n):
                laycnt[k] += 1
    for e, mat, lay in walk(doc):
        if e.dxftype() not in ("TEXT", "MTEXT"):
            continue
        t = (normalize_dxf_text(e) or "").strip()
        if not t:
            continue
        for k, rx in PAT.items():
            if rx.search(t):
                cnt[k] += 1
    found = {k: v for k, v in cnt.items() if v}
    lfound = {k: v for k, v in laycnt.items() if v}
    if found or lfound:
        print(f"{rel:52s} 텍스트{found}  레이어{lfound}", flush=True)
    else:
        print(f"{rel:52s} (판정데이터 없음)", flush=True)
print("=== 전수 스캔 끝 ===", flush=True)
