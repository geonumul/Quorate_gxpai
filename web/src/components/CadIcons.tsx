/**
 * 리본 아이콘.
 *
 * 오토캐드 아이콘은 대부분 **그 명령이 만드는 도형 자체**를 그린 것이다.
 * LINE 은 선분, CIRCLE 은 원, OFFSET 은 나란한 두 도형, TRIM 은 잘리는 선.
 * 그래서 그림을 흉내 내지 않고 같은 원리로 다시 그리면 자연히 비슷해진다.
 *
 * 색은 넣지 않는다. currentColor 를 쓰면 리본이 밝을 때도 어두울 때도 맞는다.
 * 오토캐드 아이콘에 들어가는 노란 점(작도 기준점)만 강조색으로 찍는다.
 */

type P = { size?: number }

const S = ({ size = 32, children }: P & { children: React.ReactNode }) => (
  <svg
    viewBox="0 0 32 32"
    width={size}
    height={size}
    fill="none"
    stroke="currentColor"
    strokeWidth={1.6}
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    {children}
  </svg>
)

/** 작도 기준점. 오토캐드 아이콘의 노란 점이다. */
const Node = ({ x, y }: { x: number; y: number }) => (
  <circle cx={x} cy={y} r={2.1} fill="#f0b429" stroke="none" />
)

// ── 그리기 ──────────────────────────────────────────
export const IcLine = (p: P) => (
  <S {...p}>
    <path d="M6 25 L26 8" />
    <Node x={6} y={25} />
    <Node x={26} y={8} />
  </S>
)

export const IcPline = (p: P) => (
  <S {...p}>
    <path d="M5 24 L12 12 L20 19 L27 7" />
    <Node x={5} y={24} />
    <Node x={27} y={7} />
  </S>
)

export const IcCircle = (p: P) => (
  <S {...p}>
    <circle cx={16} cy={16} r={9.5} />
    <Node x={16} y={16} />
  </S>
)

export const IcArc = (p: P) => (
  <S {...p}>
    <path d="M5 24 A13 13 0 0 1 27 24" />
    <Node x={5} y={24} />
    <Node x={27} y={24} />
  </S>
)

export const IcRect = (p: P) => (
  <S {...p}>
    <rect x={5.5} y={8.5} width={21} height={15} />
    <Node x={5.5} y={23.5} />
    <Node x={26.5} y={8.5} />
  </S>
)

export const IcText = (p: P) => (
  <S {...p}>
    <path d="M8 9 H24 M16 9 V24 M12.5 24 H19.5" />
  </S>
)

export const IcHatch = (p: P) => (
  <S {...p}>
    <rect x={5.5} y={7.5} width={21} height={17} />
    <path d="M9 24 L18 7 M14 24 L23 7 M19 24 L26.5 10" strokeWidth={1.1} />
  </S>
)

export const IcWall = (p: P) => (
  <S {...p}>
    <path d="M4 11 H28 M4 21 H28" />
    <path d="M4 11 V21 M28 11 V21" strokeWidth={1.1} />
  </S>
)

export const IcDoor = (p: P) => (
  <S {...p}>
    <path d="M4 24 H10 M22 24 H28" />
    <path d="M10 24 V9" />
    <path d="M10 9 A13 13 0 0 1 22 24" strokeWidth={1.1} strokeDasharray="2 2" />
  </S>
)

export const IcSpace = (p: P) => (
  <S {...p}>
    <path d="M5 6 H27 V26 H5 Z" strokeDasharray="3 2.5" />
    <path d="M11 16 H21" />
    <path d="M13 13 L10 16 L13 19 M19 13 L22 16 L19 19" strokeWidth={1.2} />
  </S>
)

// ── 수정 ────────────────────────────────────────────
export const IcErase = (p: P) => (
  <S {...p}>
    <path d="M13 25 L4 16 L15 5 L24 14 Z" />
    <path d="M13 25 H27" />
    <path d="M9.5 11 L18.5 20" strokeWidth={1.1} />
  </S>
)

export const IcMove = (p: P) => (
  <S {...p}>
    <path d="M16 4 V28 M4 16 H28" />
    <path d="M16 4 L13 8 M16 4 L19 8 M16 28 L13 24 M16 28 L19 24" />
    <path d="M4 16 L8 13 M4 16 L8 19 M28 16 L24 13 M28 16 L24 19" />
  </S>
)

export const IcCopy = (p: P) => (
  <S {...p}>
    <rect x={4.5} y={4.5} width={16} height={16} strokeDasharray="3 2" />
    <rect x={11.5} y={11.5} width={16} height={16} />
  </S>
)

export const IcRotate = (p: P) => (
  <S {...p}>
    <path d="M25 16 A9 9 0 1 1 16 7" />
    <path d="M16 3 L16 11 L21 7 Z" fill="currentColor" stroke="none" />
    <Node x={16} y={16} />
  </S>
)

export const IcMirror = (p: P) => (
  <S {...p}>
    <path d="M16 3 V29" strokeDasharray="3 2.5" />
    <path d="M13 9 L5 16 L13 23 Z" />
    <path d="M19 9 L27 16 L19 23 Z" strokeDasharray="2 2" />
  </S>
)

export const IcScale = (p: P) => (
  <S {...p}>
    <rect x={5.5} y={17.5} width={9} height={9} />
    <rect x={5.5} y={5.5} width={21} height={21} strokeDasharray="3 2" />
    <path d="M17 15 L26 6 M26 6 H21 M26 6 V11" strokeWidth={1.2} />
  </S>
)

export const IcOffset = (p: P) => (
  <S {...p}>
    <path d="M8 27 L8 11 L20 5" />
    <path d="M14 27 L14 14 L26 8" strokeDasharray="3 2" />
  </S>
)

export const IcTrim = (p: P) => (
  <S {...p}>
    <path d="M4 20 H28" strokeDasharray="3 2" />
    <path d="M11 4 V28" />
    <path d="M21 4 V16" />
    <path d="M18 26 L24 20 M24 26 L18 20" strokeWidth={1.3} />
  </S>
)

export const IcExtend = (p: P) => (
  <S {...p}>
    <path d="M26 4 V28" />
    <path d="M5 16 H18" />
    <path d="M18 16 H25" strokeDasharray="2.5 2" />
    <path d="M21 13 L25 16 L21 19" strokeWidth={1.3} />
  </S>
)

export const IcFillet = (p: P) => (
  <S {...p}>
    <path d="M5 27 V16 A11 11 0 0 1 16 5 H27" />
    <path d="M5 16 H16 V5" strokeDasharray="2.5 2" strokeWidth={1.1} />
  </S>
)

export const IcExplode = (p: P) => (
  <S {...p}>
    <path d="M13 13 L6 6 M19 13 L26 6 M13 19 L6 26 M19 19 L26 26" />
    <rect x={12.5} y={12.5} width={7} height={7} />
  </S>
)

export const IcArray = (p: P) => (
  <S {...p}>
    {[6, 14, 22].map((x) =>
      [6, 14, 22].map((y) => <rect key={`${x}-${y}`} x={x} y={y} width={5} height={5} />),
    )}
  </S>
)

export const IcBreak = (p: P) => (
  <S {...p}>
    <path d="M4 16 H12 M20 16 H28" />
    <path d="M14 10 L18 22" strokeWidth={1.1} strokeDasharray="2 2" />
  </S>
)

export const IcJoin = (p: P) => (
  <S {...p}>
    <path d="M4 16 H14 M18 16 H28" />
    <path d="M14 12 V20 M18 12 V20" strokeWidth={1.1} />
  </S>
)

export const IcMatch = (p: P) => (
  <S {...p}>
    <path d="M6 26 L14 8 L18 18" />
    <path d="M20 22 L26 6 M22 26 H28" strokeWidth={1.2} />
  </S>
)

// ── 주석 ────────────────────────────────────────────
export const IcDim = (p: P) => (
  <S {...p}>
    <path d="M4 12 V24 M28 12 V24" strokeWidth={1.1} />
    <path d="M4 18 H28" />
    <path d="M8 15 L4 18 L8 21 M24 15 L28 18 L24 21" strokeWidth={1.2} />
    <path d="M12 10 H20" strokeWidth={1.1} />
  </S>
)

export const IcLeader = (p: P) => (
  <S {...p}>
    <path d="M5 26 L15 14 H27" />
    <path d="M5 26 L9 24 L8 21 Z" fill="currentColor" stroke="none" />
    <path d="M17 9 H27" strokeWidth={1.1} />
  </S>
)

export const IcRevcloud = (p: P) => (
  <S {...p}>
    <path d="M7 20 a3.4 3.4 0 0 1 3-5 a3.4 3.4 0 0 1 5-3 a3.4 3.4 0 0 1 5 1 a3.4 3.4 0 0 1 4 4 a3.4 3.4 0 0 1-1 5 a3.4 3.4 0 0 1-5 2 a3.4 3.4 0 0 1-5 0 a3.4 3.4 0 0 1-6-4 Z" />
  </S>
)

export const IcTable = (p: P) => (
  <S {...p}>
    <rect x={4.5} y={6.5} width={23} height={19} />
    <path d="M4.5 12.5 H27.5 M4.5 19 H27.5 M12 6.5 V25.5 M20 6.5 V25.5" strokeWidth={1.1} />
  </S>
)

// ── 도면층·특성 ──────────────────────────────────────
export const IcLayer = (p: P) => (
  <S {...p}>
    <path d="M16 4 L29 11 L16 18 L3 11 Z" />
    <path d="M3 16 L16 23 L29 16" strokeWidth={1.1} />
    <path d="M3 21 L16 28 L29 21" strokeWidth={1.1} />
  </S>
)

export const IcProps = (p: P) => (
  <S {...p}>
    <rect x={5.5} y={4.5} width={21} height={23} />
    <path d="M5.5 10.5 H26.5" strokeWidth={1.1} />
    <path d="M9 15 H15 M18 15 H24 M9 20 H15 M18 20 H24" strokeWidth={1.1} />
  </S>
)

export const IcBlock = (p: P) => (
  <S {...p}>
    <path d="M16 4 L27 10 V22 L16 28 L5 22 V10 Z" />
    <path d="M5 10 L16 16 L27 10 M16 16 V28" strokeWidth={1.1} />
  </S>
)

// ── 조회 ────────────────────────────────────────────
export const IcDist = (p: P) => (
  <S {...p}>
    <path d="M5 24 L27 8" />
    <path d="M5 20 L5 28 M27 4 L27 12" strokeWidth={1.1} />
    <Node x={5} y={24} />
    <Node x={27} y={8} />
  </S>
)

export const IcArea = (p: P) => (
  <S {...p}>
    <path d="M5 25 L9 8 L23 5 L27 22 Z" />
    <path d="M12 18 H21" strokeWidth={1.1} />
  </S>
)

export const IcList = (p: P) => (
  <S {...p}>
    <path d="M6 9 H26 M6 16 H26 M6 23 H26" />
    <circle cx={3.5} cy={9} r={1.2} fill="currentColor" stroke="none" />
    <circle cx={3.5} cy={16} r={1.2} fill="currentColor" stroke="none" />
    <circle cx={3.5} cy={23} r={1.2} fill="currentColor" stroke="none" />
  </S>
)

export const IcCount = (p: P) => (
  <S {...p}>
    <rect x={4.5} y={4.5} width={10} height={10} />
    <rect x={17.5} y={4.5} width={10} height={10} />
    <rect x={4.5} y={17.5} width={10} height={10} />
    <path d="M18 22 H27 M22.5 17.5 V27" strokeWidth={1.3} />
  </S>
)

// ── 파일·뷰 ─────────────────────────────────────────
export const IcOpen = (p: P) => (
  <S {...p}>
    <path d="M4 25 V8 H13 L16 11 H27 V25 Z" />
    <path d="M4 25 L9 15 H29 L25 25 Z" />
  </S>
)

export const IcSave = (p: P) => (
  <S {...p}>
    <path d="M5 5 H23 L27 9 V27 H5 Z" />
    <path d="M10 5 V13 H21 V5" strokeWidth={1.1} />
    <rect x={10} y={18} width={11} height={9} strokeWidth={1.1} />
  </S>
)

export const IcPlot = (p: P) => (
  <S {...p}>
    <path d="M9 12 V5 H23 V12" />
    <rect x={4.5} y={12.5} width={23} height={10} />
    <path d="M9 20 H23 V28 H9 Z" strokeWidth={1.1} />
  </S>
)

export const IcZoomExtents = (p: P) => (
  <S {...p}>
    <path d="M4 10 V4 H10 M22 4 H28 V10 M28 22 V28 H22 M10 28 H4 V22" />
    <rect x={11.5} y={11.5} width={9} height={9} strokeWidth={1.1} />
  </S>
)

export const IcPan = (p: P) => (
  <S {...p}>
    <path d="M11 17 V8.5 a2 2 0 0 1 4 0 V15 V7 a2 2 0 0 1 4 0 V15 V9.5 a2 2 0 0 1 4 0 V16 a2 2 0 0 1 4 0 V21 a7 7 0 0 1-7 7 h-3 a7 7 0 0 1-6-4 L7 19 a2 2 0 0 1 4-2 Z" />
  </S>
)

export const IcUndoBig = (p: P) => (
  <S {...p}>
    <path d="M8 14 H20 a7 7 0 0 1 0 14 H12" />
    <path d="M13 8 L7 14 L13 20" />
  </S>
)

export const IcRedoBig = (p: P) => (
  <S {...p}>
    <path d="M24 14 H12 a7 7 0 0 0 0 14 H20" />
    <path d="M19 8 L25 14 L19 20" />
  </S>
)

// ── GXPAI 전용 ──────────────────────────────────────
export const IcInspect = (p: P) => (
  <S {...p}>
    <circle cx={14} cy={14} r={9} />
    <path d="M21 21 L28 28" strokeWidth={2} />
    <path d="M10 14 L13 17 L19 10" strokeWidth={1.6} />
  </S>
)

export const IcLaw = (p: P) => (
  <S {...p}>
    <path d="M16 4 V26" />
    <path d="M6 10 H26" />
    <path d="M6 10 L3 19 h6 Z M26 10 L23 19 h6 Z" strokeWidth={1.1} />
    <path d="M9 28 H23" />
  </S>
)

export const IcRevision = (p: P) => (
  <S {...p}>
    <rect x={4.5} y={5.5} width={11} height={21} strokeDasharray="3 2" />
    <rect x={17.5} y={5.5} width={10} height={21} />
    <path d="M20 12 L23 15 L26 9" strokeWidth={1.3} />
  </S>
)

export const IcExportDxf = (p: P) => (
  <S {...p}>
    <path d="M6 4 H19 L26 11 V28 H6 Z" />
    <path d="M19 4 V11 H26" strokeWidth={1.1} />
    <path d="M11 22 L16 17 L21 22" strokeWidth={1.3} />
    <path d="M16 17 V27" strokeWidth={1.3} />
  </S>
)
