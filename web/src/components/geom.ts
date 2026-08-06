import type { Room } from '../data/demoPlan'

/** DXF 는 y 가 위로, SVG 는 아래로 증가한다. */
export const flip = (y: number) => -y

export function centroid(poly: [number, number][]): [number, number] {
  let a = 0
  let cx = 0
  let cy = 0
  for (let i = 0; i < poly.length; i++) {
    const [x1, y1] = poly[i]
    const [x2, y2] = poly[(i + 1) % poly.length]
    const f = x1 * y2 - x2 * y1
    a += f
    cx += (x1 + x2) * f
    cy += (y1 + y2) * f
  }
  a *= 0.5
  return [cx / (6 * a), cy / (6 * a)]
}

export interface BBox {
  minX: number
  minY: number
  maxX: number
  maxY: number
  w: number
  h: number
}

export function bboxOf(rooms: Room[]): BBox {
  let minX = Infinity
  let minY = Infinity
  let maxX = -Infinity
  let maxY = -Infinity
  for (const r of rooms) {
    for (const [x, y] of r.poly) {
      if (x < minX) minX = x
      if (x > maxX) maxX = x
      if (y < minY) minY = y
      if (y > maxY) maxY = y
    }
  }
  return { minX, minY, maxX, maxY, w: maxX - minX, h: maxY - minY }
}

export function rectOf(poly: [number, number][]) {
  const xs = poly.map((p) => p[0])
  const ys = poly.map((p) => p[1])
  return {
    x0: Math.min(...xs),
    y0: Math.min(...ys),
    x1: Math.max(...xs),
    y1: Math.max(...ys),
  }
}

export interface DimBand {
  y0: number
  y1: number
  xs: number[]
}

/**
 * 같은 y 대역에 놓인 방들을 한 줄로 묶어 치수 체인을 만든다.
 * 출력 도면의 연속 치수선이 여기서 나온다.
 */
export function dimBands(rooms: Room[]): DimBand[] {
  const groups = new Map<string, { y0: number; y1: number; xs: Set<number> }>()
  for (const r of rooms) {
    const { x0, y0, x1, y1 } = rectOf(r.poly)
    const key = `${y0}_${y1}`
    let g = groups.get(key)
    if (!g) {
      g = { y0, y1, xs: new Set() }
      groups.set(key, g)
    }
    g.xs.add(x0)
    g.xs.add(x1)
  }
  return [...groups.values()]
    .filter((g) => g.xs.size > 2)
    .map((g) => ({ y0: g.y0, y1: g.y1, xs: [...g.xs].sort((a, b) => a - b) }))
    .sort((a, b) => b.y0 - a.y0)
}

/**
 * 수정 구름표시(revision cloud). 지적 사항 표기에 쓰는 CAD 관례다.
 * 화면 좌표계(y 아래로 증가) 기준 시계방향으로 돌면서 바깥으로 부푼다.
 */
export function cloudPath(
  x0: number,
  yTop: number,
  x1: number,
  yBot: number,
  r: number,
): string {
  const pts: [number, number][] = []
  const walk = (ax: number, ay: number, bx: number, by: number) => {
    const len = Math.hypot(bx - ax, by - ay)
    const n = Math.max(2, Math.round(len / (r * 1.8)))
    for (let i = 0; i < n; i++) {
      pts.push([ax + ((bx - ax) * i) / n, ay + ((by - ay) * i) / n])
    }
  }
  walk(x0, yTop, x1, yTop)
  walk(x1, yTop, x1, yBot)
  walk(x1, yBot, x0, yBot)
  walk(x0, yBot, x0, yTop)

  let d = `M ${pts[0][0]} ${pts[0][1]}`
  for (let i = 1; i <= pts.length; i++) {
    const p = pts[i % pts.length]
    d += ` A ${r} ${r} 0 0 1 ${p[0]} ${p[1]}`
  }
  return d + ' Z'
}
