/**
 * 옵션과 치수 스타일.
 *
 * CAD 의 OPTIONS(OP) · DIMSTYLE(D) 에 해당한다.
 * 여기 값이 실제 그리기에 쓰인다. 화면에만 있고 아무것도 안 바뀌는 스위치는 두지 않는다.
 */

/** 오스냅 종류. AutoCAD 약어를 그대로 쓴다. */
export type OsnapMode = 'end' | 'mid' | 'cen' | 'qua' | 'int' | 'per' | 'nea' | 'nod'

export const OSNAP_LABEL: Record<OsnapMode, string> = {
  end: '끝점',
  mid: '중간점',
  cen: '중심',
  qua: '사분점',
  int: '교차점',
  per: '직교',
  nea: '근처점',
  nod: '노드',
}

/** 치수 화살표 모양. DIMBLK 에 해당한다. */
export type ArrowType = 'tick' | 'closedFilled' | 'closedBlank' | 'open' | 'dot' | 'none'

export const ARROW_LABEL: Record<ArrowType, string> = {
  tick: '건축 틱 (사선)',
  closedFilled: '닫고 채움',
  closedBlank: '닫고 비움',
  open: '열린 화살',
  dot: '점',
  none: '없음',
}

export interface DimStyle {
  name: string
  /** 화살표 모양 */
  arrow: ArrowType
  /** 화살표 크기 (용지 mm) */
  arrowSize: number
  /** 치수 문자 높이 (용지 mm) */
  textHeight: number
  /** 치수선에서 문자를 띄우는 거리 (용지 mm) */
  textGap: number
  /** 치수보조선이 치수선 밖으로 나가는 길이 (용지 mm) */
  extend: number
  /** 치수보조선 시작점을 객체에서 띄우는 거리 (용지 mm) */
  offset: number
  /** 소수 자릿수 */
  precision: number
  /** 단위 접미 */
  suffix: string
  /** 색번호 */
  color: number
}

export const DEFAULT_DIMSTYLE: DimStyle = {
  name: 'GXPAI-100',
  arrow: 'tick',
  arrowSize: 2.5,
  textHeight: 2.5,
  textGap: 1.2,
  extend: 2,
  offset: 1,
  precision: 0,
  suffix: '',
  color: 4,
}

/** 차압 화살표처럼 도면 기호로 쓰는 화살표. 치수와 별개로 관리한다. */
export interface FlowArrowStyle {
  arrow: ArrowType
  /** 크기 (용지 mm) */
  size: number
  /** 선 종류 */
  dashed: boolean
  /** 값(ΔPa)을 같이 적을지 */
  showValue: boolean
  color: number
}

export const DEFAULT_FLOW: FlowArrowStyle = {
  arrow: 'closedFilled',
  size: 2.5,
  dashed: true,
  showValue: true,
  color: 6,
}

export interface CadSettings {
  /** 십자 커서 길이. 화면 크기 대비 %. 100 이면 화면 전체 */
  crosshairPct: number
  /** 선택 상자 크기 (화면 px) */
  pickbox: number
  /** 그립 크기 (화면 px) */
  gripSize: number
  /** 오스냅 표식 크기 (화면 px) */
  osnapSize: number
  /** 배경색 */
  bg: string
  gridOn: boolean
  orthoOn: boolean
  osnapOn: boolean
  polarOn: boolean
  /** 극좌표 추적 각도 (도) */
  polarAngle: number
  osnapModes: Record<OsnapMode, boolean>
  /** 명령행에 몇 줄을 보여줄지 */
  cmdLines: number

  /** 격자 스냅 (F9). 켜면 커서가 snapStep 배수에만 선다. */
  snapOn: boolean
  /** 격자 스냅 간격 (도면 단위 mm) */
  snapStep: number
  /** 그리드 간격 (도면 단위 mm) */
  gridStep: number
  /** 객체 스냅 추적 (F11). 잡은 스냅점에서 수평·수직으로 따라간다. */
  otrackOn: boolean
  /** 동적 입력 (F12). 커서 옆 길이·각도 상자. */
  dynOn: boolean
  /** 선가중치를 화면에 반영할지. 오토캐드의 LWDISPLAY 다. */
  lwtOn: boolean
}

export const DEFAULT_SETTINGS: CadSettings = {
  crosshairPct: 100,
  pickbox: 6,
  gripSize: 7,
  osnapSize: 9,
  bg: '#22262c',
  gridOn: true,
  orthoOn: false,
  osnapOn: true,
  polarOn: false,
  polarAngle: 45,
  osnapModes: {
    end: true,
    mid: true,
    cen: true,
    qua: true,
    int: true,
    per: false,
    nea: false,
    nod: true,
  },
  cmdLines: 4,

  // 격자 스냅은 기본으로 꺼 둔다. 오토캐드도 그렇고, 켜져 있으면
  // 도면을 읽으려고 찍은 점이 자꾸 어긋나서 처음 쓰는 사람이 당황한다.
  snapOn: false,
  snapStep: 100,
  gridStep: 500,
  otrackOn: false,
  dynOn: true,
  lwtOn: false,
}
