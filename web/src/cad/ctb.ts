/**
 * 플롯 스타일 테이블(CTB).
 *
 * CAD 도면이 인쇄물에서 어떻게 보이는지는 도면 파일이 아니라 CTB 가 정한다.
 * 엔티티에는 색번호만 있고, 그 색을 몇 mm 로 몇 % 농도로 찍을지는 CTB 에 있다.
 * 그래서 출력 도면 화면을 진짜처럼 그리려면 CTB 를 읽어야 한다.
 *
 * 아래 표는 발주처가 준 실제 CTB 두 개를 풀어서 옮긴 것이다.
 *   더안건축학원(CTB).ctb   CTB_김민규.ctb
 * 파싱 스크립트: scripts/parse-ctb.py
 */
export interface PenStyle {
  /** 출력 선 굵기 (mm) */
  lw: number
  /** 농도 (%). 100 이면 진한 검정, 낮을수록 회색으로 찍힌다. */
  screen: number
}

export interface PlotStyleTable {
  id: string
  name: string
  desc: string
  /** 표에 없는 색번호에 적용할 값 */
  fallback: PenStyle
  /** 색번호(ACI) → 펜 */
  pens: Record<number, PenStyle>
}

/** 같은 값이 수백 개라 예외만 적고 나머지는 fallback 으로 둔다. */
export const PLOT_STYLES: PlotStyleTable[] = [
  {
    id: 'dean',
    name: '더안건축학원 (CTB)',
    desc: '가는 선 위주. 벽 0.3 · 보조 0.09. 전부 100% 농도.',
    fallback: { lw: 0.09, screen: 100 },
    pens: {
      1: { lw: 0.1, screen: 100 },
      2: { lw: 0.3, screen: 100 },
      3: { lw: 0.25, screen: 100 },
      4: { lw: 0.13, screen: 100 },
      5: { lw: 0.1, screen: 100 },
      6: { lw: 0.13, screen: 100 },
      7: { lw: 0.15, screen: 100 },
      250: { lw: 0.13, screen: 100 },
      251: { lw: 0.13, screen: 100 },
      252: { lw: 0.13, screen: 100 },
      253: { lw: 0.13, screen: 100 },
      254: { lw: 0.13, screen: 100 },
      255: { lw: 0.13, screen: 100 },
    },
  },
  {
    id: 'mingyu',
    name: '김민규 (CTB)',
    desc: '대비가 크다. 벽 0.5 · 보조 0.05. 농도로 회색 단계를 만든다.',
    fallback: { lw: 0.05, screen: 100 },
    pens: {
      1: { lw: 0.05, screen: 90 },
      2: { lw: 0.5, screen: 100 },
      3: { lw: 0.3, screen: 100 },
      4: { lw: 0.15, screen: 80 },
      5: { lw: 0.1, screen: 70 },
      6: { lw: 0.2, screen: 100 },
      7: { lw: 0.15, screen: 100 },
      12: { lw: 0.09, screen: 50 },
      14: { lw: 0.05, screen: 50 },
      16: { lw: 0.05, screen: 20 },
      18: { lw: 0.05, screen: 20 },
      36: { lw: 0.05, screen: 40 },
      88: { lw: 0.05, screen: 50 },
      108: { lw: 0.05, screen: 20 },
      172: { lw: 0.05, screen: 50 },
      250: { lw: 0.05, screen: 5 },
      251: { lw: 0.05, screen: 15 },
      252: { lw: 0.05, screen: 40 },
      253: { lw: 0.05, screen: 60 },
      254: { lw: 0.05, screen: 80 },
    },
  },
]

export function penFor(table: PlotStyleTable, aci: number): PenStyle {
  return table.pens[aci] ?? table.fallback
}

/** 농도(%)를 흑백 출력 색으로 바꾼다. 100% 는 검정, 낮을수록 옅어진다. */
export function screenToInk(screen: number): string {
  const v = Math.round(255 * (1 - screen / 100))
  const h = v.toString(16).padStart(2, '0')
  return `#${h}${h}${h}`
}
