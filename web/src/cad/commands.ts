import {
  bboxOfEnt,
  deg,
  dist,
  entSegments,
  hitEnt,
  moveEnt,
  mirrorEnt,
  newId,
  offsetEnt,
  rotateEnt,
  scaleEnt,
  sub,
  type Entity,
  type Pt,
} from './doc'
import { ARCH_COMMANDS } from './commandsArch'
import { EDIT_COMMANDS } from './commandsEdit'
import { QUERY_COMMANDS } from './commandsQuery'

/**
 * 명령 엔진.
 *
 * AutoCAD 의 명령은 "명령 → 프롬프트 → 입력 → 프롬프트 → ..." 로 이어지는 대화다.
 * 그 흐름을 제너레이터로 적었다. yield 로 무엇을 묻고, 받은 값으로 다음을 묻는다.
 * 콜백 중첩이나 상태 플래그로 짜면 명령이 늘 때마다 무너진다.
 */
/**
 * 작도 중 화면에 무엇을 그려 보여줄지.
 * 이게 없으면 점을 찍을 때까지 아무것도 안 보여서 CAD 를 쓰는 느낌이 안 난다.
 */
export interface Preview {
  kind: 'line' | 'rect' | 'circle' | 'arc' | 'poly' | 'ghost' | 'trimpath' | 'mirror'
  /** 지금까지 확정된 점들 */
  pts?: Pt[]
  /** 따라다닐 객체 (이동·복사) */
  ids?: string[]
}

export type Req =
  | { kind: 'point'; msg: string; base?: Pt; preview?: Preview }
  | { kind: 'select'; msg: string }
  | {
      kind: 'num'
      msg: string
      base?: Pt
      def?: number
      preview?: Preview
      /**
       * 클릭으로도 값을 줄 수 있게 한다.
       *   dist  기준점에서 클릭한 점까지 거리 (원 반지름, 간격)
       *   angle 기준점에서 클릭한 점까지 각도 (회전)
       * 숫자를 꼭 타이핑해야 하면 CAD 가 아니다.
       */
      numFrom?: 'dist' | 'angle' | 'factor'
    }
  | { kind: 'text'; msg: string; def?: string }
  | { kind: 'keyword'; msg: string; opts: { key: string; label: string }[] }

export interface Res {
  pt?: Pt
  /** 끌고 지나간 자취. TRIM 처럼 훑어서 지우는 명령에 쓴다. */
  path?: Pt[]
  ids?: string[]
  num?: number
  str?: string
  key?: string
}

export interface Ctx {
  ents: () => Entity[]
  /** 되돌리기 한 단계로 기록하며 바꾼다 */
  setEnts: (next: Entity[]) => void
  sel: () => string[]
  setSel: (ids: string[]) => void
  log: (s: string) => void
  /** 현재 작업 레이어 */
  layer: string
  /** 대화상자 등 UI 동작 */
  ui: (action: 'options' | 'dimstyle' | 'layer' | 'zoomExtents' | 'pan' | 'undo' | 'redo') => void
}

export type CmdGen = Generator<Req, void, Res>

export interface Command {
  name: string
  aliases: string[]
  desc: string
  run: (ctx: Ctx) => CmdGen
}

const byId = (ents: Entity[], ids: string[]) => {
  const s = new Set(ids)
  return ents.filter((e) => s.has(e.id))
}

const replace = (ents: Entity[], ids: string[], f: (e: Entity) => Entity) => {
  const s = new Set(ids)
  return ents.map((e) => (s.has(e.id) ? f(e) : e))
}

const BASE_COMMANDS: Command[] = [
  // ── 그리기 ───────────────────────────────────────────
  {
    name: 'LINE',
    aliases: ['L'],
    desc: '선 그리기',
    *run(ctx) {
      let prev = (yield { kind: 'point', msg: '첫 번째 점 지정' }).pt!
      const first = prev
      let n = 0
      for (;;) {
        const r = yield {
          kind: 'point',
          msg: '다음 점 지정 [닫기(C)/명령취소(U)]',
          base: prev,
          preview: { kind: 'line' },
        }
        if (r.key === 'C') {
          ctx.setEnts([
            ...ctx.ents(),
            { id: newId(), type: 'LINE', layer: ctx.layer, a: prev, b: first },
          ])
          break
        }
        if (!r.pt) break
        ctx.setEnts([
          ...ctx.ents(),
          { id: newId(), type: 'LINE', layer: ctx.layer, a: prev, b: r.pt },
        ])
        prev = r.pt
        n++
      }
      ctx.log(`선 ${n}개를 그렸다.`)
    },
  },
  {
    name: 'PLINE',
    aliases: ['PL'],
    desc: '폴리선 그리기',
    *run(ctx) {
      const pts: Pt[] = [(yield { kind: 'point', msg: '시작점 지정' }).pt!]
      let closed = false
      for (;;) {
        const r = yield {
          kind: 'point',
          msg: '다음 점 지정 [닫기(C)]',
          base: pts[pts.length - 1],
          preview: { kind: 'poly', pts: [...pts] },
        }
        if (r.key === 'C') {
          closed = true
          break
        }
        if (!r.pt) break
        pts.push(r.pt)
      }
      if (pts.length < 2) return
      ctx.setEnts([...ctx.ents(), { id: newId(), type: 'PLINE', layer: ctx.layer, pts, closed }])
      ctx.log(`폴리선 (정점 ${pts.length}개${closed ? ', 닫힘' : ''})`)
    },
  },
  {
    name: 'RECTANG',
    aliases: ['REC'],
    desc: '직사각형',
    *run(ctx) {
      const a = (yield { kind: 'point', msg: '첫 번째 구석 지정' }).pt!
      const b = (yield {
        kind: 'point',
        msg: '반대 구석 지정',
        base: a,
        preview: { kind: 'rect', pts: [a] },
      }).pt!
      ctx.setEnts([
        ...ctx.ents(),
        {
          id: newId(),
          type: 'PLINE',
          layer: ctx.layer,
          closed: true,
          pts: [a, [b[0], a[1]], b, [a[0], b[1]]],
        },
      ])
      ctx.log(`직사각형 ${Math.abs(b[0] - a[0]).toFixed(0)} × ${Math.abs(b[1] - a[1]).toFixed(0)}`)
    },
  },
  {
    name: 'CIRCLE',
    aliases: ['C'],
    desc: '원',
    *run(ctx) {
      const c = (yield { kind: 'point', msg: '중심점 지정' }).pt!
      const r = (yield {
        kind: 'num',
        msg: '반지름 지정',
        base: c,
        preview: { kind: 'circle', pts: [c] },
        numFrom: 'dist',
      }).num!
      if (!(r > 0)) return
      ctx.setEnts([...ctx.ents(), { id: newId(), type: 'CIRCLE', layer: ctx.layer, c, r }])
      ctx.log(`원 R${r.toFixed(0)}`)
    },
  },
  {
    name: 'ARC',
    aliases: ['A'],
    desc: '호 (중심-시작-끝)',
    *run(ctx) {
      const c = (yield { kind: 'point', msg: '중심점 지정' }).pt!
      const s = (yield {
        kind: 'point',
        msg: '시작점 지정',
        base: c,
        preview: { kind: 'circle', pts: [c] },
      }).pt!
      const e = (yield {
        kind: 'point',
        msg: '끝점 지정',
        base: c,
        preview: { kind: 'arc', pts: [c, s] },
      }).pt!
      const r = dist(c, s)
      ctx.setEnts([
        ...ctx.ents(),
        {
          id: newId(),
          type: 'ARC',
          layer: ctx.layer,
          c,
          r,
          a0: deg(Math.atan2(s[1] - c[1], s[0] - c[0])),
          a1: deg(Math.atan2(e[1] - c[1], e[0] - c[0])),
        },
      ])
      ctx.log(`호 R${r.toFixed(0)}`)
    },
  },
  {
    name: 'TEXT',
    aliases: ['DT'], // 공식 표에서 T 는 MTEXT 다. 잘못 익히지 않게 뺐다
    desc: '단일 행 문자',
    *run(ctx) {
      const p = (yield { kind: 'point', msg: '문자 시작점 지정' }).pt!
      const h = (yield { kind: 'num', msg: '높이 지정', def: 300, base: p, numFrom: 'dist' }).num!
      const s = (yield { kind: 'text', msg: '문자 입력' }).str ?? ''
      if (!s) return
      ctx.setEnts([
        ...ctx.ents(),
        { id: newId(), type: 'TEXT', layer: ctx.layer, p, h, s, rot: 0, align: 'left' },
      ])
      ctx.log(`문자 "${s}"`)
    },
  },

  // ── 편집 ────────────────────────────────────────────
  {
    name: 'ERASE',
    aliases: ['E'],
    desc: '지우기',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '객체 선택' }).ids ?? []
      if (ids.length === 0) return
      const s = new Set(ids)
      ctx.setEnts(ctx.ents().filter((e) => !s.has(e.id)))
      ctx.setSel([])
      ctx.log(`${ids.length}개를 지웠다.`)
    },
  },
  {
    name: 'MOVE',
    aliases: ['M'],
    desc: '이동',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '객체 선택' }).ids ?? []
      if (ids.length === 0) return
      const base = (yield { kind: 'point', msg: '기준점 지정' }).pt!
      const to = (yield {
        kind: 'point',
        msg: '두 번째 점 지정',
        base,
        preview: { kind: 'ghost', pts: [base], ids },
      }).pt!
      const d = sub(to, base)
      ctx.setEnts(replace(ctx.ents(), ids, (e) => moveEnt(e, d)))
      ctx.log(`${ids.length}개 이동 (${d[0].toFixed(0)}, ${d[1].toFixed(0)})`)
    },
  },
  {
    name: 'COPY',
    aliases: ['CO', 'CP'],
    desc: '복사',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '객체 선택' }).ids ?? []
      if (ids.length === 0) return
      const base = (yield { kind: 'point', msg: '기준점 지정' }).pt!
      let n = 0
      for (;;) {
        const r = yield {
          kind: 'point',
          msg: '두 번째 점 지정 (Enter 로 종료)',
          base,
          preview: { kind: 'ghost', pts: [base], ids },
        }
        if (!r.pt) break
        const d = sub(r.pt, base)
        const copies = byId(ctx.ents(), ids).map((e) => ({ ...moveEnt(e, d), id: newId() }))
        ctx.setEnts([...ctx.ents(), ...copies])
        n++
      }
      ctx.log(`${ids.length}개를 ${n}번 복사했다.`)
    },
  },
  {
    name: 'ROTATE',
    aliases: ['RO'],
    desc: '회전',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '객체 선택' }).ids ?? []
      if (ids.length === 0) return
      const base = (yield { kind: 'point', msg: '기준점 지정' }).pt!
      const a = (yield {
        kind: 'num',
        msg: '회전 각도 지정',
        base,
        numFrom: 'angle',
        preview: { kind: 'ghost', pts: [base], ids },
      }).num!
      ctx.setEnts(replace(ctx.ents(), ids, (e) => rotateEnt(e, base, a)))
      ctx.log(`${ids.length}개를 ${a.toFixed(1)}도 회전`)
    },
  },
  {
    name: 'MIRROR',
    aliases: ['MI'],
    desc: '대칭',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '객체 선택' }).ids ?? []
      if (ids.length === 0) return
      const p1 = (yield { kind: 'point', msg: '대칭선의 첫 번째 점 지정' }).pt!
      const p2 = (yield {
        kind: 'point',
        msg: '대칭선의 두 번째 점 지정',
        base: p1,
        preview: { kind: 'mirror', pts: [p1], ids },
      }).pt!
      const r = yield {
        kind: 'keyword',
        msg: '원본 객체를 지울까',
        opts: [
          { key: 'N', label: '아니오' },
          { key: 'Y', label: '예' },
        ],
      }
      const src = byId(ctx.ents(), ids)
      const made = src.map((e) => ({ ...mirrorEnt(e, p1, p2), id: newId() }))
      const keep = r.key === 'Y' ? ctx.ents().filter((e) => !ids.includes(e.id)) : ctx.ents()
      ctx.setEnts([...keep, ...made])
      ctx.log(`${ids.length}개 대칭 복사`)
    },
  },
  {
    name: 'SCALE',
    aliases: ['SC'],
    desc: '축척',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '객체 선택' }).ids ?? []
      if (ids.length === 0) return
      const base = (yield { kind: 'point', msg: '기준점 지정' }).pt!
      const k = (yield {
        kind: 'num',
        msg: '축척 비율 지정',
        def: 1,
        base,
        numFrom: 'factor',
        preview: { kind: 'ghost', pts: [base], ids },
      }).num!
      if (!(k > 0)) return
      ctx.setEnts(replace(ctx.ents(), ids, (e) => scaleEnt(e, base, k)))
      ctx.log(`${ids.length}개를 ${k}배`)
    },
  },
  {
    name: 'OFFSET',
    aliases: ['O'],
    desc: '간격 띄우기',
    *run(ctx) {
      const d = (yield { kind: 'num', msg: '간격 거리 지정', def: 100, numFrom: 'dist' }).num!
      if (!(d > 0)) return
      let n = 0
      for (;;) {
        const s = yield { kind: 'select', msg: '간격을 띄울 객체 선택 (Enter 로 종료)' }
        const id = s.ids?.[0]
        if (!id) break
        const src = ctx.ents().find((e) => e.id === id)
        if (!src) break
        const side = (yield { kind: 'point', msg: '간격을 띄울 방향 지정' }).pt
        if (!side) break
        const made = offsetEnt(src, d, side)
        if (made) {
          ctx.setEnts([...ctx.ents(), made])
          n++
        } else {
          ctx.log('이 객체는 간격 띄우기를 지원하지 않는다.')
        }
        ctx.setSel([])
      }
      ctx.log(`${n}개를 띄웠다.`)
    },
  },

  // ── 조회 ────────────────────────────────────────────
  {
    name: 'DIST',
    aliases: ['DI'],
    desc: '거리 재기',
    *run(ctx) {
      const a = (yield { kind: 'point', msg: '첫 번째 점 지정' }).pt!
      const b = (yield { kind: 'point', msg: '두 번째 점 지정', base: a }).pt!
      const d = dist(a, b)
      const ang = deg(Math.atan2(b[1] - a[1], b[0] - a[0]))
      ctx.log(
        `거리 = ${d.toFixed(1)},  X증분 = ${(b[0] - a[0]).toFixed(1)},  Y증분 = ${(b[1] - a[1]).toFixed(1)},  XY평면상의 각도 = ${ang.toFixed(1)}`,
      )
    },
  },
  {
    name: 'AREA',
    aliases: ['AA'],
    desc: '면적 재기',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '면적을 구할 객체 선택' }).ids ?? []
      let total = 0
      for (const e of byId(ctx.ents(), ids)) {
        if (e.type === 'PLINE') {
          let s = 0
          const p = e.pts
          for (let i = 0; i < p.length; i++) {
            const q = p[(i + 1) % p.length]
            s += p[i][0] * q[1] - q[0] * p[i][1]
          }
          const a = Math.abs(s) / 2
          total += a
          ctx.log(`  면적 = ${(a / 1e6).toFixed(3)} m²  (${(a / 3305785).toFixed(2)} 평)`)
        } else if (e.type === 'CIRCLE') {
          const a = Math.PI * e.r * e.r
          total += a
          ctx.log(`  원 면적 = ${(a / 1e6).toFixed(3)} m²`)
        }
      }
      if (ids.length > 1) ctx.log(`합계 = ${(total / 1e6).toFixed(3)} m²`)
    },
  },
  {
    name: 'LIST',
    aliases: ['LI'],
    desc: '객체 정보',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '객체 선택' }).ids ?? []
      for (const e of byId(ctx.ents(), ids)) {
        const bb = bboxOfEnt(e)
        ctx.log(
          `  ${e.type}  레이어: ${e.layer}  범위 (${bb.min[0].toFixed(0)}, ${bb.min[1].toFixed(0)}) ~ (${bb.max[0].toFixed(0)}, ${bb.max[1].toFixed(0)})`,
        )
        if (e.type === 'LINE') ctx.log(`    길이 = ${dist(e.a, e.b).toFixed(1)}`)
        if (e.type === 'PLINE') {
          const l = entSegments(e).reduce((s, [a, b]) => s + dist(a, b), 0)
          ctx.log(`    정점 ${e.pts.length}개, 전체 길이 = ${l.toFixed(1)}`)
        }
        if (e.type === 'CIRCLE' || e.type === 'ARC') ctx.log(`    반지름 = ${e.r.toFixed(1)}`)
        if (e.type === 'TEXT') ctx.log(`    "${e.s}"  높이 ${e.h}`)
      }
    },
  },
  {
    name: 'SELECTSIMILAR',
    aliases: ['SR'],
    desc: '같은 레이어·종류 모두 선택',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '기준 객체 선택' }).ids ?? []
      const seeds = byId(ctx.ents(), ids)
      if (seeds.length === 0) return
      const keys = new Set(seeds.map((e) => `${e.layer}|${e.type}`))
      const hit = ctx.ents().filter((e) => keys.has(`${e.layer}|${e.type}`))
      ctx.setSel(hit.map((e) => e.id))
      ctx.log(`${hit.length}개를 선택했다.`)
    },
  },

  // ── 화면·설정 ────────────────────────────────────────
  {
    name: 'ZOOM',
    aliases: ['Z', 'ZE'],
    desc: '확대 (E = 전체)',
    *run(ctx) {
      ctx.ui('zoomExtents')
      ctx.log('모형 범위에 맞췄다.')
      yield { kind: 'keyword', msg: '', opts: [] } as Req
    },
  },
  {
    name: 'PAN',
    aliases: ['P'],
    desc: '화면 이동',
    *run(ctx) {
      ctx.ui('pan')
      ctx.log('휠 드래그로도 된다.')
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
  {
    name: 'DSETTINGS',
    aliases: ['DS', 'OS', 'OSNAP'],
    desc: '제도 설정 (스냅·그리드·객체스냅)',
    *run(ctx) {
      // 공식 표에서 DS 는 DSETTINGS 다. 리습 모음의 DS(길이 측정)와 충돌해서
      // 우리 길이 측정은 QDS 로 옮겼다. 공식 별칭이 이긴다.
      ctx.ui('options')
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
  {
    name: 'OPTIONS',
    aliases: ['OP'],
    desc: '옵션 대화상자',
    *run(ctx) {
      ctx.ui('options')
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
  {
    name: 'DIMSTYLE',
    aliases: ['D', 'DDIM'],
    desc: '치수 스타일 관리',
    *run(ctx) {
      ctx.ui('dimstyle')
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
  {
    name: 'LAYER',
    aliases: ['LA'],
    desc: '레이어 목록',
    *run(ctx) {
      ctx.ui('layer')
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
  {
    name: 'UNDO',
    aliases: ['U'],
    desc: '되돌리기',
    *run(ctx) {
      ctx.ui('undo')
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
  {
    name: 'REDO',
    aliases: ['RE-DO'],
    desc: '다시 실행',
    *run(ctx) {
      ctx.ui('redo')
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
]

/** 기본 명령 + 실무 리습에서 옮겨온 건축 명령 */
export const COMMANDS: Command[] = [
  ...BASE_COMMANDS,
  ...EDIT_COMMANDS,
  ...QUERY_COMMANDS,
  ...ARCH_COMMANDS,
]

/**
 * 입력한 문자열로 명령을 찾는다. 별칭이 먼저다.
 *
 * ★뒤에 붙은 인수는 떼고 찾는다.
 *   CAD 는 "ZOOM E" 처럼 명령과 옵션을 한 줄에 쳐도 받는다. 스크립트도 그렇게 쓴다.
 *   통째로 찾으면 "알 수 없는 명령" 이 되고, 리본에서 그 문구로 부르면 버튼이 죽는다.
 *   남은 인수는 args 로 돌려주어 실행하는 쪽이 첫 프롬프트에 밀어 넣게 한다.
 */
export function resolveCommand(input: string): Command | null {
  return resolveWithArgs(input).cmd
}

export function resolveWithArgs(input: string): { cmd: Command | null; args: string[] } {
  const raw = input.trim()
  if (!raw) return { cmd: null, args: [] }
  const parts = raw.split(/\s+/)
  // 긴 것부터 맞춰 본다. "ZOOM E" 라는 이름의 명령이 생겨도 그쪽이 이긴다.
  for (let n = parts.length; n >= 1; n--) {
    const t = parts.slice(0, n).join(' ').toUpperCase()
    const cmd =
      COMMANDS.find((c) => c.aliases.includes(t)) ?? COMMANDS.find((c) => c.name === t) ?? null
    if (cmd) return { cmd, args: parts.slice(n) }
  }
  return { cmd: null, args: [] }
}

/**
 * 입력 중인 문자열로 후보를 찾는다.
 * 공식 팁 3 "명령행": 앞·중간·끝 어디에 있든 그 문자열을 포함하는 명령이 전부 뜬다.
 * 별칭이 정확히 맞는 것을 맨 위로 올린다.
 */
export function suggestCommands(input: string, limit = 8): Command[] {
  const t = input.trim().toUpperCase()
  if (!t) return []
  const score = (c: Command) => {
    if (c.aliases.includes(t)) return 0
    if (c.aliases.some((a) => a.startsWith(t))) return 1
    if (c.name === t) return 2
    if (c.name.startsWith(t)) return 3
    if (c.name.includes(t)) return 4
    if (c.aliases.some((a) => a.includes(t))) return 5
    if (c.desc.includes(input.trim())) return 6
    return 99
  }
  return COMMANDS.map((c) => ({ c, s: score(c) }))
    .filter((x) => x.s < 99)
    .sort((a, b) => a.s - b.s || a.c.name.localeCompare(b.c.name))
    .slice(0, limit)
    .map((x) => x.c)
}

/** 프롬프트에 적힌 [닫기(C)/명령취소(U)] 를 눌러서 고를 수 있게 잘라낸다. 공식 팁 10. */
export function parseOptions(msg: string): { key: string; label: string }[] {
  const m = msg.match(/\[([^\]]+)\]/)
  if (!m) return []
  return m[1]
    .split('/')
    .map((part) => {
      const k = part.match(/\(([A-Za-z])\)/)
      return k ? { key: k[1].toUpperCase(), label: part.replace(/\([A-Za-z]\)/, '').trim() } : null
    })
    .filter((x): x is { key: string; label: string } => !!x)
}

/** 커서 아래에서 하나 고르기. 작은 것이 위로 오도록 정렬한다. */
export function pickAt(ents: Entity[], p: Pt, tol: number): Entity | null {
  return pickAllAt(ents, p, tol)[0] ?? null
}

/** 커서 아래 객체를 전부, 작은 것부터. 선택 순환(공식 팁 6)에 쓴다. */
export function pickAllAt(ents: Entity[], p: Pt, tol: number): Entity[] {
  const hits = ents.filter((e) => hitEnt(e, p, tol))
  if (hits.length === 0) return []
  hits.sort((a, b) => {
    const ba = bboxOfEnt(a)
    const bb = bboxOfEnt(b)
    const sa = (ba.max[0] - ba.min[0]) * (ba.max[1] - ba.min[1])
    const sb = (bb.max[0] - bb.min[0]) * (bb.max[1] - bb.min[1])
    return sa - sb
  })
  return hits
}
