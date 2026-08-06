import {
  dist,
  entSegments,
  lineIntersect,
  rad,
  sub,
  type Entity,
  type Pt,
} from './doc'
import type { OsnapMode } from './settings'

/**
 * 객체 스냅.
 * 커서 근처의 특징점을 찾아 정확한 좌표에 붙인다. 이게 없으면 CAD 가 아니라 그림판이다.
 */
export interface SnapHit {
  mode: OsnapMode
  pt: Pt
  /** 커서로부터의 화면 거리 (px) */
  d: number
}

/** 앞에 있는 것이 우선. 끝점이 근처점보다 세다. */
const PRIORITY: OsnapMode[] = ['end', 'int', 'mid', 'cen', 'qua', 'nod', 'per', 'nea']

export function findSnap(
  entities: Entity[],
  cursor: Pt,
  /** 모형 단위 허용 반경 */
  tol: number,
  modes: Record<OsnapMode, boolean>,
  /** 직교 스냅의 기준점 (명령이 진행 중일 때만) */
  base?: Pt,
): SnapHit | null {
  const hits: SnapHit[] = []
  const push = (mode: OsnapMode, pt: Pt) => {
    if (!modes[mode]) return
    const d = dist(cursor, pt)
    if (d <= tol) hits.push({ mode, pt, d })
  }

  // 근처 엔티티만 본다. 전부 훑으면 커서가 무거워진다.
  const near = entities.filter((e) => {
    const segs = entSegments(e)
    if (segs.length > 0) {
      return segs.some(
        ([a, b]) =>
          Math.min(a[0], b[0]) - tol <= cursor[0] &&
          cursor[0] <= Math.max(a[0], b[0]) + tol &&
          Math.min(a[1], b[1]) - tol <= cursor[1] &&
          cursor[1] <= Math.max(a[1], b[1]) + tol,
      )
    }
    if (e.type === 'CIRCLE' || e.type === 'ARC') return dist(cursor, e.c) <= e.r + tol
    if (e.type === 'TEXT') return dist(cursor, e.p) <= tol * 4
    return false
  })

  for (const e of near) {
    for (const [a, b] of entSegments(e)) {
      push('end', a)
      push('end', b)
      push('mid', [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2])
      // 근처점: 선분 위 최근접
      const v = sub(b, a)
      const l2 = v[0] * v[0] + v[1] * v[1]
      if (l2 > 0) {
        let t = ((cursor[0] - a[0]) * v[0] + (cursor[1] - a[1]) * v[1]) / l2
        t = Math.max(0, Math.min(1, t))
        push('nea', [a[0] + v[0] * t, a[1] + v[1] * t])
        // 직교: 기준점에서 이 선분에 내린 발
        if (base) {
          let s = ((base[0] - a[0]) * v[0] + (base[1] - a[1]) * v[1]) / l2
          s = Math.max(0, Math.min(1, s))
          push('per', [a[0] + v[0] * s, a[1] + v[1] * s])
        }
      }
    }
    if (e.type === 'CIRCLE' || e.type === 'ARC') {
      push('cen', e.c)
      for (const ang of [0, 90, 180, 270]) {
        push('qua', [e.c[0] + e.r * Math.cos(rad(ang)), e.c[1] + e.r * Math.sin(rad(ang))])
      }
      if (e.type === 'ARC') {
        push('end', [e.c[0] + e.r * Math.cos(rad(e.a0)), e.c[1] + e.r * Math.sin(rad(e.a0))])
        push('end', [e.c[0] + e.r * Math.cos(rad(e.a1)), e.c[1] + e.r * Math.sin(rad(e.a1))])
      }
    }
    if (e.type === 'TEXT') push('nod', e.p)
  }

  // 교차점: 근처 선분끼리만 본다
  if (modes.int) {
    const segs: [Pt, Pt][] = near.flatMap((e) => entSegments(e))
    for (let i = 0; i < segs.length; i++) {
      for (let j = i + 1; j < segs.length; j++) {
        const ip = lineIntersect(segs[i][0], segs[i][1], segs[j][0], segs[j][1])
        if (ip) push('int', ip)
      }
    }
  }

  if (hits.length === 0) return null
  hits.sort((x, y) => {
    const p = PRIORITY.indexOf(x.mode) - PRIORITY.indexOf(y.mode)
    if (p !== 0) return p
    return x.d - y.d
  })
  return hits[0]
}

/** 직교(ORTHO) 구속. 기준점에서 수평 또는 수직으로 고정한다. */
export function applyOrtho(base: Pt, p: Pt): Pt {
  return Math.abs(p[0] - base[0]) >= Math.abs(p[1] - base[1]) ? [p[0], base[1]] : [base[0], p[1]]
}

/** 극좌표 추적. 지정 각도의 배수로 스냅한다. */
export function applyPolar(base: Pt, p: Pt, stepDeg: number): Pt {
  const dx = p[0] - base[0]
  const dy = p[1] - base[1]
  const r = Math.hypot(dx, dy)
  if (r === 0) return p
  const a = (Math.atan2(dy, dx) * 180) / Math.PI
  const snapped = Math.round(a / stepDeg) * stepDeg
  const t = rad(snapped)
  return [base[0] + r * Math.cos(t), base[1] + r * Math.sin(t)]
}
