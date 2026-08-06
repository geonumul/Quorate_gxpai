import { bboxOfEnt, dist, entSegments, type Entity } from './doc'
import { ALL_LAYERS } from './layers'
import type { Command } from './commands'

/**
 * 조회·선택 계열.
 * 오토데스크 공식 팁 자료에서 가져온 기능들이다.
 *   팁 21 신속 선택(QSELECT) · 팁 35 개수(COUNT) · 팁 20 도면층 필터
 */

const TYPES: { key: string; label: string }[] = [
  { key: 'LINE', label: '선' },
  { key: 'PLINE', label: '폴리선' },
  { key: 'CIRCLE', label: '원' },
  { key: 'ARC', label: '호' },
  { key: 'TEXT', label: '문자' },
]

function lengthOf(e: Entity): number {
  if (e.type === 'CIRCLE') return 2 * Math.PI * e.r
  return entSegments(e).reduce((s, [a, b]) => s + dist(a, b), 0)
}

export const QUERY_COMMANDS: Command[] = [
  {
    name: 'QSELECT',
    aliases: ['QS'],
    desc: '신속 선택 (조건으로 골라내기)',
    *run(ctx) {
      // 공식 QSELECT 는 대화상자지만, 명령행에서 조건을 순서대로 묻는 편이
      // 지금 구조에 맞고 키보드만으로 끝난다.
      const kind = (yield {
        kind: 'keyword',
        msg: '무엇으로 고를까 [종류(T)/레이어(L)/문자내용(S)]',
        opts: [
          { key: 'T', label: '객체 종류' },
          { key: 'L', label: '레이어' },
          { key: 'S', label: '문자 내용' },
        ],
      }).key
      const ents = ctx.ents()
      let hit: Entity[] = []

      if (kind === 'L') {
        const used = [...new Set(ents.map((e) => e.layer))].sort()
        used.forEach((l, i) => ctx.log(`  ${i + 1}. ${l}  (${ents.filter((e) => e.layer === l).length}개)`))
        const n = (yield { kind: 'num', msg: '번호 입력', def: 1 }).num!
        const target = used[n - 1]
        if (!target) return
        hit = ents.filter((e) => e.layer === target)
        ctx.log(`레이어 ${target}`)
      } else if (kind === 'S') {
        const s = (yield { kind: 'text', msg: '포함할 문자열' }).str ?? ''
        if (!s) return
        hit = ents.filter((e) => e.type === 'TEXT' && e.s.includes(s))
        ctx.log(`"${s}" 를 포함하는 문자`)
      } else {
        TYPES.forEach((t, i) => {
          const c = ents.filter((e) => e.type === t.key).length
          ctx.log(`  ${i + 1}. ${t.label} (${t.key})  ${c}개`)
        })
        const n = (yield { kind: 'num', msg: '번호 입력', def: 1 }).num!
        const t = TYPES[n - 1]
        if (!t) return
        hit = ents.filter((e) => e.type === t.key)
        ctx.log(`${t.label}`)
      }

      ctx.setSel(hit.map((e) => e.id))
      ctx.log(`${hit.length}개를 선택했다.`)
    },
  },
  {
    name: 'COUNT',
    aliases: ['CNT'],
    desc: '개수 세기 (레이어·종류별)',
    *run(ctx) {
      const ents = ctx.ents()
      const byLayer = new Map<string, number>()
      const byType = new Map<string, number>()
      const lenByLayer = new Map<string, number>()
      for (const e of ents) {
        byLayer.set(e.layer, (byLayer.get(e.layer) ?? 0) + 1)
        byType.set(e.type, (byType.get(e.type) ?? 0) + 1)
        lenByLayer.set(e.layer, (lenByLayer.get(e.layer) ?? 0) + lengthOf(e))
      }
      ctx.log(`전체 ${ents.length}개`)
      ctx.log('[레이어별]')
      ;[...byLayer.entries()]
        .sort((a, b) => b[1] - a[1])
        .forEach(([l, n]) => {
          const len = lenByLayer.get(l) ?? 0
          ctx.log(`  ${l.padEnd(16)} ${String(n).padStart(5)}개   길이 ${(len / 1000).toFixed(1)} m`)
        })
      ctx.log('[종류별]')
      ;[...byType.entries()]
        .sort((a, b) => b[1] - a[1])
        .forEach(([t, n]) => ctx.log(`  ${t.padEnd(16)} ${String(n).padStart(5)}개`))
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
  {
    name: 'LAYERSTATE',
    aliases: ['LAS', 'LF'],
    desc: '레이어별 객체 수와 정의 보기',
    *run(ctx) {
      const ents = ctx.ents()
      const used = new Map<string, number>()
      for (const e of ents) used.set(e.layer, (used.get(e.layer) ?? 0) + 1)
      ctx.log('[도면에 실제로 쓰인 레이어]')
      ;[...used.entries()]
        .sort((a, b) => b[1] - a[1])
        .forEach(([l, n]) => {
          const def = ALL_LAYERS.find((x) => x.name === l)
          ctx.log(`  ${l.padEnd(16)} ${String(n).padStart(5)}개  ${def ? `색 ${def.color}  ${def.desc}` : '(정의 없음)'}`)
        })
      const unused = ALL_LAYERS.filter((l) => !used.has(l.name))
      if (unused.length > 0) {
        ctx.log(`[정의만 있고 안 쓰인 레이어 ${unused.length}개]`)
        unused.forEach((l) => ctx.log(`  ${l.name.padEnd(16)} ${l.desc}`))
      }
      return
      // eslint-disable-next-line no-unreachable
      yield { kind: 'text', msg: '' }
    },
  },
  {
    name: 'BOUNDINGBOX',
    aliases: ['BB'],
    desc: '선택 객체의 전체 범위',
    *run(ctx) {
      const ids = (yield { kind: 'select', msg: '객체 선택' }).ids ?? []
      const s = new Set(ids)
      const list = ctx.ents().filter((e) => s.has(e.id))
      if (list.length === 0) return
      let minX = Infinity
      let minY = Infinity
      let maxX = -Infinity
      let maxY = -Infinity
      for (const e of list) {
        const b = bboxOfEnt(e)
        minX = Math.min(minX, b.min[0])
        minY = Math.min(minY, b.min[1])
        maxX = Math.max(maxX, b.max[0])
        maxY = Math.max(maxY, b.max[1])
      }
      ctx.log(
        `범위 (${minX.toFixed(0)}, ${minY.toFixed(0)}) ~ (${maxX.toFixed(0)}, ${maxY.toFixed(0)})  크기 ${(maxX - minX).toFixed(0)} × ${(maxY - minY).toFixed(0)}`,
      )
    },
  },
]
