import {
  deg,
  dist,
  entSegments,
  len,
  mul,
  newId,
  rad,
  sub,
  type Entity,
  type Pt,
} from './doc'
import { ARCH_REF, DEFAULT_WALL_T, GMP } from './arch'
import { dist as _d, polyArea, type EWall } from './doc'
void _d
import { L } from './layers'
import type { Command } from './commands'

/**
 * 실무 리습이 하던 일을 명령으로 옮긴 것.
 *
 * 출처: `CAD자료/` 의 리습 151개. 이름과 조작 순서를 최대한 그대로 맞췄다.
 * 손에 익은 사람이 명령어만 치면 같은 결과가 나와야 하기 때문이다.
 */

const byId = (ents: Entity[], ids: string[]) => {
  const s = new Set(ids)
  return ents.filter((e) => s.has(e.id))
}

/** 엔티티 전체 길이 */
function totalLength(e: Entity): number {
  if (e.type === 'CIRCLE') return 2 * Math.PI * e.r
  if (e.type === 'ARC') {
    let sweep = e.a1 - e.a0
    while (sweep < 0) sweep += 360
    return (sweep / 360) * 2 * Math.PI * e.r
  }
  return entSegments(e).reduce((s, [a, b]) => s + dist(a, b), 0)
}

/** 수정 구름표시를 호의 연속으로 만든다. 폴리선에 bulge 가 없어서 ARC 로 푼다. */
function cloudArcs(x0: number, y0: number, x1: number, y1: number, r: number, layer: string): Entity[] {
  const out: Entity[] = []
  const walk = (ax: number, ay: number, bx: number, by: number) => {
    const l = Math.hypot(bx - ax, by - ay)
    const n = Math.max(1, Math.round(l / (r * 1.6)))
    for (let i = 0; i < n; i++) {
      const p0: Pt = [ax + ((bx - ax) * i) / n, ay + ((by - ay) * i) / n]
      const p1: Pt = [ax + ((bx - ax) * (i + 1)) / n, ay + ((by - ay) * (i + 1)) / n]
      const mx = (p0[0] + p1[0]) / 2
      const my = (p0[1] + p1[1]) / 2
      const half = dist(p0, p1) / 2
      const rr = Math.max(half * 1.02, r)
      // 바깥쪽으로 부풀도록 중심을 안쪽으로 민다
      const dx = (p1[0] - p0[0]) / (half * 2)
      const dy = (p1[1] - p0[1]) / (half * 2)
      const h = Math.sqrt(Math.max(0, rr * rr - half * half))
      const cx = mx + dy * h
      const cy = my - dx * h
      out.push({
        id: newId(),
        type: 'ARC',
        layer,
        c: [cx, cy],
        r: rr,
        a0: deg(Math.atan2(p0[1] - cy, p0[0] - cx)),
        a1: deg(Math.atan2(p1[1] - cy, p1[0] - cx)),
      })
    }
  }
  walk(x0, y0, x1, y0)
  walk(x1, y0, x1, y1)
  walk(x1, y1, x0, y1)
  walk(x0, y1, x0, y0)
  return out
}

/**
 * 벽 끝점을 이어 닫힌 고리를 만든다. 못 만들면 null.
 * ACA 의 연관 공간이 경계에서 형상을 얻는 방식과 같다.
 */
function wallLoop(walls: Entity[]): Pt[] | null {
  const segs = walls
    .filter((w): w is Extract<Entity, { type: 'WALL' }> => w.type === 'WALL')
    .map((w) => ({ a: w.a, b: w.b, used: false }))
  if (segs.length < 3) return null
  const tol = 5
  const loop: Pt[] = [segs[0].a, segs[0].b]
  segs[0].used = true
  for (let guard = 0; guard < segs.length * 2; guard++) {
    const tail = loop[loop.length - 1]
    if (loop.length > 2 && dist(tail, loop[0]) <= tol) {
      loop.pop()
      return loop
    }
    const nxt = segs.find(
      (s) => !s.used && (dist(s.a, tail) <= tol || dist(s.b, tail) <= tol),
    )
    if (!nxt) return null
    nxt.used = true
    loop.push(dist(nxt.a, tail) <= tol ? nxt.b : nxt.a)
  }
  return null
}

export const ARCH_COMMANDS: Command[] = [
  {
    name: 'WALLDRAW',
    aliases: ['WA'],
    desc: '중심선 기준 벽 그리기',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '중심선 선택' }).ids ?? []
      if (ids.length === 0) return
      const t = (yield { kind: 'num', msg: '벽체 두께 지정', def: DEFAULT_WALL_T, numFrom: 'dist' }).num!
      if (!(t > 0)) return
      // 선 두 개를 따로 놓지 않고 벽 객체 하나를 만든다.
      // 그래야 나중에 두께를 바꾸거나 문을 붙일 수 있다.
      const made: Entity[] = []
      for (const e of byId(ctx.ents(), ids)) {
        const segs = entSegments(e)
        for (const [a, b] of segs) {
          if (dist(a, b) === 0) continue
          made.push({
            id: newId(),
            type: 'WALL',
            layer: L.wallInt.name,
            a,
            b,
            width: t,
          })
        }
      }
      if (made.length === 0) return
      ctx.setEnts([...ctx.ents(), ...made])
      ctx.log(`벽 ${made.length}개를 만들었다. 두께 ${t}. 기준선은 그대로 뒀다.`)
    },
  },
  {
    name: 'SPACEAUTO',
    aliases: ['SPC'],
    desc: '벽으로 둘러싸인 공간(실) 만들기',
    *run(ctx) {
      // ACA 의 연관 공간과 같은 개념이다. 경계(벽)에서 실을 만들고 그 관계를 들고 있는다.
      const ids = (yield { kind: 'select', msg: '실을 둘러싼 벽 선택' }).ids ?? []
      const walls = byId(ctx.ents(), ids).filter((e) => e.type === 'WALL')
      if (walls.length < 3) {
        ctx.log('벽을 세 개 이상 골라야 닫힌 공간이 된다.')
        return
      }
      const poly = wallLoop(walls)
      if (!poly) {
        ctx.log('벽이 닫힌 고리를 이루지 않는다. 끝이 안 만난 곳이 있는지 봐라.')
        return
      }
      const name = (yield { kind: 'text', msg: '실명' }).str ?? '실'
      const no = (yield { kind: 'text', msg: '실번호' }).str ?? ''
      const area = polyArea(poly)
      ctx.setEnts([
        ...ctx.ents(),
        {
          id: newId(),
          type: 'SPACE',
          layer: L.gxpRoom.name,
          poly,
          boundaryIds: walls.map((w) => w.id),
          name,
          no,
          area,
        },
      ])
      ctx.log(`${name} (${no}) · ${area.toFixed(2)} m²`)
    },
  },
  {
    name: 'SPACEUPDATE',
    aliases: ['SPU'],
    desc: '벽이 바뀐 만큼 공간을 다시 계산',
    *run(ctx) {
      // 경계가 바뀌었는데 면적이 그대로면 그 면적표는 거짓이 된다.
      const ents = ctx.ents()
      let n = 0
      const next = ents.map((e) => {
        if (e.type !== 'SPACE' || !e.boundaryIds?.length) return e
        const walls = ents.filter(
          (x) => x.type === 'WALL' && e.boundaryIds!.includes(x.id),
        )
        if (walls.length < 3) return e
        const poly = wallLoop(walls)
        if (!poly) return e
        const area = polyArea(poly)
        if (Math.abs(area - e.area) < 1e-9) return e
        n++
        ctx.log(`  ${e.name} ${e.area.toFixed(2)} → ${area.toFixed(2)} m²`)
        return { ...e, poly, area }
      })
      if (n === 0) {
        ctx.log('바뀐 공간이 없다.')
        return
      }
      ctx.setEnts(next)
      ctx.log(`${n}개 공간을 갱신했다.`)
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
  {
    name: 'WALLCLEAN',
    aliases: ['WCK'],
    desc: '맞물리지 않은 벽 끝 찾기',
    *run(ctx) {
      // ACA 가 "올바르게 결합되지 않은 벽 교차 식별" 이라고 부르는 것.
      // 벽 끝이 안 만나면 공간이 닫히지 않고 면적이 안 나온다.
      const walls = ctx.ents().filter((e) => e.type === 'WALL')
      const tol = 5
      const open: string[] = []
      for (const w of walls) {
        for (const [label, p] of [
          ['시작', w.a],
          ['끝', w.b],
        ] as const) {
          const met = walls.some(
            (o) => o.id !== w.id && (dist(o.a, p) <= tol || dist(o.b, p) <= tol),
          )
          if (!met) open.push(`  (${p[0].toFixed(0)}, ${p[1].toFixed(0)})  ${label}`)
        }
      }
      if (open.length === 0) {
        ctx.log(`벽 ${walls.length}개 전부 맞물려 있다.`)
      } else {
        ctx.log(`맞물리지 않은 벽 끝 ${open.length}곳`)
        open.forEach((l) => ctx.log(l))
      }
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
  {
    name: 'DOORINSERT',
    aliases: ['DR'],
    desc: '벽에 문 달기 (앵커)',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '문을 달 벽 선택' }).ids ?? []
      const wall = byId(ctx.ents(), ids).find((e) => e.type === 'WALL') as EWall | undefined
      if (!wall) {
        ctx.log('벽을 골라야 한다. 선이 아니라 WA 로 만든 벽이어야 한다.')
        return
      }
      ctx.setSel([])
      const p = (yield {
        kind: 'point',
        msg: '문 위치를 벽 위에서 지정',
        preview: { kind: 'ghost', pts: [wall.a], ids: [wall.id] },
      }).pt
      if (!p) return
      const width = (yield {
        kind: 'num',
        msg: '문 폭',
        def: ARCH_REF.door.room.w,
        numFrom: 'dist',
      }).num!
      if (!(width > 0)) return

      // 클릭한 점을 벽 기준선 위 비율로 바꾼다. 좌표가 아니라 비율로 들고 있어야
      // 벽을 옮기거나 늘려도 문이 벽에 남는다.
      const v: Pt = [wall.b[0] - wall.a[0], wall.b[1] - wall.a[1]]
      const l2 = v[0] * v[0] + v[1] * v[1]
      let t = ((p[0] - wall.a[0]) * v[0] + (p[1] - wall.a[1]) * v[1]) / l2
      const half = width / 2 / Math.sqrt(l2)
      t = Math.max(half, Math.min(1 - half, t))

      const swing = (yield {
        kind: 'keyword',
        msg: '열리는 쪽 [왼쪽(L)/오른쪽(R)]',
        opts: [
          { key: 'L', label: '왼쪽' },
          { key: 'R', label: '오른쪽' },
        ],
      }).key
      const lock = (yield {
        kind: 'keyword',
        msg: '인터락 [아니오(N)/예(Y)]',
        opts: [
          { key: 'N', label: '아니오' },
          { key: 'Y', label: '예' },
        ],
      }).key

      ctx.setEnts([
        ...ctx.ents(),
        {
          id: newId(),
          type: 'DOOR',
          layer: L.door.name,
          wallId: wall.id,
          t,
          width,
          swing: swing === 'R' ? -1 : 1,
          hinge: 'start',
          interlock: lock === 'Y',
        },
      ])
      ctx.log(`문 ${width}mm 를 벽에 달았다. 벽을 옮기면 같이 따라간다.`)
    },
  },
  {
    name: 'ANCHORCHECK',
    aliases: ['ACK'],
    desc: '벽 없는 문 찾기 (앵커 끊김)',
    *run(ctx) {
      const ents = ctx.ents()
      const wallIds = new Set(ents.filter((e) => e.type === 'WALL').map((e) => e.id))
      const orphans = ents.filter(
        (e) => e.type === 'DOOR' && e.wallId && !wallIds.has(e.wallId),
      )
      const doors = ents.filter((e) => e.type === 'DOOR')
      if (orphans.length === 0) {
        ctx.log(`문 ${doors.length}개 전부 벽에 붙어 있다.`)
      } else {
        // ACA 는 벽을 지우면 붙은 문도 같이 지운다. 우리는 지우지 않고 알린다.
        // 도면 검수에서는 "사라진 것"보다 "떠 있는 것"을 보여주는 편이 안전하다.
        ctx.log(`벽이 없어진 문 ${orphans.length}개. 벽을 되살리거나 문을 지워야 한다.`)
      }
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
  {
    name: 'REVCLOUD',
    aliases: ['REVB', 'REV'],
    desc: '수정 구름표시',
    *run(ctx) {
      const a = (yield { kind: 'point', msg: '영역의 좌측 하단점 지정' }).pt!
      const b = (yield { kind: 'point', msg: '영역의 우측 상단점 지정', base: a }).pt!
      const w = Math.abs(b[0] - a[0])
      const h = Math.abs(b[1] - a[1])
      const r = (yield {
        kind: 'num',
        msg: '호 반지름 지정',
        def: Math.max(200, Math.round(Math.min(w, h) / 12)),
        numFrom: 'dist',
      }).num!
      const arcs = cloudArcs(
        Math.min(a[0], b[0]),
        Math.min(a[1], b[1]),
        Math.max(a[0], b[0]),
        Math.max(a[1], b[1]),
        r,
        L.rev.name,
      )
      ctx.setEnts([...ctx.ents(), ...arcs])
      ctx.log(`구름표시 (호 ${arcs.length}개) · 레이어 ${L.rev.name}`)
    },
  },
  {
    name: 'OPENMARK',
    aliases: ['XX'],
    desc: '영역 안 대각선 X 표시 (개구부)',
    *run(ctx) {
      const p1 = (yield { kind: 'point', msg: '좌측 하단점 지정' }).pt!
      const p3 = (yield { kind: 'point', msg: '우측 상단점 지정', base: p1 }).pt!
      const p2: Pt = [p1[0], p3[1]]
      const p4: Pt = [p3[0], p1[1]]
      ctx.setEnts([
        ...ctx.ents(),
        { id: newId(), type: 'LINE', layer: L.symb.name, a: p1, b: p3 },
        { id: newId(), type: 'LINE', layer: L.symb.name, a: p2, b: p4 },
      ])
      ctx.log(`개구부 표시 · 레이어 ${L.symb.name}`)
    },
  },
  {
    name: 'LENGTHEN300',
    aliases: ['LC'],
    desc: '선 양 끝 300 연장 (중심선용)',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '연장할 선 선택' }).ids ?? []
      if (ids.length === 0) return
      const d = (yield { kind: 'num', msg: '연장 길이', def: 300, numFrom: 'dist' }).num!
      let n = 0
      const next = ctx.ents().map((e) => {
        if (!ids.includes(e.id) || e.type !== 'LINE') return e
        const v = sub(e.b, e.a)
        const l = len(v)
        if (l === 0) return e
        const u = mul(v, d / l)
        n++
        return { ...e, a: sub(e.a, u), b: [e.b[0] + u[0], e.b[1] + u[1]] as Pt }
      })
      ctx.setEnts(next)
      ctx.log(`${n}개를 양쪽으로 ${d}씩 연장했다.`)
    },
  },
  {
    name: 'PEDITJOIN',
    aliases: ['PJ'],
    desc: '선을 폴리선으로 결합',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '결합할 선 선택' }).ids ?? []
      const lines = byId(ctx.ents(), ids).filter((e) => e.type === 'LINE')
      if (lines.length < 2) {
        ctx.log('선이 두 개 이상이어야 한다.')
        return
      }
      // 끝점이 맞닿는 것끼리 이어 붙인다. 허용 오차는 1mm.
      const tol = 1
      const pool = [...lines] as { a: Pt; b: Pt; id: string }[]
      const chain: Pt[] = [pool[0].a, pool[0].b]
      const used = new Set([pool[0].id])
      let grew = true
      while (grew) {
        grew = false
        for (const s of pool) {
          if (used.has(s.id)) continue
          const head = chain[0]
          const tail = chain[chain.length - 1]
          if (dist(tail, s.a) <= tol) chain.push(s.b)
          else if (dist(tail, s.b) <= tol) chain.push(s.a)
          else if (dist(head, s.a) <= tol) chain.unshift(s.b)
          else if (dist(head, s.b) <= tol) chain.unshift(s.a)
          else continue
          used.add(s.id)
          grew = true
        }
      }
      const closed = dist(chain[0], chain[chain.length - 1]) <= tol
      if (closed) chain.pop()
      const keep = ctx.ents().filter((e) => !used.has(e.id))
      ctx.setEnts([
        ...keep,
        { id: newId(), type: 'PLINE', layer: lines[0].layer, pts: chain, closed },
      ])
      ctx.log(`${used.size}개를 폴리선으로 묶었다${closed ? ' (닫힘)' : ''}.`)
    },
  },
  {
    name: 'TEXTHEIGHT',
    aliases: ['TH'],
    desc: '문자 높이 일괄 변경',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '높이를 바꿀 문자 선택' }).ids ?? []
      if (ids.length === 0) return
      const h = (yield { kind: 'num', msg: '새 높이 입력', def: 300, numFrom: 'dist' }).num!
      if (!(h > 0)) return
      let n = 0
      const next = ctx.ents().map((e) => {
        if (!ids.includes(e.id) || e.type !== 'TEXT') return e
        n++
        return { ...e, h }
      })
      ctx.setEnts(next)
      ctx.log(`문자 ${n}개의 높이를 ${h} 로 바꿨다.`)
    },
  },
  {
    name: 'TEXTCOPY',
    aliases: ['TC'],
    desc: '기준 문자 내용으로 덮어쓰기',
    *run(ctx) {
      const src = (yield { kind: 'select', msg: '원본 문자 선택' }).ids ?? []
      const s0 = byId(ctx.ents(), src).find((e) => e.type === 'TEXT')
      if (!s0 || s0.type !== 'TEXT') {
        ctx.log('문자를 선택해야 한다.')
        return
      }
      ctx.setSel([])
      const dst = (yield { kind: 'select', msg: '바꿀 문자 선택' }).ids ?? []
      let n = 0
      const next = ctx.ents().map((e) => {
        if (!dst.includes(e.id) || e.type !== 'TEXT' || e.id === s0.id) return e
        n++
        return { ...e, s: s0.s }
      })
      ctx.setEnts(next)
      ctx.log(`${n}개를 "${s0.s}" 로 바꿨다.`)
    },
  },
  {
    name: 'QNUMBER',
    aliases: ['QN'],
    desc: '넘버링 (자릿수 유지)',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '번호를 매길 문자 선택' }).ids ?? []
      const texts = byId(ctx.ents(), ids).filter((e) => e.type === 'TEXT')
      if (texts.length === 0) return
      const start = (yield { kind: 'num', msg: '시작 번호', def: 1 }).num!
      const step = (yield { kind: 'num', msg: '증가값', def: 1 }).num!
      // 위에서 아래로, 왼쪽에서 오른쪽으로. 실무 리습과 같은 순서다.
      const sorted = [...texts].sort((a, b) => {
        if (a.type !== 'TEXT' || b.type !== 'TEXT') return 0
        if (Math.abs(a.p[1] - b.p[1]) > 1) return b.p[1] - a.p[1]
        return a.p[0] - b.p[0]
      })
      // 첫 문자에서 숫자 부분의 자릿수를 읽어 그대로 유지한다
      const first = sorted[0]
      const m = first.type === 'TEXT' ? first.s.match(/(\D*)(\d+)(\D*)/) : null
      const pre = m?.[1] ?? ''
      const width = m?.[2].length ?? 1
      const post = m?.[3] ?? ''
      const map = new Map<string, string>()
      sorted.forEach((e, i) => {
        const v = start + step * i
        map.set(e.id, `${pre}${String(v).padStart(width, '0')}${post}`)
      })
      ctx.setEnts(
        ctx.ents().map((e) => (map.has(e.id) && e.type === 'TEXT' ? { ...e, s: map.get(e.id)! } : e)),
      )
      ctx.log(`${sorted.length}개에 번호를 매겼다. ${pre}${String(start).padStart(width, '0')}${post} 부터`)
    },
  },
  {
    name: 'LENTEXT',
    // 리습 모음은 DS 였지만 공식 표에서 DS 는 DSETTINGS 다. QDS 로 옮겼다
    // (같은 리습 모음 안에 qds 라는 이름이 이미 있어 낯설지 않다).
    aliases: ['QDS'],
    desc: '길이를 재서 문자로 기입',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '길이를 잴 객체 선택' }).ids ?? []
      const total = byId(ctx.ents(), ids).reduce((s, e) => s + totalLength(e), 0)
      if (total === 0) return
      ctx.log(`전체 길이 = ${total.toFixed(1)} mm  (${(total / 1000).toFixed(3)} m)`)
      const p = (yield { kind: 'point', msg: '문자 위치 지정' }).pt
      if (!p) return
      ctx.setEnts([
        ...ctx.ents(),
        {
          id: newId(),
          type: 'TEXT',
          layer: L.textS.name,
          p,
          h: 300,
          s: `${(total / 1000).toFixed(3)} m`,
          rot: 0,
          align: 'left',
        },
      ])
    },
  },
  {
    name: 'NUMSUM',
    aliases: ['NP'],
    desc: '선택한 숫자 문자의 합계 기입',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '더할 숫자 문자 선택' }).ids ?? []
      let sum = 0
      let n = 0
      for (const e of byId(ctx.ents(), ids)) {
        if (e.type !== 'TEXT') continue
        const v = parseFloat(e.s.replace(/[^\d.-]/g, ''))
        if (Number.isFinite(v)) {
          sum += v
          n++
        }
      }
      if (n === 0) {
        ctx.log('숫자로 읽을 수 있는 문자가 없다.')
        return
      }
      ctx.log(`합계 = ${sum.toFixed(2)}  (${n}개)`)
      const p = (yield { kind: 'point', msg: '문자 위치 지정' }).pt
      if (!p) return
      ctx.setEnts([
        ...ctx.ents(),
        {
          id: newId(),
          type: 'TEXT',
          layer: L.textS.name,
          p,
          h: 300,
          s: sum.toFixed(2),
          rot: 0,
          align: 'left',
        },
      ])
    },
  },
  {
    name: 'CLEANDUP',
    aliases: ['CTL', 'WW'],
    desc: '중첩된 선 제거',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '검사할 객체 선택 (Enter 면 전체)' }).ids ?? []
      const target = ids.length > 0 ? byId(ctx.ents(), ids) : ctx.ents()
      const lines = target.filter((e) => e.type === 'LINE')
      const dead = new Set<string>()
      const tol = 1
      const angOf = (e: Entity) =>
        e.type === 'LINE' ? Math.atan2(e.b[1] - e.a[1], e.b[0] - e.a[0]) : 0
      const onSeg = (p: Pt, a: Pt, b: Pt) => {
        const v = sub(b, a)
        const l2 = v[0] * v[0] + v[1] * v[1]
        if (l2 === 0) return dist(p, a) <= tol
        const t = ((p[0] - a[0]) * v[0] + (p[1] - a[1]) * v[1]) / l2
        if (t < -1e-6 || t > 1 + 1e-6) return false
        return dist(p, [a[0] + v[0] * t, a[1] + v[1] * t]) <= tol
      }
      for (let i = 0; i < lines.length; i++) {
        for (let j = 0; j < lines.length; j++) {
          if (i === j) continue
          const A = lines[i]
          const B = lines[j]
          if (A.type !== 'LINE' || B.type !== 'LINE') continue
          if (dead.has(A.id) || dead.has(B.id)) continue
          // 같은 방향(반대 방향 포함)이고, 짧은 쪽이 긴 쪽에 완전히 포함되면 지운다
          const da = Math.abs(Math.sin(angOf(A) - angOf(B)))
          if (da > 1e-4) continue
          const la = dist(A.a, A.b)
          const lb = dist(B.a, B.b)
          if (lb > la) continue
          if (onSeg(B.a, A.a, A.b) && onSeg(B.b, A.a, A.b)) dead.add(B.id)
        }
      }
      if (dead.size === 0) {
        ctx.log('중첩된 선이 없다.')
        return
      }
      ctx.setEnts(ctx.ents().filter((e) => !dead.has(e.id)))
      ctx.log(`중첩된 선 ${dead.size}개를 지웠다.`)
    },
  },
  {
    name: 'ARCHREF',
    aliases: ['ARCH'],
    desc: '건축 표준 치수 보기',
    *run(ctx) {
      ctx.log('[이 프로젝트 도면 실측값]')
      ctx.log(`  클린룸 판넬 t${GMP.wall.panel} · 내화 t${GMP.wall.fire.join('/t')} · 외벽 t${GMP.wall.exterior.join('/t')} · 문짝 t${GMP.doorLeaf}`)
      ctx.log('  ※ 두께 상위 350/450 은 벽이 아니라 장비 레이어다. 레이어를 갈라서 볼 것')
      ctx.log('[일반 건축 참고값 - GMP 아님, 그대로 쓰지 말 것]')
      ctx.log(`  벽체 RC ${ARCH_REF.wall.rc} · 기둥 ${ARCH_REF.column.common.join('~')} · 슬라브 ${ARCH_REF.slab.normal} · 방문 ${ARCH_REF.door.room.w}×${ARCH_REF.door.room.h}`)
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
]

/** rad 는 각도 계산에서만 쓴다. 미사용 경고 방지용 참조. */
void rad
