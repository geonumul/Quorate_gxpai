# -*- coding: utf-8 -*-
"""0-1 회차 교재. **DXF 한 장을 해부해서 보여 준다.**

도면을 "그림"으로 보면 아무것도 못 읽는다. 파일 안에서 도면은 이렇게 생겼다.

    헤더      단위, 도면 전체 범위 같은 파일 설정
    레이어    엔티티를 묶는 이름표. 켜짐/꺼짐/동결 상태를 가진다
    블록      도장 같은 것. 한 번 정의하고 여러 번 찍는다. 안에 또 블록이 들어간다
    엔티티    실제 선, 원, 글자. 모델스페이스에 직접 있거나 블록 안에 있다

우리가 밟은 함정은 전부 이 네 줄 중 하나에서 나왔다.
    레이어를 잘못 골랐다        -> 임시 레이어(TMP_TXT)를 읽고 방 17개를 놓쳤다
    블록 안을 안 봤다           -> 방 라벨이 "없다"고 판단했다. 3단 중첩 안에 있었다
    거울반사된 블록을 몰랐다      -> 차압 화살표 방향이 반대로 나왔다
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.stdout.reconfigure(encoding="utf-8")

import collections
import ezdxf

from gxpai.core.config import load_profile, raw_dir
from gxpai.ingest.blockwalk import walk
from gxpai.ingest.layer_audit import looks_temporary

STUDY = Path(__file__).resolve().parents[2].parent / "23_도면공부"


def profile_layers(prof):
    """프로파일이 읽겠다고 적어 둔 레이어를 전부 모은다."""
    got = set()

    def dig(v):
        if isinstance(v, dict):
            for k, x in v.items():
                if k in ("layers", "room_layers", "layer") or k.endswith("_layers"):
                    got.update([x] if isinstance(x, str) else x)
                else:
                    dig(x)
        elif isinstance(v, list):
            for x in v:
                dig(x)

    dig(prof)
    return got


def anatomy(path, profile_id):
    print(f"\n{'='*76}\n{Path(path).name}")
    doc = ezdxf.readfile(str(path))
    msp = doc.modelspace()

    # 1. 헤더
    ins = doc.header.get("$INSUNITS", 0)
    unit = {0: "지정 안 됨", 1: "인치", 4: "밀리미터", 5: "센티미터", 6: "미터"}.get(ins, str(ins))
    e0 = doc.header.get("$EXTMIN", (0, 0, 0))
    e1 = doc.header.get("$EXTMAX", (0, 0, 0))
    print(f"  DXF 버전 {doc.dxfversion}   단위 {unit}")
    print(f"  도면 범위  x {e0[0]:,.0f} ~ {e1[0]:,.0f}   y {e0[1]:,.0f} ~ {e1[1]:,.0f}"
          f"   (가로 {(e1[0]-e0[0])/1000:,.1f} m, 세로 {(e1[1]-e0[1])/1000:,.1f} m)")

    # 2. 모델스페이스 직속 vs 블록 안
    direct = collections.Counter(e.dxftype() for e in msp)
    deep = collections.Counter(e.dxftype() for e, _m, _l in walk(doc))
    print(f"\n  엔티티 수   모델스페이스 직속 {sum(direct.values()):,}"
          f"   블록 안까지 재귀 {sum(deep.values()):,}"
          f"   (블록 안에 숨은 것 {sum(deep.values())-sum(direct.values()):,})")
    print(f"    {'타입':<12}{'직속':>10}{'재귀':>10}{'차이':>10}")
    for t, n in deep.most_common(8):
        d = direct.get(t, 0)
        print(f"    {t:<12}{d:>10,}{n:>10,}{n-d:>10,}")

    # 3. 블록 중첩 깊이
    depth = {}

    def dig(name, seen):
        if name in depth:
            return depth[name]
        if name in seen:
            return 0                     # 순환 참조 방어
        d = 0
        try:
            for e in doc.blocks.get(name):
                if e.dxftype() == "INSERT":
                    d = max(d, 1 + dig(e.dxf.name, seen | {name}))
        except Exception:                # noqa: BLE001
            pass
        depth[name] = d
        return d

    tops = collections.Counter(e.dxf.name for e in msp if e.dxftype() == "INSERT")
    print(f"\n  블록 정의 {len(doc.blocks):,}개.  모델스페이스에 찍힌 블록 상위 6개")
    for name, n in tops.most_common(6):
        print(f"    {str(name)[:36]:38s} {n:4d}번 찍힘   그 아래 중첩 {dig(name, set())}단")

    # 4. 레이어. 우리가 읽는 것과 안 읽는 것
    prof = load_profile(profile_id)
    want = profile_layers(prof)
    cnt = collections.Counter(lay for _e, _m, lay in walk(doc))
    print(f"\n  레이어 {len(doc.layers)}개 정의, 실제로 엔티티가 있는 것 {len(cnt)}개")
    print(f"    {'레이어':<24}{'엔티티':>8}  {'상태':<10}{'우리가'}")
    for lay, n in cnt.most_common(22):
        try:
            L = doc.layers.get(lay)
            st = "꺼짐" if L.is_off() else ("동결" if L.is_frozen() else "")
        except Exception:                # noqa: BLE001
            st = "정의없음"
        mark = "읽는다" if lay in want else ""
        if looks_temporary(lay):
            mark = (mark + " 임시로 보임").strip()
        print(f"    {str(lay)[:23]:<24}{n:>8,}  {st:<10}{mark}")

    unread = [l for l in want if l not in cnt]
    if unread:
        print(f"\n  [주의] 프로파일이 읽겠다고 적었는데 이 파일에 없는 레이어: {sorted(unread)}")


if __name__ == "__main__":
    anatomy(raw_dir() / "_ref2f" / "평면도.dxf", "ref_2f_2026")
    anatomy(STUDY / "02_참고도면" / "변환_dxf" / "참고도면_도곽있는버전.dxf", "ref_2f_2026")
    anatomy(raw_dir() / "f_1ae3a266" / "A-201~207 평면도(증축후).dxf", "osd_hs_2025")
