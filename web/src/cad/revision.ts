import type { Room } from '../data/demoPlan'
import { ROOM_PROPS } from './theme'

/**
 * 개정 대조.
 *
 * AutoCAD Architecture 9장(도면 비교)과 7장(리노베이션)을 합쳐서 옮겼다.
 * 두 기능은 같은 데이터 모델의 두 얼굴이다.
 *   리노베이션 = 상태를 사람이 부여하고 도면에 영속 저장
 *   도면 비교  = 상태를 기계가 산출하고 세션이 끝나면 버림
 *
 * ACA 인용(724쪽): "비교를 통해 수집한 데이터는 저장되지 않습니다.
 *                   도면 비교를 종료하면 비교 결과가 삭제됩니다."
 * 우리는 반대로 간다. **검수는 이력이 자산이다.** 산출한 상태를 남긴다.
 *
 * ★따라하지 않은 것: ACA 는 DWG 객체 핸들로 짝을 짓는다(737쪽).
 *   그건 파일이 같은 계보(다른 이름으로 저장)일 때만 성립한다.
 *   우리 개정 도면은 하청이 다시 그려오는 경우가 흔해 계보가 끊긴다.
 *   그래서 **실번호(의미) → 기하(중심·면적)** 순으로 짝을 짓고 신뢰도를 같이 낸다.
 */

/** ACA 도면비교의 3종에 "변경 없음"을 더한 것. */
export type ChangeKind = 'unchanged' | 'modified' | 'added' | 'removed'

export const CHANGE_LABEL: Record<ChangeKind, string> = {
  unchanged: '변경 없음',
  modified: '수정됨',
  added: '신설',
  removed: '삭제',
}

/**
 * 색 두 축 인코딩. ACA 733쪽의 설계를 그대로 가져왔다.
 *   "아이콘 왼쪽 위 구석의 색상은 열람하지 않은 객체에 사용되고
 *    오른쪽 아래의 색상은 열람한 객체에 사용됩니다."
 * 색상 = 변경 유형, 명도 = 검토 완료 여부.
 * 화면만 보고 "아직 안 본 게 얼마나 남았나"를 알 수 있다.
 */
export const CHANGE_COLOR: Record<ChangeKind, { pending: string; seen: string; fill: string }> = {
  unchanged: { pending: '#adadad', seen: '#adadad', fill: '#f2f4f6' },
  modified: { pending: '#e8b400', seen: '#7f7f3a', fill: '#fdf3e0' },
  added: { pending: '#17a34a', seen: '#3a7f3a', fill: '#e6f6ec' },
  removed: { pending: '#e5484d', seen: '#7f3a3a', fill: '#fdecee' },
}

/** ACA 의 계획 유형 3종. 상태의 곱집합이 아니라 필터 프리셋이다. */
export type PlanType = 'all' | 'demo' | 'revise'

export const PLAN_TYPES: { id: PlanType; label: string; desc: string; show: ChangeKind[] }[] = [
  {
    id: 'all',
    label: '개정 계획',
    desc: '전부 본다. 작업 중에 쓰는 기준 화면.',
    show: ['unchanged', 'modified', 'added', 'removed'],
  },
  {
    id: 'demo',
    label: '철거 계획',
    desc: '기존과 없어지는 것만. 신설은 숨긴다.',
    show: ['unchanged', 'removed', 'modified'],
  },
  {
    id: 'revise',
    label: '수정 계획',
    desc: '기존과 새로 생기는 것만. 삭제는 숨긴다.',
    show: ['unchanged', 'added', 'modified'],
  },
]

export interface PropDiff {
  propId: string
  label: string
  before: string | number | null
  after: string | number | null
  unit?: string
}

export interface RoomDiff {
  key: string
  kind: ChangeKind
  before: Room | null
  after: Room | null
  /** 짝을 어떻게 지었나. 근거를 남겨야 나중에 왜 그렇게 봤는지 답할 수 있다. */
  matchBy: '실번호' | '기하' | '없음'
  /** 0~1. 낮으면 사람이 확인해야 한다. */
  confidence: number
  diffs: PropDiff[]
  /** 검토했는지. ACA 의 미정 / 열람. */
  seen: boolean
}

function centroidOf(r: Room): [number, number] {
  const xs = r.poly.map((p) => p[0])
  const ys = r.poly.map((p) => p[1])
  return [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2]
}

function propDiffs(a: Room, b: Room): PropDiff[] {
  const out: PropDiff[] = []
  for (const p of ROOM_PROPS) {
    const va = p.get(a)
    const vb = p.get(b)
    const same =
      typeof va === 'number' && typeof vb === 'number'
        ? Math.abs(va - vb) < 0.005
        : va === vb
    if (!same) out.push({ propId: p.id, label: p.label, before: va, after: vb, unit: p.unit })
  }
  return out
}

/**
 * 두 개정본을 대조한다.
 * before = 프로젝트 도면(기준), after = 검토 도면(새 것). ACA 와 방향이 같다.
 */
export function compareRevisions(before: Room[], after: Room[]): RoomDiff[] {
  const out: RoomDiff[] = []
  const usedAfter = new Set<string>()

  for (const b of before) {
    // 1단계: 실번호로. 사람이 부여한 식별자가 가장 믿을 만하다.
    let hit = after.find((a) => a.no === b.no && !usedAfter.has(a.id))
    let matchBy: RoomDiff['matchBy'] = '실번호'
    let confidence = 1

    if (!hit) {
      // 2단계: 기하로. 중심이 가깝고 면적이 비슷하면 같은 방으로 본다.
      const cb = centroidOf(b)
      let best: { r: Room; score: number } | null = null
      for (const a of after) {
        if (usedAfter.has(a.id)) continue
        const ca = centroidOf(a)
        const d = Math.hypot(ca[0] - cb[0], ca[1] - cb[1])
        const areaRatio =
          Math.min(a.areaM2, b.areaM2) / Math.max(a.areaM2, b.areaM2 || 1e-9)
        // 중심이 3m 안, 면적비 0.7 이상이어야 후보로 본다
        if (d > 3000 || areaRatio < 0.7) continue
        const score = (1 - d / 3000) * 0.6 + areaRatio * 0.4
        if (!best || score > best.score) best = { r: a, score }
      }
      if (best) {
        hit = best.r
        matchBy = '기하'
        confidence = Math.round(best.score * 100) / 100
      }
    }

    if (!hit) {
      out.push({
        key: b.id,
        kind: 'removed',
        before: b,
        after: null,
        matchBy: '없음',
        confidence: 1,
        diffs: [],
        seen: false,
      })
      continue
    }

    usedAfter.add(hit.id)
    const diffs = propDiffs(b, hit)
    out.push({
      key: b.id,
      kind: diffs.length > 0 ? 'modified' : 'unchanged',
      before: b,
      after: hit,
      matchBy,
      confidence,
      diffs,
      seen: false,
    })
  }

  for (const a of after) {
    if (usedAfter.has(a.id)) continue
    out.push({
      key: a.id,
      kind: 'added',
      before: null,
      after: a,
      matchBy: '없음',
      confidence: 1,
      diffs: [],
      seen: false,
    })
  }

  // 바뀐 것부터 위로. 변경 없음은 맨 아래.
  const rank: Record<ChangeKind, number> = { removed: 0, added: 1, modified: 2, unchanged: 3 }
  return out.sort((x, y) => rank[x.kind] - rank[y.kind] || x.confidence - y.confidence)
}

/** ACA 735쪽의 "객체 리스트 요약". 검수 리포트 머리말로 그대로 쓴다. */
export function summarize(diffs: RoomDiff[]) {
  const changed = diffs.filter((d) => d.kind !== 'unchanged')
  return {
    total: diffs.length,
    changed: changed.length,
    seen: changed.filter((d) => d.seen).length,
    pending: changed.filter((d) => !d.seen).length,
    added: diffs.filter((d) => d.kind === 'added').length,
    removed: diffs.filter((d) => d.kind === 'removed').length,
    modified: diffs.filter((d) => d.kind === 'modified').length,
    /** 기하로만 짝지어진 것. 사람이 봐야 한다. */
    weakMatch: diffs.filter((d) => d.matchBy === '기하' && d.confidence < 0.85).length,
  }
}

/**
 * 데모용 이전 개정본(Rev.B).
 * 실제로는 이전 DXF 를 읽어 만든다. 지금은 화면 흐름을 보이기 위한 합성이다.
 */
export function makePreviousRevision(current: Room[]): Room[] {
  return current
    .filter((r) => r.no !== '3208') // 3208 은 이번 개정에서 신설된 것으로 둔다
    .map((r) => {
      if (r.no === '3105') return { ...r, pressure: 10, ach: 18 } // 차압·환기 변경
      if (r.no === '3103') return { ...r, grade: 'D' as const } // 등급 변경
      if (r.no === '3201') return { ...r, name: '원자재 창고' } // 실명 변경
      return r
    })
    .concat([
      // 이전 개정에는 있었으나 지금은 없어진 실
      {
        ...current[0],
        id: 'prev-3209',
        no: '3209',
        name: '임시 자재실',
        grade: 'D' as const,
        pressure: 5,
        ach: 10,
      },
    ])
}
