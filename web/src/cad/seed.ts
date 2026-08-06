import { ARROWS, DOORS, type FloorId, type Room } from '../data/demoPlan'
import { L } from './layers'
import { deg, newId, type Entity, type EWall } from './doc'
import { GMP } from './arch'

/**
 * 도면 데이터를 편집 가능한 엔티티로 편다.
 *
 * 작업화면에서 고칠 수 있으려면 화면에 그리는 그림이 아니라 객체여야 한다.
 * 여기서 만든 것이 그대로 DXF 로 나간다.
 */
export function seedEntities(rooms: Room[], floor: FloorId): Entity[] {
  const out: Entity[] = []

  // 실 경계를 벽 객체로 편다. 선이 아니라 벽이어야 문을 달 수 있다.
  const wallOf = new Map<string, string[]>()
  for (const r of rooms) {
    const ids: string[] = []
    for (let i = 0; i < r.poly.length; i++) {
      const a = r.poly[i]
      const b = r.poly[(i + 1) % r.poly.length]
      const id = newId()
      ids.push(id)
      out.push({
        id,
        type: 'WALL',
        layer: L.wallInt.name,
        a: [a[0], a[1]],
        b: [b[0], b[1]],
        width: GMP.wall.panel,
      })
    }
    wallOf.set(r.no, ids)
    const xs = r.poly.map((p) => p[0])
    const ys = r.poly.map((p) => p[1])
    const cx = (Math.min(...xs) + Math.max(...xs)) / 2
    const cy = (Math.min(...ys) + Math.max(...ys)) / 2
    out.push({
      id: newId(),
      type: 'TEXT',
      layer: L.textM.name,
      p: [cx, cy + 400],
      h: 350,
      s: r.name,
      rot: 0,
      align: 'center',
    })
    out.push({
      id: newId(),
      type: 'TEXT',
      layer: L.textS.name,
      p: [cx, cy - 200],
      h: 250,
      s: `${r.no}  ${r.areaM2.toFixed(1)}m2`,
      rot: 0,
      align: 'center',
    })
    out.push({
      id: newId(),
      type: 'TEXT',
      layer: L.gxpGrade.name,
      p: [cx, cy - 750],
      h: 250,
      s: `${r.grade} / ${r.pressure}Pa`,
      rot: 0,
      align: 'center',
    })
  }

  // 문을 벽에 앵커로 단다. 좌표가 아니라 벽 위 비율로 붙여야 벽이 움직여도 따라온다.
  const walls = out.filter((e): e is EWall => e.type === 'WALL')
  for (const d of DOORS.filter((x) => x.floor === floor)) {
    // 문 중심에 가장 가까운 벽을 찾는다
    let best: { w: EWall; t: number; dist: number } | null = null
    for (const w of walls) {
      const vx = w.b[0] - w.a[0]
      const vy = w.b[1] - w.a[1]
      const l2 = vx * vx + vy * vy
      if (l2 === 0) continue
      let t = ((d.x - w.a[0]) * vx + (d.y - w.a[1]) * vy) / l2
      t = Math.max(0, Math.min(1, t))
      const px = w.a[0] + vx * t
      const py = w.a[1] + vy * t
      const dd = Math.hypot(px - d.x, py - d.y)
      if (!best || dd < best.dist) best = { w, t, dist: dd }
    }
    if (!best || best.dist > 400) continue
    const l = Math.hypot(best.w.b[0] - best.w.a[0], best.w.b[1] - best.w.a[1])
    const half = d.width / 2 / l
    out.push({
      id: newId(),
      type: 'DOOR',
      layer: L.door.name,
      wallId: best.w.id,
      t: Math.max(half, Math.min(1 - half, best.t)),
      width: d.width,
      swing: d.swing,
      hinge: 'start',
      interlock: d.interlock,
    })
  }

  for (const a of ARROWS.filter((x) => x.floor === floor)) {
    out.push({ id: newId(), type: 'LINE', layer: L.gxpPres.name, a: a.from, b: a.to })
    const ang = deg(Math.atan2(a.to[1] - a.from[1], a.to[0] - a.from[0]))
    const h = 320
    const t = (ang * Math.PI) / 180
    const bx = a.to[0] - Math.cos(t) * h
    const by = a.to[1] - Math.sin(t) * h
    const w = h * 0.36
    out.push({
      id: newId(),
      type: 'PLINE',
      layer: L.gxpPres.name,
      closed: true,
      pts: [
        a.to,
        [bx - Math.sin(t) * w, by + Math.cos(t) * w],
        [bx + Math.sin(t) * w, by - Math.cos(t) * w],
      ],
    })
  }

  return out
}
