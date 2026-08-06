import {
  dist,
  entSegments,
  lineIntersect,
  newId,
  sub,
  type Entity,
  type Pt,
} from './doc'
import type { Command } from './commands'

/**
 * 자르기·연장·모깎기 계열.
 *
 * 실무에서 가장 많이 쓰는 편집 명령인데 기하 계산이 필요해 뒤로 미뤄뒀던 것들이다.
 * 별칭은 오토데스크 공식 표를 그대로 따랐다(TR·EX·F·CHA·X·J·BR·DIV·ME·MA).
 * 손에 익은 사람이 같은 키를 눌러 같은 결과를 얻어야 한다.
 */

const byId = (ents: Entity[], ids: string[]) => {
  const s = new Set(ids)
  return ents.filter((e) => s.has(e.id))
}

/** 선분을 다른 엔티티들과의 교점으로 잘게 나눈 매개변수 목록 */
function cutParams(a: Pt, b: Pt, cutters: Entity[]): number[] {
  const ts: number[] = []
  const v = sub(b, a)
  const l2 = v[0] * v[0] + v[1] * v[1]
  if (l2 === 0) return ts
  for (const c of cutters) {
    for (const [p, q] of entSegments(c)) {
      const ip = lineIntersect(a, b, p, q)
      if (!ip) continue
      const t = ((ip[0] - a[0]) * v[0] + (ip[1] - a[1]) * v[1]) / l2
      if (t > 1e-9 && t < 1 - 1e-9) ts.push(t)
    }
  }
  return [...new Set(ts.map((t) => Math.round(t * 1e9) / 1e9))].sort((x, y) => x - y)
}

const at = (a: Pt, b: Pt, t: number): Pt => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]

export const EDIT_COMMANDS: Command[] = [
  {
    name: 'TRIM',
    aliases: ['TR'],
    desc: '자르기 (끌어서 훑으면 스친 것이 잘린다)',
    *run(ctx) {
      const cutIds = (yield { kind: 'select', msg: '절단 모서리 선택 (Enter 면 전체)' }).ids ?? []
      const useAll = cutIds.length === 0
      ctx.setSel([])
      let n = 0
      for (;;) {
        const r = yield {
          kind: 'point',
          msg: '자를 부분을 클릭하거나 끌어서 훑어라 (Enter 로 종료)',
          preview: { kind: 'trimpath' },
        }
        // 끌었으면 자취 위의 점들을 전부, 찍었으면 그 한 점만 처리한다
        const marks: Pt[] = r.path && r.path.length > 1 ? r.path : r.pt ? [r.pt] : []
        if (marks.length === 0) break

        for (const mk of marks) {
          const ents = ctx.ents()
          const cutters = useAll ? ents : ents.filter((e) => cutIds.includes(e.id))
          for (const e of ents) {
            if (e.type !== 'LINE' || cutIds.includes(e.id)) continue
            const ts = cutParams(e.a, e.b, cutters.filter((c) => c.id !== e.id))
            if (ts.length === 0) continue
            const v = sub(e.b, e.a)
            const l2 = v[0] * v[0] + v[1] * v[1]
            const tp = ((mk[0] - e.a[0]) * v[0] + (mk[1] - e.a[1]) * v[1]) / l2
            if (tp < 0 || tp > 1) continue
            const proj = at(e.a, e.b, tp)
            // 자취가 선 위를 스쳤는지. 너무 멀면 건드리지 않는다.
            if (dist(proj, mk) > Math.sqrt(l2) * 0.015 + 60) continue
            const bounds = [0, ...ts, 1]
            const i = bounds.findIndex(
              (t, k) => k < bounds.length - 1 && tp >= t && tp <= bounds[k + 1],
            )
            if (i < 0) continue
            const kept: Entity[] = []
            for (let k = 0; k < bounds.length - 1; k++) {
              if (k === i) continue
              kept.push({
                ...e,
                id: newId(),
                a: at(e.a, e.b, bounds[k]),
                b: at(e.a, e.b, bounds[k + 1]),
              })
            }
            ctx.setEnts([...ents.filter((x) => x.id !== e.id), ...kept])
            n++
            break
          }
        }
      }
      ctx.log(n > 0 ? `${n}곳을 잘랐다.` : '자른 것이 없다.')
    },
  },
  {
    name: 'EXTEND',
    aliases: ['EX'],
    desc: '연장 (경계까지)',
    *run(ctx) {
      const bIds = (yield { kind: 'select', msg: '경계 모서리 선택 (Enter 면 전체)' }).ids ?? []
      const bounds = bIds.length > 0 ? byId(ctx.ents(), bIds) : ctx.ents()
      ctx.setSel([])
      let n = 0
      for (;;) {
        const p = (yield { kind: 'point', msg: '연장할 선의 끝쪽을 클릭 (Enter 로 종료)' }).pt
        if (!p) break
        const ents = ctx.ents()
        let hit: Entity | null = null
        let nearEnd: 'a' | 'b' = 'b'
        let best = Infinity
        for (const e of ents) {
          if (e.type !== 'LINE') continue
          const da = dist(p, e.a)
          const db = dist(p, e.b)
          const d = Math.min(da, db)
          if (d < best) {
            best = d
            hit = e
            nearEnd = da < db ? 'a' : 'b'
          }
        }
        if (!hit || hit.type !== 'LINE') break
        // 그 끝에서 무한히 늘렸을 때 가장 가까운 경계와의 교점
        const from = nearEnd === 'a' ? hit.b : hit.a
        const to = nearEnd === 'a' ? hit.a : hit.b
        const dir = sub(to, from)
        const far: Pt = [from[0] + dir[0] * 1e4, from[1] + dir[1] * 1e4]
        let target: Pt | null = null
        let td = Infinity
        for (const c of bounds) {
          if (c.id === hit.id) continue
          for (const [q1, q2] of entSegments(c)) {
            const ip = lineIntersect(to, far, q1, q2)
            if (!ip) continue
            const d = dist(to, ip)
            if (d > 1e-6 && d < td) {
              td = d
              target = ip
            }
          }
        }
        if (!target) {
          ctx.log('그 방향에 경계가 없다.')
          continue
        }
        ctx.setEnts(
          ents.map((e) =>
            e.id === hit!.id
              ? nearEnd === 'a'
                ? { ...(e as typeof hit), a: target! }
                : { ...(e as typeof hit), b: target! }
              : e,
          ),
        )
        n++
      }
      ctx.log(`${n}개를 연장했다.`)
    },
  },
  {
    name: 'FILLET',
    aliases: ['F'],
    desc: '모깎기 (반지름 0 이면 모서리 맞춤)',
    *run(ctx) {
      const r = (yield { kind: 'num', msg: '모깎기 반지름', def: 0, numFrom: 'dist' }).num ?? 0
      const s1 = (yield { kind: 'select', msg: '첫 번째 선 선택' }).ids ?? []
      ctx.setSel([])
      const s2 = (yield { kind: 'select', msg: '두 번째 선 선택' }).ids ?? []
      const A = byId(ctx.ents(), s1).find((e) => e.type === 'LINE')
      const B = byId(ctx.ents(), s2).find((e) => e.type === 'LINE')
      if (!A || A.type !== 'LINE' || !B || B.type !== 'LINE') {
        ctx.log('직선 두 개를 골라야 한다.')
        return
      }
      const ip = lineIntersect(A.a, A.b, B.a, B.b, true)
      if (!ip) {
        ctx.log('두 선이 평행하다.')
        return
      }
      // 교점에서 먼 끝을 살리고 가까운 끝을 교점으로 당긴다
      const pull = (e: typeof A): typeof A =>
        dist(e.a, ip) < dist(e.b, ip) ? { ...e, a: ip } : { ...e, b: ip }
      let next = ctx.ents().map((e) => (e.id === A.id ? pull(A) : e.id === B.id ? pull(B) : e))
      if (r > 0) {
        // 반지름이 있으면 양쪽을 r 만큼 물리고 호를 넣는다
        const back = (e: typeof A): Pt => {
          const far = dist(e.a, ip) < dist(e.b, ip) ? e.b : e.a
          const d = sub(far, ip)
          const l = Math.hypot(d[0], d[1]) || 1
          return [ip[0] + (d[0] / l) * r, ip[1] + (d[1] / l) * r]
        }
        const pa = back(A)
        const pb = back(B)
        const trimTo = (e: typeof A, p: Pt): typeof A =>
          dist(e.a, ip) < dist(e.b, ip) ? { ...e, a: p } : { ...e, b: p }
        next = ctx.ents().map((e) => (e.id === A.id ? trimTo(A, pa) : e.id === B.id ? trimTo(B, pb) : e))
        next = [
          ...next,
          { id: newId(), type: 'LINE', layer: A.layer, a: pa, b: pb } as Entity,
        ]
        ctx.log(`모깎기 R${r} (호 대신 직선으로 물렸다)`)
      } else {
        ctx.log('모서리를 맞췄다.')
      }
      ctx.setEnts(next)
      ctx.setSel([])
    },
  },
  {
    name: 'EXPLODE',
    aliases: ['X'],
    desc: '폴리선을 낱개 선으로 분해',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '분해할 객체 선택' }).ids ?? []
      const picked = byId(ctx.ents(), ids)
      const targets = picked.filter((e) => e.type === 'PLINE')
      /*
       * ★왜 안 됐는지를 말해 준다.
       *   전에는 "분해할 폴리선이 없다" 한 줄이라, 아무것도 안 골랐을 때와
       *   고르긴 했는데 분해할 수 없는 것일 때가 구별이 안 됐다.
       *   그래서 명령이 고장 난 것처럼 보였다.
       */
      if (picked.length === 0) {
        ctx.log('아무것도 안 골랐다. 직사각형이면 **테두리 선 위**를 눌러야 잡힌다. 안쪽은 안 잡힌다.')
        return
      }
      if (targets.length === 0) {
        const kinds = [...new Set(picked.map((e) => e.type))].join(', ')
        ctx.log(`고른 것(${kinds})은 분해할 수 없다. 분해되는 건 폴리선이다. 직사각형·폴리선을 골라라.`)
        return
      }
      const made: Entity[] = []
      for (const e of targets) {
        for (const [a, b] of entSegments(e)) {
          made.push({ id: newId(), type: 'LINE', layer: e.layer, a, b })
        }
      }
      const dead = new Set(targets.map((e) => e.id))
      ctx.setEnts([...ctx.ents().filter((e) => !dead.has(e.id)), ...made])
      ctx.setSel([])
      ctx.log(`${targets.length}개를 선 ${made.length}개로 분해했다.`)
    },
  },
  {
    name: 'BREAK',
    aliases: ['BR'],
    desc: '두 점 사이 끊기',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '끊을 선 선택' }).ids ?? []
      const e = byId(ctx.ents(), ids).find((x) => x.type === 'LINE')
      if (!e || e.type !== 'LINE') return
      const p1 = (yield { kind: 'point', msg: '첫 번째 끊기점 지정' }).pt!
      const p2 = (yield { kind: 'point', msg: '두 번째 끊기점 지정', base: p1 }).pt!
      const v = sub(e.b, e.a)
      const l2 = v[0] * v[0] + v[1] * v[1]
      const par = (p: Pt) => ((p[0] - e.a[0]) * v[0] + (p[1] - e.a[1]) * v[1]) / l2
      const t = [par(p1), par(p2)].sort((x, y) => x - y)
      const made: Entity[] = []
      if (t[0] > 0.001) made.push({ ...e, id: newId(), b: at(e.a, e.b, t[0]) })
      if (t[1] < 0.999) made.push({ ...e, id: newId(), a: at(e.a, e.b, t[1]) })
      ctx.setEnts([...ctx.ents().filter((x) => x.id !== e.id), ...made])
      ctx.setSel([])
      ctx.log('끊었다.')
    },
  },
  {
    name: 'JOIN',
    aliases: ['J'],
    desc: '이어진 선들을 하나로 결합',
    *run(ctx) {
      // PJ 와 같은 동작이다. 공식 별칭이 J 라 둘 다 받는다.
      ctx.log('PJ 와 같다. 끝점이 맞닿은 선들을 폴리선으로 묶는다.')
      const ids = (yield { kind: 'select', msg: '결합할 선 선택' }).ids ?? []
      const lines = byId(ctx.ents(), ids).filter((e) => e.type === 'LINE') as Extract<
        Entity,
        { type: 'LINE' }
      >[]
      if (lines.length < 2) return
      const tol = 1
      const chain: Pt[] = [lines[0].a, lines[0].b]
      const used = new Set([lines[0].id])
      let grew = true
      while (grew) {
        grew = false
        for (const s of lines) {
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
      ctx.setEnts([
        ...ctx.ents().filter((e) => !used.has(e.id)),
        { id: newId(), type: 'PLINE', layer: lines[0].layer, pts: chain, closed },
      ])
      ctx.log(`${used.size}개를 묶었다.`)
    },
  },
  {
    name: 'MATCHPROP',
    aliases: ['MA'],
    desc: '특성 일치 (레이어·색)',
    *run(ctx) {
      const src = (yield { kind: 'select', msg: '원본 객체 선택' }).ids ?? []
      const s0 = byId(ctx.ents(), src)[0]
      if (!s0) return
      ctx.setSel([])
      const dst = (yield { kind: 'select', msg: '특성을 받을 객체 선택' }).ids ?? []
      const set = new Set(dst)
      ctx.setEnts(
        ctx.ents().map((e) =>
          set.has(e.id) && e.id !== s0.id ? { ...e, layer: s0.layer, color: s0.color } : e,
        ),
      )
      ctx.log(`${set.size}개에 레이어 ${s0.layer} 를 적용했다.`)
    },
  },
  {
    name: 'DIVIDE',
    aliases: ['DIV'],
    desc: '선을 n 등분해 점 찍기',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '등분할 선 선택' }).ids ?? []
      const e = byId(ctx.ents(), ids).find((x) => x.type === 'LINE')
      if (!e || e.type !== 'LINE') return
      const n = (yield { kind: 'num', msg: '세그먼트 수', def: 4 }).num!
      if (!(n >= 2)) return
      const made: Entity[] = []
      for (let i = 1; i < n; i++) {
        const p = at(e.a, e.b, i / n)
        made.push({ id: newId(), type: 'CIRCLE', layer: e.layer, c: p, r: 30 })
      }
      ctx.setEnts([...ctx.ents(), ...made])
      ctx.log(`${n}등분 · 점 ${made.length}개`)
    },
  },
  {
    name: 'MEASURE',
    aliases: ['ME'],
    desc: '일정 간격으로 점 찍기',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '측정할 선 선택' }).ids ?? []
      const e = byId(ctx.ents(), ids).find((x) => x.type === 'LINE')
      if (!e || e.type !== 'LINE') return
      const step = (yield { kind: 'num', msg: '간격', def: 1000, numFrom: 'dist' }).num!
      if (!(step > 0)) return
      const total = dist(e.a, e.b)
      const made: Entity[] = []
      for (let d = step; d < total; d += step) {
        made.push({ id: newId(), type: 'CIRCLE', layer: e.layer, c: at(e.a, e.b, d / total), r: 30 })
      }
      ctx.setEnts([...ctx.ents(), ...made])
      ctx.log(`간격 ${step} · 점 ${made.length}개`)
    },
  },
  {
    name: 'PURGE',
    aliases: ['PU'],
    desc: '길이 0 인 선과 빈 문자 제거',
    *run(ctx) {
      const dead = ctx.ents().filter(
        (e) =>
          (e.type === 'LINE' && dist(e.a, e.b) < 1e-6) ||
          (e.type === 'TEXT' && e.s.trim() === '') ||
          (e.type === 'CIRCLE' && e.r <= 0),
      )
      if (dead.length === 0) {
        ctx.log('제거할 항목이 없다.')
        return
      }
      const s = new Set(dead.map((e) => e.id))
      ctx.setEnts(ctx.ents().filter((e) => !s.has(e.id)))
      ctx.log(`${dead.length}개를 제거했다.`)
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
]
