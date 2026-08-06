/**
 * 화면표시 시스템.
 *
 * AutoCAD Architecture 사용자안내서 11장의 구조를 옮겼다.
 *   "건축 객체를 한 번만 그리도록 설계되었습니다. 그리고 나면 객체의 모양은
 *    도면 유형, 뷰 방향 또는 상세 레벨의 화면표시 요구사항에 맞게 자동으로 변경됩니다."
 *
 * 우리는 지금까지 리뷰·도면·작업 화면을 각각 처음부터 다시 그렸다.
 * 그래서 셋이 조금씩 어긋나고, 기능 하나 넣을 때마다 세 군데를 고쳐야 했다.
 *
 * 여기서는 **무엇을 그릴지(구성요소)** 와 **어떻게 보일지(표현)** 를 나눈다.
 * 문 하나에 패널·스윙·프레임 같은 구성요소가 있고, 구성요소마다
 * 표현별로 보일지 말지와 색·선종류가 정해진다. ACA 가 문을 5개 구성요소로
 * 쪼개고 스윙을 평면에서만 보이게 하는 것과 같은 방식이다.
 */

/** 화면표시 표현. 도면 유형 하나에 하나씩. */
export type DisplayRep = 'review' | 'sheet' | 'model' | 'iso'

export const REP_LABEL: Record<DisplayRep, string> = {
  review: '리뷰',
  sheet: '도면 (출력)',
  model: '작업 (모형)',
  iso: '3D 미리보기',
}

/** 구성요소 하나의 표시 설정. */
export interface CompStyle {
  visible: boolean
  /** 없으면 레이어 색을 따른다 */
  color?: string
  /** 용지 기준 선 굵기 배수. 없으면 레이어 값 */
  lwScale?: number
}

export interface Component {
  id: string
  /** 어느 객체의 부분인가 */
  owner: string
  label: string
  reps: Record<DisplayRep, CompStyle>
}

const on = (o: Partial<CompStyle> = {}): CompStyle => ({ visible: true, ...o })
const off: CompStyle = { visible: false }

/**
 * 구성요소 표.
 *
 * 여기 한 줄을 고치면 세 화면이 같이 바뀐다. 이게 목적이다.
 * 기본값은 지금 각 화면이 실제로 하고 있는 동작을 그대로 옮긴 것이라
 * 붙여도 화면이 달라지지 않는다.
 */
export const COMPONENTS: Component[] = [
  // ── 벽 ──
  {
    id: 'wall.face',
    owner: '벽',
    label: '벽면선',
    reps: { review: on(), sheet: on(), model: on(), iso: on() },
  },
  {
    id: 'wall.center',
    owner: '벽',
    label: '벽 중심선',
    // 출력 도면에는 중심선을 안 보이는 것이 보통이다. 작업할 때만 필요하다.
    reps: { review: off, sheet: off, model: on(), iso: off },
  },
  {
    id: 'wall.hatch',
    owner: '벽',
    label: '벽 해치(포셰)',
    reps: { review: off, sheet: on(), model: off, iso: off },
  },

  // ── 문 ──
  {
    id: 'door.leaf',
    owner: '문',
    label: '문짝',
    reps: { review: on(), sheet: on(), model: on(), iso: off },
  },
  {
    id: 'door.swing',
    owner: '문',
    label: '개폐 방향(스윙)',
    // ACA 도 스윙은 평면·입면에만 그린다. 3D 에는 없다.
    reps: { review: on(), sheet: on(), model: on(), iso: off },
  },
  {
    id: 'door.interlock',
    owner: '문',
    label: '인터락 표기',
    reps: { review: on(), sheet: on(), model: on(), iso: off },
  },

  // ── 실(공간) ──
  {
    id: 'space.bound',
    owner: '실',
    label: '실 경계',
    reps: { review: on(), sheet: on(), model: on(), iso: on() },
  },
  {
    id: 'space.grade',
    owner: '실',
    label: '청정등급 표시',
    // 리뷰는 색으로, 도면은 해치로. 같은 정보인데 표현이 다르다.
    reps: { review: on({ color: 'fill' }), sheet: on({ color: 'hatch' }), model: off, iso: on() },
  },
  {
    id: 'space.name',
    owner: '실',
    label: '실명',
    reps: { review: on(), sheet: on(), model: on(), iso: off },
  },
  {
    id: 'space.no',
    owner: '실',
    label: '실번호',
    reps: { review: on(), sheet: on(), model: on(), iso: off },
  },
  {
    id: 'space.area',
    owner: '실',
    label: '면적',
    reps: { review: on(), sheet: on(), model: on(), iso: off },
  },
  {
    id: 'space.tag',
    owner: '실',
    label: '실명표 박스',
    // 출력 도면에서만 박스를 두른다. 화면에서는 글자만 있는 게 읽기 편하다.
    reps: { review: off, sheet: on(), model: off, iso: off },
  },

  // ── 차압 ──
  {
    id: 'pres.arrow',
    owner: '차압',
    label: '차압 화살표',
    reps: { review: on(), sheet: on(), model: on(), iso: off },
  },
  {
    id: 'pres.value',
    owner: '차압',
    label: '차압값 (ΔPa)',
    reps: { review: on(), sheet: on(), model: on(), iso: off },
  },

  // ── 주석 ──
  {
    id: 'dim.chain',
    owner: '주석',
    label: '치수',
    reps: { review: on(), sheet: on(), model: on(), iso: off },
  },
  {
    id: 'viol.mark',
    owner: '검수',
    label: '지적 표시',
    // 출력 도면에서는 수정 구름으로, 나머지는 테두리 강조로 나간다.
    reps: { review: on(), sheet: on({ color: 'cloud' }), model: on(), iso: off },
  },
  {
    id: 'sheet.frame',
    owner: '도곽',
    label: '도곽 · 표제란',
    reps: { review: off, sheet: on(), model: off, iso: off },
  },
  {
    id: 'sheet.legend',
    owner: '도곽',
    label: '범례 · 방위 · 축척막대',
    reps: { review: off, sheet: on(), model: off, iso: off },
  },
]

export const COMPONENT_BY_ID = new Map(COMPONENTS.map((c) => [c.id, c]))

/** 사용자가 끈 구성요소. 표의 기본값 위에 얹힌다 (ACA 의 재지정과 같은 개념). */
export type DisplayOverride = Record<string, boolean>

/**
 * 지금 표현에서 이 구성요소를 그릴지.
 * 기본값 → 사용자 재지정 순으로 본다.
 */
export function isVisible(
  id: string,
  rep: DisplayRep,
  override: DisplayOverride = {},
): boolean {
  if (id in override) return override[id]
  return COMPONENT_BY_ID.get(id)?.reps[rep].visible ?? true
}

/** 표현별 구성요소 목록. 왼쪽 패널이 이걸로 그려진다. */
export function componentsFor(rep: DisplayRep): Component[] {
  return COMPONENTS.filter((c) => c.reps[rep].visible || true)
}

/** 소유 객체별로 묶는다. */
export function groupedComponents(): { owner: string; items: Component[] }[] {
  const m = new Map<string, Component[]>()
  for (const c of COMPONENTS) {
    const arr = m.get(c.owner) ?? []
    arr.push(c)
    m.set(c.owner, arr)
  }
  return [...m.entries()].map(([owner, items]) => ({ owner, items }))
}
