/**
 * CAD 레이어 정의.
 *
 * D-* 는 발주처 설계사무소 표준(03_설계사무소_CAD표준/MAS UNIT_working.dxf, 143개)에서
 * 그대로 가져온 이름과 색번호다. 우리가 만든 도면을 그쪽 도면에 얹었을 때
 * 레이어가 새로 생기지 않고 기존 레이어에 합류해야 하기 때문이다.
 *
 * GXP-* 는 우리가 생성한 것이다. 접두사를 분리해 두면 설계사무소가
 * 우리 산출물만 끄거나 지울 수 있다. 남의 도면에 흔적을 남기지 않는 게 원칙이다.
 */
export interface CadLayer {
  /** DXF 레이어명 */
  name: string
  /** AutoCAD 색번호(ACI) */
  color: number
  desc: string
  /** 용지 기준 선 굵기 (mm) */
  lw: number
  /**
   * 선종류. 기본은 CONTINUOUS.
   * 중심선은 CENTER 로 나가야 도면이 도면답다. 실제 발주 도면도 그렇게 돼 있다.
   */
  ltype?: 'CONTINUOUS' | 'CENTER' | 'HIDDEN' | 'DASHED' | 'DASHDOT'
}

/**
 * 선종류 정의. acadiso.lin 값을 그대로 쓴다(밀리미터 도면 기준).
 * 숫자는 [총 길이, 선분1, 선분2, ...] 이고 음수는 빈 구간이다.
 * 예건사 도면의 CENTER 를 실측해 같은 값(31.75 / -6.35 / 6.35 / -6.35)인 것을 확인했다.
 */
export const LINETYPES: Record<string, { desc: string; total: number; dashes: number[] }> = {
  CONTINUOUS: { desc: 'Solid line', total: 0, dashes: [] },
  CENTER: {
    desc: 'Center ____ _ ____ _ ____ _ ____',
    total: 50.8,
    dashes: [31.75, -6.35, 6.35, -6.35],
  },
  HIDDEN: { desc: 'Hidden __ __ __ __ __ __ __ __', total: 9.525, dashes: [6.35, -3.175] },
  DASHED: { desc: 'Dashed __ __ __ __ __ __ __ __', total: 19.05, dashes: [12.7, -6.35] },
  DASHDOT: {
    desc: 'Dash dot __ . __ . __ . __ . __',
    total: 38.1,
    dashes: [25.4, -6.35, 0, -6.35],
  },
  PHANTOM: {
    desc: 'Phantom ______  __  __  ______',
    total: 63.5,
    dashes: [31.75, -6.35, 6.35, -6.35, 6.35, -6.35],
  },
  DOT: { desc: 'Dot . . . . . . . . . . . . . .', total: 6.35, dashes: [0.01, -6.35] },
}

/**
 * 선종류 이름으로 무늬를 찾는다.
 *
 * ★이름을 표에서 그대로 찾으면 대부분 못 찾는다.
 *   실제 도면은 CENTER 가 아니라 CENTER2 · CENTERX2 · HIDDEN2 를 쓴다.
 *   AutoCAD 관례로 뒤에 2 가 붙으면 무늬가 절반, X2 면 두 배다.
 *   ACAD_ISO04W100 같은 ISO 이름도 흔해서 몇 가지는 이어 붙여 준다.
 *
 *   못 찾으면 실선으로 둔다. 엉뚱한 무늬를 씌우는 것보다 실선이 낫다.
 */
export function dashesFor(name: string): number[] {
  let n = (name || '').toUpperCase().trim()
  if (!n || n === 'BYLAYER' || n === 'BYBLOCK') return []

  // ISO 이름을 우리 표의 이름으로 옮긴다
  if (n.startsWith('ACAD_ISO')) {
    const code = n.slice(8, 10)
    n =
      code === '02' || code === '03'
        ? 'DASHED'
        : code === '04' || code === '05'
          ? 'CENTER'
          : code === '10' || code === '11'
            ? 'DASHDOT'
            : code === '07'
              ? 'DOT'
              : 'DASHED'
  }

  let mul = 1
  if (n.endsWith('X2')) {
    mul = 2
    n = n.slice(0, -2)
  } else if (/\d$/.test(n) && n.length > 1) {
    // CENTER2 처럼 끝의 2 는 무늬를 절반으로 줄인다는 뜻이다
    const last = n[n.length - 1]
    if (last === '2') mul = 0.5
    n = n.replace(/\d+$/, '')
  }

  const lt = LINETYPES[n]
  if (!lt) return []
  return lt.dashes.map((d) => Math.abs(d) * mul)
}

/** 선종류 축척. 가이드시트와 실제 도면 모두 100 이다. */
export const LTSCALE = 100

/**
 * 우리 표준 레이어. 이름은 전부 GXP- 로 시작한다.
 * 상대 사무소 이름(D-WALC 같은)은 여기 두지 않고 프로파일의 매핑표에만 둔다.
 * 그래야 상대 표준을 모를 때도 안전한 기본값이 나온다.
 */
export const L = {
  wallExt: { name: 'GXP-WALL-EXT', color: 2, desc: '외벽 · 구조벽', lw: 0.5 },
  wallInt: { name: 'GXP-WALL-INT', color: 3, desc: '내벽 · 칸막이', lw: 0.35 },
  door: { name: 'GXP-DOOR', color: 4, desc: '문 · 개폐방향', lw: 0.18 },
  dim: { name: 'GXP-DIM', color: 4, desc: '치수', lw: 0.13 },
  center: { name: 'GXP-CEN', color: 1, desc: '중심선', lw: 0.13, ltype: 'CENTER' },
  hidden: { name: 'GXP-HID', color: 8, desc: '숨은선', lw: 0.13, ltype: 'HIDDEN' },
  textM: { name: 'GXP-TEXT', color: 82, desc: '실명 문자', lw: 0.18 },
  textS: { name: 'GXP-TEXT-S', color: 140, desc: '보조 문자', lw: 0.13 },
  hatch: { name: 'GXP-HATCH', color: 8, desc: '해칭', lw: 0.13 },
  symb: { name: 'GXP-SYMB', color: 4, desc: '기호', lw: 0.18 },
  form: { name: 'GXP-FRAME', color: 5, desc: '도곽', lw: 0.7 },
  title: { name: 'GXP-TITLE', color: 7, desc: '표제란', lw: 0.35 },
  rev: { name: 'GXP-REV', color: 40, desc: '수정 표기', lw: 0.35 },

  gxpRoom: { name: 'GXP-ROOM', color: 8, desc: '실 경계 (생성)', lw: 0.18 },
  gxpGrade: { name: 'GXP-GRADE', color: 150, desc: '청정등급 (생성)', lw: 0.18 },
  gxpPres: { name: 'GXP-PRES', color: 6, desc: '차압 방향 (생성)', lw: 0.18 },
  gxpTag: { name: 'GXP-TAG', color: 7, desc: '실명표 (생성)', lw: 0.18 },
  gxpViol: { name: 'GXP-VIOL', color: 1, desc: '검수 지적 (생성)', lw: 0.35 },
} as const satisfies Record<string, CadLayer>

export type LayerKey = keyof typeof L
export const ALL_LAYERS: CadLayer[] = Object.values(L)

/**
 * ACI 색번호 → RGB.
 * 1~9 는 고정값이고, 10~249 는 24색상환(15도 간격) × 5단계 명도 × 채도 2단계 규칙을 따른다.
 */
export function aciToHex(aci: number): string {
  const FIXED: Record<number, string> = {
    0: '#FFFFFF',
    1: '#FF0000',
    2: '#FFFF00',
    3: '#00FF00',
    4: '#00FFFF',
    5: '#0000FF',
    6: '#FF00FF',
    7: '#FFFFFF',
    8: '#808080',
    9: '#C0C0C0',
    250: '#333333',
    251: '#5B5B5B',
    252: '#848484',
    253: '#ADADAD',
    254: '#D6D6D6',
    255: '#FFFFFF',
  }
  if (FIXED[aci]) return FIXED[aci]
  if (aci < 10 || aci > 249) return '#FFFFFF'

  const g = Math.floor((aci - 10) / 10)
  const s = (aci - 10) % 10
  const hue = (g * 15) % 360
  const [r, gg, b] = hsvToRgb(hue)
  const V = [1, 1, 0.75, 0.75, 0.65, 0.65, 0.53, 0.53, 0.31, 0.31][s]
  const soften = (c: number) => (s % 2 === 1 ? c + (1 - c) * (2 / 3) : c)
  const to = (c: number) =>
    Math.round(soften(c) * V * 255)
      .toString(16)
      .padStart(2, '0')
  return `#${to(r)}${to(gg)}${to(b)}`
}

function hsvToRgb(h: number): [number, number, number] {
  const c = 1
  const x = 1 - Math.abs(((h / 60) % 2) - 1)
  const i = Math.floor(h / 60) % 6
  const t: [number, number, number][] = [
    [c, x, 0],
    [x, c, 0],
    [0, c, x],
    [0, x, c],
    [x, 0, c],
    [c, 0, x],
  ]
  return t[i]
}
