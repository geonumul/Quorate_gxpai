# -*- coding: utf-8 -*-
"""블록 재귀 공용 도구 - **같은 함정을 여섯 번째로 밟지 않기 위해.**

## 우리가 이 함정을 밟은 횟수

    ① 방 라벨이 "없다"  → 블록 안에 있었다        (dxftext.iter_label_texts 로 고침)
    ② 벽이 "안 그려져 있다" → 블록 안에 있었다     (boundaries._iter_wall_segments 로 고침)
    ③ 문이 "없다"      → 블록 안에 있었다         (door_barriers.iter_door_arcs 로 고침)

그런데 **차압 화살표, 차압계, 인터락, 급기 풍량, 설계개요**는 아직도
`doc.modelspace()` 만 훑고 있었다(전수 감사에서 나왔다).

같은 도면에서 방 라벨이 3단 블록 중첩 안에 있는데(참고도면), 화살표만 모델스페이스에
있으리란 보장이 없다. 시트 블록 안에 들어 있으면 **화살표 0개** → pressure_relation 이 비고
→ **PRES 규칙 전부가 조용히 "위반 없음"처럼 보인다.**

## 이 모듈이 하는 일

블록 안까지 재귀로 들어가며 엔티티를 **세계좌표와 함께** 내놓는다.
좌표 변환은 `matrix44()` 로 한다 - 직접 계산하면 **거울반사(xscale<0)** 를 놓친다
(차압 화살표에서 실제로 당했다).

    - 블록 안 엔티티의 레이어가 `'0'` 이면 **INSERT 의 레이어를 상속**한다 (CAD 규칙)
    - 꺼진, 동결 레이어는 건너뛴다 (S-10: 구버전 잔재 '유령' 차단)
    - **잘라내기(XCLIP) 를 지킨다** - 아래 참고
    - 버린 엔티티 수를 **센다** - 조용히 버리지 않는다

## ④ 잘라내기를 안 봐서 시트가 섞였다 (2026-08-03)

목표도면 `A-201~206 평면도.dxf` 를 정독하다 나왔다.

이 도면은 시트 여섯 장을 모델공간에 가로로 늘어놓는다. 그런데 **평면 도형은
외부참조 `X_PLAN(@500)` 하나뿐**이고, 그것이 여섯 번 꽂혀 있다. 시트마다 다른
그림이 있는 게 아니라 **같은 참조를 서로 다른 창으로 오려** 보여 준다.

    외부참조 한 겹의 글자        1,751개
    창을 지키면 여섯 장 합계     1,614개   A-202 899 / A-203 325 / A-204 263
                                          A-205 113 / A-201 8 / A-206 6
    창을 무시하면               10,506개   1,751 x 6벌  = **6.5배**

부푸는 것보다 나쁜 것은 **섞이는 것**이다. A-202 를 읽으면 A-203, A-204 의 글자가
같이 들어온다. **방 이름이 그 글자다.** 다른 층 방이 이 층 방이 된다.
예외가 안 난다. 방 수가 늘 뿐이다. ①~③ 과 정확히 같은 모양의 함정이다.

### 대는 방식

`ezdxf.xclip.XClip` 이 창을 세계좌표로 돌려준다. **행렬을 직접 다루지 않는다.**
손으로 경계를 읽었더니 2점짜리 경계 하나를 틀리게 읽어 A-205 를 0개로 셌다.
`XClip` 은 113개로 셌고 그쪽이 맞다.

    창은 **다각형의 외접 사각형**으로 본다. 여기 도면의 창은 전부 직사각형이다.
    사각형이 아닌 창이 오면 조금 헐겁게 본다(더 많이 남긴다). `clip_stats` 에 센다.

### 안 하는 것

    **반전 클립은 자르지 않는다.** 바깥을 보여 주는 방식인데 ezdxf 문서도
    해석이 확실하지 않다고 적어 뒀다. 반쯤 아는 채로 자르면 **엉뚱한 절반을
    버린다.** 안 자르고 `clip_stats["반전"]` 에 센다.

    **크기를 못 재는 엔티티는 안 버린다.** 못 재는 것과 창 밖인 것은 다르다.
    `clip_stats["못잼"]` 에 센다.
"""
from __future__ import annotations

import re


def layer_visible(doc, layer_name: str) -> bool:
    """레이어가 켜져 있고 동결되지 않았는지 (S-10)."""
    try:
        lay = doc.layers.get(layer_name)
    except Exception:                      # noqa: BLE001
        return True                        # 레이어 정의가 없으면 보수적으로 통과
    return not (lay.is_off() or lay.is_frozen())


def block_skipper(spec):
    """블록 이름 **제외 규칙** → 판정 함수. 프로파일 문법 불일치를 여기서 흡수한다.

    같은 개념인데 **문법이 두 가지**였다. 프로파일 작성자가 반드시 틀린다:

        label_exclude_blocks: "기둥"          ← **정규식 문자열** (dxftext 가 컴파일)
        boundaries.skip_blocks: ["B2026…"]   ← **부분문자열 리스트** (blockwalk 가 `in` 비교)

    `skip_blocks: ["기둥.*"]` 라고 쓰면 정규식으로 안 돌고 **조용히 아무것도 안 걸린다.**
    반대로 `label_exclude_blocks` 에 `*U12` 같은 이름을 넣으면 **정규식 컴파일이 터진다.**

    → 이제 **양쪽 다 받는다.** 문자열이든 리스트든, 정규식이든 부분문자열이든.

    [주의]AutoCAD **익명 블록**은 이름이 `*U12`, `*D5` 꼴이다. 그대로 컴파일하면
      `re.error: nothing to repeat` 로 터진다. → 컴파일 실패하면 **리터럴로 강등**한다.
    """
    if not spec:
        return lambda _name: False
    pats = [spec] if isinstance(spec, str) else [str(s) for s in spec]
    compiled: list = []
    for p in pats:
        try:
            compiled.append(re.compile(p))
        except re.error:
            compiled.append(None)          # `*U12` 같은 이름 - 리터럴로만 본다
    def skip(name: str) -> bool:
        if not name:
            return False
        for p, rx in zip(pats, compiled):
            if p in name:                  # 리터럴 부분문자열 (구 skip_blocks 문법)
                return True
            if rx is not None and rx.search(name):   # 정규식 (구 exclude_blocks 문법)
                return True
        return False
    return skip


def _local_bbox(e):
    """엔티티의 **로컬 외접 사각형**을 싸게 구한다. 못 구하면 None.

    None 은 "창 밖" 이 아니라 **"모른다"** 다. 부르는 쪽이 안 버리고 세야 한다.
    """
    d = e.dxf
    t = e.dxftype()
    try:
        if t in ("CIRCLE", "ARC"):
            c, r = d.center, float(d.radius)
            return (c[0] - r, c[1] - r, c[0] + r, c[1] + r)
        if t == "LINE":
            s, q = d.start, d.end
            return (min(s[0], q[0]), min(s[1], q[1]),
                    max(s[0], q[0]), max(s[1], q[1]))
        if t == "LWPOLYLINE":
            pts = [(p[0], p[1]) for p in e.get_points("xy")]
        elif t == "POLYLINE":
            pts = [(v.dxf.location[0], v.dxf.location[1]) for v in e.vertices]
        elif t == "SPLINE":
            # 목표도면에서 못 잰 것의 대부분이 이것이었다(20만 중 대부분).
            # 조절점은 곡선을 감싸는 껍데기라 외접 사각형으로 쓰기에 넉넉하다
            pts = [(p[0], p[1]) for p in e.control_points]
            if not pts:
                pts = [(p[0], p[1]) for p in e.fit_points]
        elif t in ("SOLID", "TRACE", "3DFACE"):
            pts = []
            for a in ("vtx0", "vtx1", "vtx2", "vtx3"):
                p = getattr(d, a, None)
                if p is not None:
                    pts.append((p[0], p[1]))
        elif t == "HATCH":
            pts = []
            for path in e.paths:
                for v in getattr(path, "vertices", []) or []:
                    pts.append((v[0], v[1]))
                if len(pts) > 64:              # 껍데기만 알면 된다. 다 안 본다
                    break
        else:
            pts = []
            for a in ("insert", "start", "center", "location", "defpoint"):
                p = getattr(d, a, None)
                if p is not None:
                    pts.append((p[0], p[1]))
        if not pts:
            return None
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return (min(xs), min(ys), max(xs), max(ys))
    except Exception:                          # noqa: BLE001
        return None


def _wcs_clip_box(insert, outer_mat, stats):
    """이 INSERT 에 걸린 잘라내기 창을 **세계좌표 사각형**으로. 없으면 None.

    `outer_mat` 은 이 INSERT 를 품은 바깥 블록들의 누적 변환이다.
    `XClip` 이 주는 좌표는 이 INSERT 까지만 반영하므로 바깥 것을 한 번 더 곱한다.
    """
    try:
        from ezdxf.xclip import XClip
    except ImportError:                        # noqa: BLE001
        return None
    try:
        xc = XClip(insert)
        if not xc.has_clipping_path or not xc.is_clipping_enabled:
            return None
        if xc.is_inverted_clip:
            stats["반전"] = stats.get("반전", 0) + 1
            return None                        # 반쯤 아는 채로 자르지 않는다
        vs = list(xc.get_wcs_clipping_path().vertices)
        if len(vs) < 2:
            return None
        if len(vs) > 4:
            stats["사각형아님"] = stats.get("사각형아님", 0) + 1
        pts = [(v.x, v.y) for v in vs]
        if outer_mat is not None:
            pts = [tuple(outer_mat.transform((x, y, 0.0)))[:2] for x, y in pts]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        stats["창"] = stats.get("창", 0) + 1
        return (min(xs), min(ys), max(xs), max(ys))
    except Exception:                          # noqa: BLE001
        return None


def _inside(e, mat, boxes, stats):
    """엔티티가 창들과 겹치는가. **겹치기만 하면 남긴다.**

    점이 창 안에 있는지로 보면 창을 가로지르는 긴 벽선이 통째로 사라진다.
    캐드는 잘라서 일부를 보여 주므로 **남기는 쪽**이 맞다.
    """
    lb = _local_bbox(e)
    if lb is None:
        stats["못잼"] = stats.get("못잼", 0) + 1
        return True                            # 모르는 것은 안 버린다
    x0, y0, x1, y1 = lb
    if mat is not None:
        cs = [tuple(mat.transform((x, y, 0.0)))[:2]
              for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        xs = [c[0] for c in cs]
        ys = [c[1] for c in cs]
        x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    for bx0, by0, bx1, by1 in boxes:
        if x1 < bx0 or x0 > bx1 or y1 < by0 or y0 > by1:
            return False
    return True


def walk(doc, max_depth: int = 5, skip_blocks=None, yield_inserts: bool = False,
         use_clip: bool = True, clip_stats: dict | None = None):
    """블록 안까지 재귀. `(entity, matrix44_or_None, 실효_레이어)` 를 내놓는다.

    matrix44 가 None 이면 모델스페이스 직속(변환 불필요)이다.

    yield_inserts: INSERT 자체도 내놓는다. **차압 화살표, 차압계처럼 INSERT 가 곧 데이터**인
        경우에 쓴다. 이때도 **재귀는 계속**하므로, 블록 안에 중첩된 INSERT 도 잡힌다.

    재귀를 켜면 **블록 안의 구성 요소까지 딸려온다.**
      차압흐름도에서 화살표 INSERT 39개를 재귀하면 그 블록 안의 선분 507개가 나온다.
      → **반드시 우리가 쓰는 엔티티 타입만 골라 써야 한다.** 안 그러면 화살표가 507개가 된다.
      (블록 재귀를 켜면서 기둥 블록의 철골 규격이 방 이름으로 딸려온 적이 있다)

    use_clip: 잘라내기(XCLIP) 를 지킨다. **기본 켜짐.** 끄면 예전처럼 다 가져온다.
        비교하거나 이 기능을 의심할 때만 끈다.
    clip_stats: 창 개수와 버린 수를 여기에 적는다. 넘기지 않으면 안 적는다.
        **몇 개를 버렸는지 모르는 채로 쓰지 않는다.**
    """
    skip = block_skipper(skip_blocks)
    stats = clip_stats if clip_stats is not None else {}

    def rec(container, mat, parent_layer, depth, boxes):
        for e in container:
            try:
                lay = e.dxf.layer
            except AttributeError:
                continue
            if lay == "0" and parent_layer:
                lay = parent_layer         # CAD 규칙: 블록 안 '0' 은 INSERT 레이어 상속

            if e.dxftype() == "INSERT":
                if yield_inserts and layer_visible(doc, e.dxf.layer):
                    if not boxes or _inside(e, mat, boxes, stats):
                        yield (e, mat, lay)   # INSERT 자체가 데이터인 경우
                    else:
                        stats["버림"] = stats.get("버림", 0) + 1
                if depth >= max_depth:
                    continue
                if skip(e.dxf.name):
                    continue
                if not layer_visible(doc, e.dxf.layer):
                    continue               # INSERT 가 꺼져 있으면 그 안도 안 보인다
                blk = doc.blocks.get(e.dxf.name)
                if blk is None:
                    continue               # XREF 는 빈 블록을 돌려준다
                m = e.matrix44()
                if mat is not None:
                    m = m @ mat
                sub = boxes
                if use_clip:
                    box = _wcs_clip_box(e, mat, stats)
                    if box is not None:
                        sub = boxes + [box]   # 안쪽 창은 바깥 창과 **함께** 걸린다
                yield from rec(blk, m, lay, depth + 1, sub)
                continue

            if not layer_visible(doc, lay):
                continue
            if boxes and not _inside(e, mat, boxes, stats):
                stats["버림"] = stats.get("버림", 0) + 1
                continue
            yield (e, mat, lay)

    yield from rec(doc.modelspace(), None, None, 0, [])


def world_point(p, mat):
    """블록 로컬 점 → 세계좌표. matrix44 가 회전, 축척, **거울반사**를 다 처리한다."""
    if mat is None:
        return (p.x, p.y)
    q = mat.transform((p.x, p.y, 0.0))
    return (q.x, q.y)


def world_angle(deg: float, mat) -> float:
    """블록 로컬 각도 → 세계 각도(도)."""
    import math

    if mat is None:
        return deg % 360.0
    th = math.radians(deg)
    o = mat.transform((0.0, 0.0, 0.0))
    p = mat.transform((math.cos(th), math.sin(th), 0.0))
    return math.degrees(math.atan2(p.y - o.y, p.x - o.x)) % 360.0
