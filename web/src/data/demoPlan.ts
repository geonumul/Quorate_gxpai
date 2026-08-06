// 데모용 합성 평면. 실제 발주처 도면 데이터는 여기 넣지 않는다(커밋 금지 원칙).
// 좌표 단위는 mm, DXF 와 동일하게 y 축이 위로 증가한다.

export type Grade = 'A' | 'B' | 'C' | 'D' | 'CNC'
export type FloorId = '3F' | '4F'

export interface Room {
  id: string
  no: string
  name: string
  grade: Grade
  /** 실양압 기준 (Pa) */
  pressure: number
  /** 시간당 환기 횟수 */
  ach: number
  floor: FloorId
  poly: [number, number][]
  areaM2: number
}

export interface Door {
  id: string
  floor: FloorId
  /** 문 중심 (mm) */
  x: number
  y: number
  /** 문 폭 (mm) */
  width: number
  /** 벽 방향: 가로벽이면 'h', 세로벽이면 'v' */
  axis: 'h' | 'v'
  /** 스윙이 열리는 쪽 (+1 / -1) */
  swing: 1 | -1
  interlock: boolean
}

export interface FlowArrow {
  id: string
  floor: FloorId
  from: [number, number]
  to: [number, number]
  /** 차압 (Pa) */
  delta: number
}

export interface Violation {
  id: string
  code: string
  severity: 'high' | 'medium' | 'low'
  roomNo: string
  title: string
  /** 도면에서 관측한 사실만 적는다. 법 해석은 여기 쓰지 않는다. */
  detail: string
  /** 근거 조문. regulations.ts 의 Article id. 비어 있으면 근거 없는 판정이다. */
  articleIds: string[]
  status: 'open' | 'review' | 'waived'
}

const rect = (x: number, y: number, w: number, h: number): [number, number][] => [
  [x, y],
  [x + w, y],
  [x + w, y + h],
  [x, y + h],
]

const areaOf = (poly: [number, number][]) => {
  let s = 0
  for (let i = 0; i < poly.length; i++) {
    const [x1, y1] = poly[i]
    const [x2, y2] = poly[(i + 1) % poly.length]
    s += x1 * y2 - x2 * y1
  }
  return Math.abs(s) / 2 / 1_000_000
}

interface Slot {
  no: string
  name: string
  grade: Grade
  pressure: number
  ach: number
  w: number
}

/** 한 줄(row)에 방을 좌→우로 붙여 배치한다. */
function row(floor: FloorId, x0: number, y0: number, h: number, slots: Slot[]): Room[] {
  let x = x0
  return slots.map((s) => {
    const poly = rect(x, y0, s.w, h)
    x += s.w
    return {
      id: `${floor}-${s.no}`,
      no: s.no,
      name: s.name,
      grade: s.grade,
      pressure: s.pressure,
      ach: s.ach,
      floor,
      poly,
      areaM2: areaOf(poly),
    }
  })
}

const X0 = 1200
const ROW_W = 39600

// ── 3층: 내용고형제 (정제·과립 라인) ─────────────────────────────
const F3_TOP = row('3F', X0, 12800, 9200, [
  { no: '3101', name: '칭량실', grade: 'C', pressure: 15, ach: 20, w: 4800 },
  { no: '3102', name: '혼합실', grade: 'C', pressure: 15, ach: 20, w: 6000 },
  { no: '3103', name: '과립실', grade: 'C', pressure: 12, ach: 20, w: 6000 },
  { no: '3104', name: '건조실', grade: 'C', pressure: 12, ach: 18, w: 5400 },
  { no: '3105', name: '정제실', grade: 'C', pressure: 15, ach: 20, w: 6400 },
  { no: '3106', name: '코팅실', grade: 'C', pressure: 10, ach: 18, w: 5000 },
  { no: '3107', name: '포장대기실', grade: 'D', pressure: 8, ach: 12, w: 6000 },
])

const F3_BOTTOM = row('3F', X0, 3000, 7000, [
  { no: '3201', name: '원료창고', grade: 'D', pressure: 5, ach: 10, w: 7200 },
  { no: '3202', name: '자재준비실', grade: 'D', pressure: 8, ach: 12, w: 5200 },
  { no: '3203', name: '세척실', grade: 'D', pressure: 5, ach: 15, w: 4600 },
  { no: '3204', name: '기구보관실', grade: 'D', pressure: 8, ach: 12, w: 4600 },
  { no: '3205', name: '1차 갱의실', grade: 'D', pressure: 8, ach: 12, w: 3800 },
  { no: '3206', name: '2차 갱의실', grade: 'C', pressure: 12, ach: 20, w: 3800 },
  { no: '3207', name: '에어락 (자재)', grade: 'C', pressure: 18, ach: 25, w: 3200 },
  { no: '3208', name: '중간검사실', grade: 'C', pressure: 12, ach: 20, w: 7200 },
])

const F3_CORRIDOR: Room = {
  id: '3F-3001',
  no: '3001',
  name: '청정복도',
  grade: 'C',
  pressure: 20,
  ach: 20,
  floor: '3F',
  poly: rect(X0, 10000, ROW_W, 2800),
  areaM2: areaOf(rect(X0, 10000, ROW_W, 2800)),
}

// ── 4층: 주사제 (무균 라인) ──────────────────────────────────────
const F4_TOP = row('4F', X0, 12800, 9200, [
  { no: '4101', name: '조제실', grade: 'C', pressure: 15, ach: 20, w: 6200 },
  { no: '4102', name: '여과실', grade: 'B', pressure: 25, ach: 40, w: 5600 },
  { no: '4103', name: '충전실', grade: 'A', pressure: 35, ach: 60, w: 7400 },
  { no: '4104', name: '동결건조실', grade: 'B', pressure: 25, ach: 40, w: 6800 },
  { no: '4105', name: '밀봉실', grade: 'B', pressure: 22, ach: 35, w: 5600 },
  { no: '4106', name: '외부세척실', grade: 'D', pressure: 8, ach: 12, w: 8000 },
])

const F4_BOTTOM = row('4F', X0, 3000, 7000, [
  { no: '4201', name: '용기준비실', grade: 'D', pressure: 8, ach: 12, w: 6600 },
  { no: '4202', name: '멸균기실', grade: 'C', pressure: 12, ach: 20, w: 5800 },
  { no: '4203', name: '무균 갱의실', grade: 'B', pressure: 25, ach: 40, w: 4400 },
  { no: '4204', name: '에어락 (인원)', grade: 'B', pressure: 30, ach: 45, w: 3400 },
  { no: '4205', name: '에어락 (자재)', grade: 'B', pressure: 30, ach: 45, w: 3400 },
  { no: '4206', name: '배지충전실', grade: 'A', pressure: 35, ach: 60, w: 6200 },
  { no: '4207', name: '기계실', grade: 'CNC', pressure: 0, ach: 6, w: 9800 },
])

const F4_CORRIDOR: Room = {
  id: '4F-4001',
  no: '4001',
  name: '무균복도',
  grade: 'B',
  pressure: 28,
  ach: 40,
  floor: '4F',
  poly: rect(X0, 10000, ROW_W, 2800),
  areaM2: areaOf(rect(X0, 10000, ROW_W, 2800)),
}

export const ROOMS: Room[] = [
  F3_CORRIDOR,
  ...F3_TOP,
  ...F3_BOTTOM,
  F4_CORRIDOR,
  ...F4_TOP,
  ...F4_BOTTOM,
]

/** 각 방과 복도 사이에 문을 하나씩 놓는다. */
function doorsFor(floor: FloorId, top: Room[], bottom: Room[]): Door[] {
  const out: Door[] = []
  top.forEach((r, i) => {
    const [x0] = r.poly[0]
    const [x1] = r.poly[1]
    out.push({
      id: `${r.id}-D`,
      floor,
      x: (x0 + x1) / 2,
      y: 12800,
      width: 1000,
      axis: 'h',
      swing: 1,
      interlock: r.grade === 'A' || r.grade === 'B',
    })
    if (i < top.length - 1) {
      // 인접실 사이 통로문
      out.push({
        id: `${r.id}-S`,
        floor,
        x: x1,
        y: 12800 + 9200 * 0.62,
        width: 900,
        axis: 'v',
        swing: 1,
        interlock: false,
      })
    }
  })
  bottom.forEach((r) => {
    const [x0] = r.poly[0]
    const [x1] = r.poly[1]
    out.push({
      id: `${r.id}-D`,
      floor,
      x: (x0 + x1) / 2,
      y: 10000,
      width: 1000,
      axis: 'h',
      swing: -1,
      interlock: r.grade === 'A' || r.grade === 'B',
    })
  })
  return out
}

export const DOORS: Door[] = [
  ...doorsFor('3F', F3_TOP, F3_BOTTOM),
  ...doorsFor('4F', F4_TOP, F4_BOTTOM),
]

/** 차압 화살표: 높은 쪽 → 낮은 쪽. 복도 중심을 기준으로 뽑는다. */
function arrowsFor(floor: FloorId, corridor: Room, rooms: Room[]): FlowArrow[] {
  const cy = 10000 + 2800 / 2
  return rooms.map((r) => {
    const [x0, y0] = r.poly[0]
    const [x1] = r.poly[1]
    const [, y1] = r.poly[2]
    const cx = (x0 + x1) / 2
    const rcy = (y0 + y1) / 2
    const delta = r.pressure - corridor.pressure
    const inward = delta < 0 // 복도가 더 높으면 복도 → 방
    return {
      id: `${r.id}-A`,
      floor,
      from: inward ? ([cx, cy] as [number, number]) : ([cx, rcy] as [number, number]),
      to: inward ? ([cx, rcy] as [number, number]) : ([cx, cy] as [number, number]),
      delta: Math.abs(delta),
    }
  })
}

export const ARROWS: FlowArrow[] = [
  ...arrowsFor('3F', F3_CORRIDOR, [...F3_TOP, ...F3_BOTTOM]),
  ...arrowsFor('4F', F4_CORRIDOR, [...F4_TOP, ...F4_BOTTOM]),
]

export const VIOLATIONS: Violation[] = [
  {
    id: 'v1',
    code: 'LBL-002',
    severity: 'high',
    roomNo: '4103',
    title: '무균 충전실에 청정등급 표기가 없다',
    detail:
      '실 4103 은 A 등급 구역인데 도면 등급 레이어에 표기가 비어 있다. 등급을 설정했다는 근거를 도면에서 확인할 수 없다.',
    articleIds: ['PRES-DUTY', 'AIRLOCK-GRADE'],
    status: 'open',
  },
  {
    id: 'v2',
    code: 'PRES-001',
    severity: 'high',
    roomNo: '4106',
    title: '무균 구역과 인접한 D 등급실의 차압 차이가 크다',
    detail:
      '밀봉실(4105) 22 Pa, 외부세척실(4106) 8 Pa. 등급이 두 단계 차이 나는 구간에서 차압 차가 14 Pa 이다.',
    articleIds: ['PRES-10PA', 'PRES-EU414', 'PRES-DUTY'],
    status: 'open',
  },
  {
    id: 'v3',
    code: 'ADJ-001',
    severity: 'medium',
    roomNo: '3203',
    title: '세척실이 청정복도에 전실 없이 직접 면한다',
    detail:
      '실 3203(세척실)이 3001(청정복도)과 문 하나로 직결된다. 사이에 전실이나 에어락이 없다.',
    articleIds: ['STERILE-ANTEROOM', 'SEP-DOSAGE', 'PRES-CASCADE'],
    status: 'review',
  },
  {
    id: 'v4',
    code: 'DOOR-003',
    severity: 'medium',
    roomNo: '4204',
    title: '인원 에어락 문에 인터락 표기가 없다',
    detail: '실 4204(인원 에어락)의 문 심볼에 동시 개방 방지 인터락 표기가 없다.',
    articleIds: ['AIRLOCK-INTERLOCK', 'PENALTY-GMP'],
    status: 'open',
  },
  {
    id: 'v5',
    code: 'ACH-002',
    severity: 'low',
    roomNo: '3201',
    title: '원료창고 환기 횟수가 사내 기준보다 낮다',
    detail: '실 3201 은 10 회/h 로 표기돼 있다. 도면 범례의 사내 기준은 12 회/h 이다.',
    articleIds: ['ACH-NO-BASIS', 'VENT-RATE'],
    status: 'waived',
  },
]

export const FLOORS: { id: FloorId; label: string; note: string }[] = [
  { id: '3F', label: '3층 내용고형제', note: '정제 · 과립 라인' },
  { id: '4F', label: '4층 주사제', note: '무균 충전 라인' },
]

export const GRADE_ORDER: Grade[] = ['A', 'B', 'C', 'D', 'CNC']

export const GRADE_STYLE: Record<Grade, { fill: string; stroke: string; text: string; label: string }> = {
  A: { fill: '#F1EDFF', stroke: '#9B87F5', text: '#6742D9', label: 'A (무균 작업)' },
  B: { fill: '#E8F1FF', stroke: '#7AACF7', text: '#2E71D6', label: 'B (A 배후)' },
  C: { fill: '#E4F6EF', stroke: '#5DC7A5', text: '#13946E', label: 'C (일반 청정)' },
  D: { fill: '#FFF6E5', stroke: '#F3C66B', text: '#B07908', label: 'D (준청정)' },
  CNC: { fill: '#F4F6F8', stroke: '#C3C9D0', text: '#6B7684', label: 'CNC (비청정)' },
}
