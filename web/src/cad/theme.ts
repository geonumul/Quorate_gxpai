import { GRADE_ORDER, GRADE_STYLE, type Room } from '../data/demoPlan'

/**
 * 특성 세트와 화면표시 주제.
 *
 * AutoCAD Architecture 사용자안내서 49장을 옮겼다.
 *   "화면표시 주제에서는 색상, 채우기 및 해치를 사용하여
 *    일반적으로 도면에서 보이지 않는 데이터를 표시합니다."
 *   "특성 세트에 포함되는 특성은 특성 세트 정의에 의해 결정됩니다."
 *
 * 우리는 청정등급 색칠만 코드에 박아 두고 있었다. 그러면 차압으로 색을 입히려면
 * 렌더러를 또 고쳐야 한다. 여기서는 **어떤 특성이든 규칙만 적으면 색이 입혀진다.**
 */

/**
 * 특성의 출처.
 *   auto   객체에서 바로 나온다 (면적, 둘레). 사람이 못 고친다.
 *   manual 사람이 넣는다 (등급, 차압, 환기횟수). 근거가 필요하다.
 *
 * 이 구분이 GMP 에서 중요하다. 자동 특성은 도면이 곧 근거지만,
 * 수동 특성은 "누가 왜 그 값을 넣었나"를 따로 답해야 한다.
 */
export type PropSource = 'auto' | 'manual'

export interface PropDef {
  id: string
  label: string
  source: PropSource
  unit?: string
  /** 방에서 값을 꺼낸다 */
  get: (r: Room) => number | string
}

/** 실(공간)의 특성 세트 정의. */
export const ROOM_PROPS: PropDef[] = [
  { id: 'no', label: '실번호', source: 'auto', get: (r) => r.no },
  { id: 'name', label: '실명', source: 'manual', get: (r) => r.name },
  { id: 'area', label: '면적', source: 'auto', unit: 'm²', get: (r) => r.areaM2 },
  { id: 'grade', label: '청정등급', source: 'manual', get: (r) => r.grade },
  { id: 'pressure', label: '실양압', source: 'manual', unit: 'Pa', get: (r) => r.pressure },
  { id: 'ach', label: '환기 횟수', source: 'manual', unit: '회/h', get: (r) => r.ach },
]

/** 주제 규칙 하나. 값이 조건에 맞으면 그 색을 쓴다. */
export interface ThemeRule {
  label: string
  fill: string
  stroke: string
  text: string
  /** 값이 이 규칙에 해당하는가 */
  match: (v: number | string) => boolean
}

export interface DisplayTheme {
  id: string
  name: string
  /** 어떤 특성으로 색을 입히는가 */
  propId: string
  desc: string
  rules: ThemeRule[]
}

const band = (
  label: string,
  fill: string,
  stroke: string,
  text: string,
  lo: number,
  hi: number,
): ThemeRule => ({
  label,
  fill,
  stroke,
  text,
  match: (v) => typeof v === 'number' && v >= lo && v < hi,
})

export const THEMES: DisplayTheme[] = [
  {
    id: 'grade',
    name: '청정등급',
    propId: 'grade',
    desc: 'GMP 청정등급별 구획. 도면 검수의 기본 화면이다.',
    rules: GRADE_ORDER.map((g) => ({
      label: GRADE_STYLE[g].label,
      fill: GRADE_STYLE[g].fill,
      stroke: GRADE_STYLE[g].stroke,
      text: GRADE_STYLE[g].text,
      match: (v) => v === g,
    })),
  },
  {
    id: 'pressure',
    name: '실양압',
    propId: 'pressure',
    desc: '차압 크기별. 도면에 숫자로만 있던 것을 면으로 본다.',
    rules: [
      band('30 Pa 이상', '#E6DDFB', '#8B6BE8', '#5B3FBF', 30, 1e9),
      band('20 ~ 30 Pa', '#E4EDFD', '#5B87ED', '#2F5FC4', 20, 30),
      band('12 ~ 20 Pa', '#DFF3EC', '#46B694', '#1F7A5F', 12, 20),
      band('5 ~ 12 Pa', '#FCF3DC', '#DFAE42', '#9A6E12', 5, 12),
      band('5 Pa 미만', '#F0F2F5', '#A6AEBB', '#67707E', -1e9, 5),
    ],
  },
  {
    id: 'ach',
    name: '환기 횟수',
    propId: 'ach',
    desc: '시간당 환기 횟수별. 공조 부하가 몰린 구역이 눈에 띈다.',
    rules: [
      band('40 회/h 이상', '#E6DDFB', '#8B6BE8', '#5B3FBF', 40, 1e9),
      band('20 ~ 40 회/h', '#E4EDFD', '#5B87ED', '#2F5FC4', 20, 40),
      band('12 ~ 20 회/h', '#DFF3EC', '#46B694', '#1F7A5F', 12, 20),
      band('12 회/h 미만', '#FCF3DC', '#DFAE42', '#9A6E12', -1e9, 12),
    ],
  },
  {
    id: 'density',
    name: '면적',
    propId: 'area',
    desc: '실 크기별. 지나치게 작거나 큰 방을 찾는다.',
    rules: [
      band('100 m² 이상', '#E6DDFB', '#8B6BE8', '#5B3FBF', 100, 1e9),
      band('50 ~ 100 m²', '#E4EDFD', '#5B87ED', '#2F5FC4', 50, 100),
      band('20 ~ 50 m²', '#DFF3EC', '#46B694', '#1F7A5F', 20, 50),
      band('20 m² 미만', '#FCF3DC', '#DFAE42', '#9A6E12', -1e9, 20),
    ],
  },
]

export const THEME_BY_ID = new Map(THEMES.map((t) => [t.id, t]))

/** 이 방이 어떤 규칙에 걸리는지. 안 걸리면 null. */
export function ruleFor(theme: DisplayTheme, room: Room): ThemeRule | null {
  const def = ROOM_PROPS.find((p) => p.id === theme.propId)
  if (!def) return null
  const v = def.get(room)
  return theme.rules.find((r) => r.match(v)) ?? null
}

/**
 * 주제 범례.
 * ACA: "화면표시 주제 범례는 도면에 있는 화면표시 주제를 활성화하며
 *       주제에 사용된 여러 색상, 채우기, 또는 해치의 의미를 식별합니다."
 * 색만 칠하고 범례가 없으면 그 색이 무슨 뜻인지 아무도 모른다.
 */
export function legendFor(theme: DisplayTheme, rooms: Room[]) {
  return theme.rules.map((r) => ({
    rule: r,
    count: rooms.filter((room) => ruleFor(theme, room) === r).length,
  }))
}
