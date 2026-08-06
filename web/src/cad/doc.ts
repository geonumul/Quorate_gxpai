/**
 * 도면 문서 모델.
 *
 * CAD 처럼 쓰려면 화면에 그림을 그리는 것으로는 안 되고, 고칠 수 있는 객체가 있어야 한다.
 * 여기 있는 엔티티가 그 객체다. DXF 엔티티와 1:1 로 대응시켜 두어서
 * 화면에서 고친 것이 그대로 내보내진다.
 */
export type Pt = [number, number]

export interface EntityBase {
  id: string
  /** 레이어 이름 (DXF 그룹코드 8) */
  layer: string
  /** 색번호. 0 이면 레이어 색을 따른다 (BYLAYER) */
  color?: number
  /**
   * 선종류 이름 (CONTINUOUS · CENTER · HIDDEN · DASHED …).
   * 비면 레이어의 선종류를 따른다 (BYLAYER).
   * ★중심선을 실선으로 그리면 도면을 읽는 사람이 축선을 못 알아본다.
   *   CAD 에서 선의 뜻은 절반이 선종류에 실려 있다.
   */
  ltype?: string
}

export interface ELine extends EntityBase {
  type: 'LINE'
  a: Pt
  b: Pt
}
export interface EPline extends EntityBase {
  type: 'PLINE'
  pts: Pt[]
  closed: boolean
  /**
   * 정점별 볼록도. bulge[i] 는 pts[i] 에서 다음 점까지 구간이 얼마나 휘었는지다.
   * 사잇각의 1/4 의 탄젠트이고, 0 이면 직선, 1 이면 반원이다. DXF 그룹코드 42 와 같다.
   * 실제 발주 도면에서도 폴리선 47개 중 5개가 이걸 쓴다. 없으면 호가 든 폴리선을 못 담는다.
   */
  bulge?: number[]
}

/** 볼록도를 호의 기하로 푼다. 그리기와 길이 계산에 쓴다. */
export function bulgeArc(a: Pt, b: Pt, bulge: number) {
  const chord = dist(a, b)
  if (chord === 0 || Math.abs(bulge) < 1e-12) return null
  // theta = 사잇각, bulge = tan(theta/4)
  const theta = 4 * Math.atan(bulge)
  const r = chord / (2 * Math.sin(Math.abs(theta) / 2))
  const mid: Pt = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
  const h = Math.sqrt(Math.max(0, r * r - (chord / 2) ** 2)) * (Math.abs(theta) > Math.PI ? -1 : 1)
  const ux = (b[0] - a[0]) / chord
  const uy = (b[1] - a[1]) / chord
  const sgn = bulge > 0 ? 1 : -1
  const c: Pt = [mid[0] - uy * h * sgn, mid[1] + ux * h * sgn]
  return {
    c,
    r,
    a0: deg(Math.atan2(a[1] - c[1], a[0] - c[0])),
    a1: deg(Math.atan2(b[1] - c[1], b[0] - c[0])),
    ccw: bulge > 0,
  }
}
export interface ECircle extends EntityBase {
  type: 'CIRCLE'
  c: Pt
  r: number
}
export interface EArc extends EntityBase {
  type: 'ARC'
  c: Pt
  r: number
  /** 도 단위, 반시계. CAD 규칙과 같다. */
  a0: number
  a1: number
}
export interface EText extends EntityBase {
  type: 'TEXT'
  p: Pt
  h: number
  s: string
  rot: number
  align: 'left' | 'center' | 'right'
  /**
   * 세로 기준. DXF 그룹 73 에서 온다.
   * 없으면 'base' 로 본다. 도면 실명은 대개 'middle' 이라 이걸 무시하면
   * 글자 높이의 절반만큼 위로 밀려 그려진다.
   */
  valign?: 'base' | 'bottom' | 'middle' | 'top'
}

/**
 * 벽. 선 두 개가 아니라 **기준선과 두께를 가진 하나의 객체**다.
 *
 * AutoCAD Architecture 의 벽 모델을 따랐다(사용자안내서 20장).
 *   "벽은 하나 이상의 구성요소를 가지는데, 이는 벽을 구성하는 데 사용되는 재료입니다"
 *   "문, 창을 추가할 경우 객체를 수용하도록 벽이 자동으로 조정되며"
 *   "객체를 벽에서 제거하는 경우 객체가 위치된 공간에서 벽은 자체 보수합니다"
 *
 * 선 두 개로 그려 두면 벽을 옮길 때 문이 따라오지 않고, 두께를 바꿀 수도 없다.
 */
export interface EWall extends EntityBase {
  type: 'WALL'
  /** 기준선 (중심선) */
  a: Pt
  b: Pt
  /** 전체 두께 */
  width: number
  /**
   * 구성요소. 합이 width 가 된다. 없으면 단일 재료로 본다.
   * GMP 판넬벽은 보통 단일이고, 내화벽은 석고보드+스터드처럼 여러 겹이다.
   */
  parts?: { name: string; width: number }[]
  /** 기준선에서 왼쪽으로 치우친 정도. 0 이면 가운데. */
  offset?: number
}

/**
 * 공간(실). 벽에서 파생되는 **연관 공간**이다.
 *
 * ACA 39장: "연관 공간은 경계 객체에서 생성됩니다. 경계 객체가 변경되면
 * 공간도 그에 맞게 업데이트됩니다."
 *
 * 실을 손으로 그린 폴리곤으로 두면 벽을 고칠 때마다 면적이 거짓이 된다.
 * 경계를 들고 있다가 다시 계산해야 도면과 면적표가 어긋나지 않는다.
 */
export interface ESpace extends EntityBase {
  type: 'SPACE'
  /** 계산된 경계. boundaryIds 에서 다시 만들어진다 */
  poly: Pt[]
  /** 이 공간을 둘러싼 벽들. 비어 있으면 비연관 공간(손으로 그린 것) */
  boundaryIds?: string[]
  name: string
  no: string
  /** m². poly 에서 계산한다 */
  area: number
}

/**
 * 문. **벽에 앵커로 붙는다.**
 *
 * ACA 32장(앵커):
 *   "문과 창은 일반적으로 벽에 부착됩니다"
 *   "AEC 객체가 다른 AEC 객체에 부착되면 이 객체는 부착하는 객체와 함께 이동됩니다.
 *    부착하는 객체를 삭제하면 부착된 객체도 삭제됩니다."
 * ACA 20장(벽):
 *   "객체를 벽에서 제거하는 경우 객체가 위치된 공간에서 벽은 자체 보수합니다."
 *
 * 그래서 위치를 좌표로 들고 있지 않고 **벽 위의 비율(t)** 로 들고 있다.
 * 벽을 옮기거나 늘려도 문은 벽에 남는다.
 */
export interface EDoor extends EntityBase {
  type: 'DOOR'
  /** 붙어 있는 벽. 없으면 독립형 문 */
  wallId: string | null
  /** 벽 기준선 위 위치. 0 이 시작, 1 이 끝 */
  t: number
  /** 문 폭 */
  width: number
  /** 열리는 쪽 */
  swing: 1 | -1
  /** 경첩이 어느 끝인가 */
  hinge: 'start' | 'end'
  interlock: boolean
  /** 벽에서 떨어진 독립형 문일 때만 쓰는 좌표 */
  p?: Pt
}

export type Entity = ELine | EPline | ECircle | EArc | EText | EWall | ESpace | EDoor

let seq = 0
export const newId = () => `e${(++seq).toString(36)}`

// ── 벡터 ─────────────────────────────────────────────────
export const add = (a: Pt, b: Pt): Pt => [a[0] + b[0], a[1] + b[1]]
export const sub = (a: Pt, b: Pt): Pt => [a[0] - b[0], a[1] - b[1]]
export const mul = (a: Pt, k: number): Pt => [a[0] * k, a[1] * k]
export const len = (a: Pt) => Math.hypot(a[0], a[1])
export const dist = (a: Pt, b: Pt) => Math.hypot(b[0] - a[0], b[1] - a[1])
export const deg = (r: number) => (r * 180) / Math.PI
export const rad = (d: number) => (d * Math.PI) / 180

export function rotPt(p: Pt, c: Pt, angleDeg: number): Pt {
  const t = rad(angleDeg)
  const cos = Math.cos(t)
  const sin = Math.sin(t)
  const d = sub(p, c)
  return [c[0] + d[0] * cos - d[1] * sin, c[1] + d[0] * sin + d[1] * cos]
}

export function mirrorPt(p: Pt, a: Pt, b: Pt): Pt {
  const d = sub(b, a)
  const l2 = d[0] * d[0] + d[1] * d[1]
  if (l2 === 0) return p
  const t = ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / l2
  const proj: Pt = [a[0] + d[0] * t, a[1] + d[1] * t]
  return [2 * proj[0] - p[0], 2 * proj[1] - p[1]]
}

// ── 엔티티 변환 ───────────────────────────────────────────
function mapPts(e: Entity, f: (p: Pt) => Pt): Entity {
  switch (e.type) {
    case 'LINE':
      return { ...e, a: f(e.a), b: f(e.b) }
    case 'PLINE':
      return { ...e, pts: e.pts.map(f) }
    case 'CIRCLE':
      return { ...e, c: f(e.c) }
    case 'ARC':
      return { ...e, c: f(e.c) }
    case 'TEXT':
      return { ...e, p: f(e.p) }
    case 'WALL':
      return { ...e, a: f(e.a), b: f(e.b) }
    case 'SPACE':
      return { ...e, poly: e.poly.map(f) }
    case 'DOOR':
      // 벽에 붙어 있으면 좌표가 없다. 벽이 움직이면 저절로 따라간다.
      return e.wallId ? e : { ...e, p: e.p ? f(e.p) : undefined }
  }
}

export const moveEnt = (e: Entity, d: Pt): Entity => mapPts(e, (p) => add(p, d))

export function rotateEnt(e: Entity, c: Pt, angleDeg: number): Entity {
  const r = mapPts(e, (p) => rotPt(p, c, angleDeg))
  if (r.type === 'ARC') return { ...r, a0: r.a0 + angleDeg, a1: r.a1 + angleDeg }
  if (r.type === 'TEXT') return { ...r, rot: r.rot + angleDeg }
  return r
}

export function scaleEnt(e: Entity, c: Pt, k: number): Entity {
  const r = mapPts(e, (p) => add(c, mul(sub(p, c), k)))
  if (r.type === 'CIRCLE') return { ...r, r: r.r * k }
  if (r.type === 'ARC') return { ...r, r: r.r * k }
  if (r.type === 'TEXT') return { ...r, h: r.h * k }
  return r
}

export function mirrorEnt(e: Entity, a: Pt, b: Pt): Entity {
  const r = mapPts(e, (p) => mirrorPt(p, a, b))
  if (r.type === 'ARC' && e.type === 'ARC') {
    // 반사되면 회전 방향이 뒤집힌다. 시작·끝을 바꿔야 같은 호가 나온다.
    const axis = deg(Math.atan2(b[1] - a[1], b[0] - a[0]))
    return { ...r, a0: 2 * axis - e.a1, a1: 2 * axis - e.a0 }
  }
  if (r.type === 'PLINE') return { ...r, pts: [...r.pts].reverse() }
  return r
}

/** 단순 간격띄우기. 직선·폴리라인은 법선 방향, 원·호는 반지름 증감. */
export function offsetEnt(e: Entity, d: number, side: Pt): Entity | null {
  const normalSide = (a: Pt, b: Pt): number => {
    const v = sub(b, a)
    const n: Pt = [-v[1], v[0]]
    const w = sub(side, a)
    return n[0] * w[0] + n[1] * w[1] >= 0 ? 1 : -1
  }
  switch (e.type) {
    case 'LINE': {
      const v = sub(e.b, e.a)
      const l = len(v)
      if (l === 0) return null
      const n: Pt = [-v[1] / l, v[0] / l]
      const s = normalSide(e.a, e.b)
      const o = mul(n, d * s)
      return { ...e, id: newId(), a: add(e.a, o), b: add(e.b, o) }
    }
    case 'CIRCLE': {
      const outward = dist(side, e.c) > e.r ? 1 : -1
      const r = e.r + d * outward
      return r > 0 ? { ...e, id: newId(), r } : null
    }
    case 'ARC': {
      const outward = dist(side, e.c) > e.r ? 1 : -1
      const r = e.r + d * outward
      return r > 0 ? { ...e, id: newId(), r } : null
    }
    case 'PLINE': {
      // 각 변을 밀고 이웃 변과 만나는 점을 다시 잡는다. 자기교차는 처리하지 않는다.
      const pts = e.pts
      const n = pts.length
      const segs: [Pt, Pt][] = []
      const count = e.closed ? n : n - 1
      for (let i = 0; i < count; i++) {
        const a = pts[i]
        const b = pts[(i + 1) % n]
        const v = sub(b, a)
        const l = len(v)
        if (l === 0) continue
        const nor: Pt = [-v[1] / l, v[0] / l]
        const s = normalSide(a, b)
        const o = mul(nor, d * s)
        segs.push([add(a, o), add(b, o)])
      }
      if (segs.length === 0) return null
      const out: Pt[] = []
      for (let i = 0; i < segs.length; i++) {
        const cur = segs[i]
        const prev = segs[(i - 1 + segs.length) % segs.length]
        const ip = lineIntersect(prev[0], prev[1], cur[0], cur[1], true)
        if (i === 0 && !e.closed) out.push(cur[0])
        else out.push(ip ?? cur[0])
      }
      if (!e.closed) out.push(segs[segs.length - 1][1])
      return { ...e, id: newId(), pts: out }
    }
    default:
      return null
  }
}

/** 무한 직선 교점. infinite=false 면 두 선분 안에서만. */
export function lineIntersect(
  p1: Pt,
  p2: Pt,
  p3: Pt,
  p4: Pt,
  infinite = false,
): Pt | null {
  const d1 = sub(p2, p1)
  const d2 = sub(p4, p3)
  const den = d1[0] * d2[1] - d1[1] * d2[0]
  if (Math.abs(den) < 1e-9) return null
  const t = ((p3[0] - p1[0]) * d2[1] - (p3[1] - p1[1]) * d2[0]) / den
  const u = ((p3[0] - p1[0]) * d1[1] - (p3[1] - p1[1]) * d1[0]) / den
  if (!infinite && (t < 0 || t > 1 || u < 0 || u > 1)) return null
  return [p1[0] + d1[0] * t, p1[1] + d1[1] * t]
}

// ── 조회 ─────────────────────────────────────────────────
export function entSegments(e: Entity): [Pt, Pt][] {
  if (e.type === 'LINE' || e.type === 'WALL') return [[e.a, e.b]]
  if (e.type === 'SPACE') {
    const s: [Pt, Pt][] = []
    for (let i = 0; i < e.poly.length; i++) s.push([e.poly[i], e.poly[(i + 1) % e.poly.length]])
    return s
  }
  if (e.type === 'PLINE') {
    const s: [Pt, Pt][] = []
    for (let i = 0; i < e.pts.length - 1; i++) s.push([e.pts[i], e.pts[i + 1]])
    if (e.closed && e.pts.length > 2) s.push([e.pts[e.pts.length - 1], e.pts[0]])
    return s
  }
  return []
}

/** 그립 위치. 이걸 잡아 끌면 형상이 바뀐다. */
export function gripsOf(e: Entity): Pt[] {
  switch (e.type) {
    case 'LINE':
      return [e.a, [(e.a[0] + e.b[0]) / 2, (e.a[1] + e.b[1]) / 2], e.b]
    case 'PLINE':
      return [...e.pts]
    case 'CIRCLE':
      return [
        e.c,
        [e.c[0] + e.r, e.c[1]],
        [e.c[0], e.c[1] + e.r],
        [e.c[0] - e.r, e.c[1]],
        [e.c[0], e.c[1] - e.r],
      ]
    case 'ARC':
      return [
        e.c,
        [e.c[0] + e.r * Math.cos(rad(e.a0)), e.c[1] + e.r * Math.sin(rad(e.a0))],
        [e.c[0] + e.r * Math.cos(rad(e.a1)), e.c[1] + e.r * Math.sin(rad(e.a1))],
      ]
    case 'TEXT':
      return [e.p]
    case 'WALL':
      return [e.a, [(e.a[0] + e.b[0]) / 2, (e.a[1] + e.b[1]) / 2], e.b]
    case 'SPACE':
      return [...e.poly]
    case 'DOOR':
      return e.p ? [e.p] : []
  }
}

/** 그립 하나를 옮긴다. 인덱스는 gripsOf 순서다. */
export function moveGrip(e: Entity, index: number, to: Pt): Entity {
  switch (e.type) {
    case 'LINE':
      if (index === 0) return { ...e, a: to }
      if (index === 2) return { ...e, b: to }
      return moveEnt(e, sub(to, [(e.a[0] + e.b[0]) / 2, (e.a[1] + e.b[1]) / 2])) as ELine
    case 'PLINE': {
      const pts = [...e.pts]
      pts[index] = to
      return { ...e, pts }
    }
    case 'CIRCLE':
      if (index === 0) return { ...e, c: to }
      return { ...e, r: Math.max(1e-6, dist(e.c, to)) }
    case 'ARC': {
      if (index === 0) return { ...e, c: to }
      const a = deg(Math.atan2(to[1] - e.c[1], to[0] - e.c[0]))
      return index === 1 ? { ...e, a0: a } : { ...e, a1: a }
    }
    case 'TEXT':
      return { ...e, p: to }
    case 'WALL':
      if (index === 0) return { ...e, a: to }
      if (index === 2) return { ...e, b: to }
      return moveEnt(e, sub(to, [(e.a[0] + e.b[0]) / 2, (e.a[1] + e.b[1]) / 2])) as EWall
    case 'SPACE': {
      const poly = [...e.poly]
      poly[index] = to
      return { ...e, poly, area: polyArea(poly) }
    }
    case 'DOOR':
      return { ...e, p: to }
  }
}

/**
 * 문이 실제로 놓이는 자리를 벽에서 계산한다.
 * 벽이 없으면 독립형 문의 좌표를 쓴다.
 */
export function doorPlacement(
  d: EDoor,
  walls: Entity[],
): { center: Pt; dir: Pt; normal: Pt; wall: EWall | null } | null {
  const w = walls.find((x) => x.id === d.wallId && x.type === 'WALL') as EWall | undefined
  if (!w) {
    if (!d.p) return null
    return { center: d.p, dir: [1, 0], normal: [0, 1], wall: null }
  }
  const v = sub(w.b, w.a)
  const l = len(v)
  if (l === 0) return null
  const dir: Pt = [v[0] / l, v[1] / l]
  const normal: Pt = [-dir[1], dir[0]]
  const center: Pt = [w.a[0] + v[0] * d.t, w.a[1] + v[1] * d.t]
  return { center, dir, normal, wall: w }
}

/**
 * 벽에서 문이 뚫은 구간들. 벽면선을 그릴 때 이 구간을 비워야
 * "문이 벽을 뚫고 있다"가 화면에 나타난다.
 * 문을 지우면 이 목록에서 빠지므로 벽이 저절로 메워진다.
 */
export function wallOpenings(w: EWall, ents: Entity[]): { t0: number; t1: number }[] {
  const l = dist(w.a, w.b)
  if (l === 0) return []
  return ents
    .filter((e): e is EDoor => e.type === 'DOOR' && e.wallId === w.id)
    .map((d) => ({ t0: d.t - d.width / 2 / l, t1: d.t + d.width / 2 / l }))
    .filter((o) => o.t1 > 0 && o.t0 < 1)
    .sort((a, b) => a.t0 - b.t0)
}

/** 개구부를 뺀 벽면선 조각들. */
export function wallFaceSegments(w: EWall, ents: Entity[]): [Pt, Pt][] {
  const faces = wallFaces(w)
  const holes = wallOpenings(w, ents)
  if (holes.length === 0) return faces
  const out: [Pt, Pt][] = []
  for (const [p, q] of faces) {
    let t = 0
    for (const h of holes) {
      const a = Math.max(0, Math.min(1, h.t0))
      if (a > t) out.push([lerp(p, q, t), lerp(p, q, a)])
      t = Math.max(t, Math.min(1, h.t1))
    }
    if (t < 1) out.push([lerp(p, q, t), lerp(p, q, 1)])
  }
  return out
}

const lerp = (a: Pt, b: Pt, t: number): Pt => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]

/** 폴리곤 면적 (m²). 신발끈 공식. */
export function polyArea(poly: Pt[]): number {
  let s = 0
  for (let i = 0; i < poly.length; i++) {
    const q = poly[(i + 1) % poly.length]
    s += poly[i][0] * q[1] - q[0] * poly[i][1]
  }
  return Math.abs(s) / 2 / 1_000_000
}

/** 벽의 양쪽 면 선. 그리기와 내보내기에 쓴다. */
export function wallFaces(w: EWall): [Pt, Pt][] {
  const v = sub(w.b, w.a)
  const l = len(v)
  if (l === 0) return []
  const n: Pt = [-v[1] / l, v[0] / l]
  const off = w.offset ?? 0
  const h = w.width / 2
  const side = (k: number): [Pt, Pt] => [
    [w.a[0] + n[0] * (k + off), w.a[1] + n[1] * (k + off)],
    [w.b[0] + n[0] * (k + off), w.b[1] + n[1] * (k + off)],
  ]
  return [side(h), side(-h)]
}

export function bboxOfEnt(e: Entity): { min: Pt; max: Pt } {
  const ps: Pt[] = []
  switch (e.type) {
    case 'LINE':
      ps.push(e.a, e.b)
      break
    case 'PLINE':
      ps.push(...e.pts)
      break
    case 'CIRCLE':
    case 'ARC':
      ps.push([e.c[0] - e.r, e.c[1] - e.r], [e.c[0] + e.r, e.c[1] + e.r])
      break
    case 'TEXT':
      ps.push(e.p, [e.p[0] + e.s.length * e.h * 0.6, e.p[1] + e.h])
      break
    case 'WALL':
      for (const [p, q] of wallFaces(e)) ps.push(p, q)
      break
    case 'SPACE':
      ps.push(...e.poly)
      break
    case 'DOOR':
      if (e.p) ps.push([e.p[0] - e.width, e.p[1] - e.width], [e.p[0] + e.width, e.p[1] + e.width])
      break
  }
  const xs = ps.map((p) => p[0])
  const ys = ps.map((p) => p[1])
  return { min: [Math.min(...xs), Math.min(...ys)], max: [Math.max(...xs), Math.max(...ys)] }
}

/** 점이 엔티티 위에 있는지 (허용 오차는 모형 단위). 선택 판정에 쓴다. */
export function hitEnt(e: Entity, p: Pt, tol: number): boolean {
  const segHit = (a: Pt, b: Pt) => {
    const v = sub(b, a)
    const l2 = v[0] * v[0] + v[1] * v[1]
    if (l2 === 0) return dist(p, a) <= tol
    let t = ((p[0] - a[0]) * v[0] + (p[1] - a[1]) * v[1]) / l2
    t = Math.max(0, Math.min(1, t))
    return dist(p, [a[0] + v[0] * t, a[1] + v[1] * t]) <= tol
  }
  switch (e.type) {
    case 'LINE':
      return segHit(e.a, e.b)
    case 'WALL':
      return segHit(e.a, e.b) || wallFaces(e).some(([p, q]) => segHit(p, q))
    case 'SPACE':
      return entSegments(e).some(([p, q]) => segHit(p, q))
    case 'DOOR':
      return e.p ? dist(p, e.p) <= tol + e.width / 2 : false
    case 'PLINE':
      return entSegments(e).some(([a, b]) => segHit(a, b))
    case 'CIRCLE':
      return Math.abs(dist(p, e.c) - e.r) <= tol
    case 'ARC': {
      if (Math.abs(dist(p, e.c) - e.r) > tol) return false
      let a = deg(Math.atan2(p[1] - e.c[1], p[0] - e.c[0]))
      let s = e.a0
      let t = e.a1
      const norm = (x: number) => ((x % 360) + 360) % 360
      a = norm(a)
      s = norm(s)
      t = norm(t)
      return s <= t ? a >= s && a <= t : a >= s || a <= t
    }
    case 'TEXT': {
      const bb = bboxOfEnt(e)
      return p[0] >= bb.min[0] - tol && p[0] <= bb.max[0] + tol && p[1] >= bb.min[1] - tol && p[1] <= bb.max[1] + tol
    }
  }
}

/** 창 선택(완전 포함) / 걸침 선택(하나라도 겹침) */
export function inWindow(e: Entity, min: Pt, max: Pt, crossing: boolean): boolean {
  const bb = bboxOfEnt(e)
  if (!crossing) {
    return bb.min[0] >= min[0] && bb.min[1] >= min[1] && bb.max[0] <= max[0] && bb.max[1] <= max[1]
  }
  return !(bb.max[0] < min[0] || bb.min[0] > max[0] || bb.max[1] < min[1] || bb.min[1] > max[1])
}

// ── 되돌리기 ──────────────────────────────────────────────
export interface DocState {
  entities: Entity[]
  undo: Entity[][]
  redo: Entity[][]
}

export const emptyDoc = (): DocState => ({ entities: [], undo: [], redo: [] })

/** 바꾸기 전에 현재 상태를 쌓는다. 명령 하나가 되돌리기 한 단계다. */
export function commit(d: DocState, next: Entity[]): DocState {
  return { entities: next, undo: [...d.undo.slice(-49), d.entities], redo: [] }
}

export function undoDoc(d: DocState): DocState | null {
  if (d.undo.length === 0) return null
  const prev = d.undo[d.undo.length - 1]
  return { entities: prev, undo: d.undo.slice(0, -1), redo: [...d.redo, d.entities] }
}

export function redoDoc(d: DocState): DocState | null {
  if (d.redo.length === 0) return null
  const next = d.redo[d.redo.length - 1]
  return { entities: next, undo: [...d.undo, d.entities], redo: d.redo.slice(0, -1) }
}
