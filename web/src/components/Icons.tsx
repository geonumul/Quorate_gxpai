// 외부 아이콘 패키지 없이 쓰는 최소 스트로크 아이콘 세트.
interface P {
  size?: number
}

const base = (size: number) => ({
  width: size,
  height: size,
  viewBox: '0 0 24 24',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 1.7,
  strokeLinecap: 'round' as const,
  strokeLinejoin: 'round' as const,
})

export const IconUndo = ({ size = 17 }: P) => (
  <svg {...base(size)}>
    <path d="M9 14 4 9l5-5" />
    <path d="M4 9h10a6 6 0 0 1 0 12h-3" />
  </svg>
)

export const IconRedo = ({ size = 17 }: P) => (
  <svg {...base(size)}>
    <path d="m15 14 5-5-5-5" />
    <path d="M20 9H10a6 6 0 0 0 0 12h3" />
  </svg>
)

export const IconCursor = ({ size = 17 }: P) => (
  <svg {...base(size)}>
    <path d="m4 3 7 17 2.5-6.5L20 11z" />
  </svg>
)

export const IconHand = ({ size = 17 }: P) => (
  <svg {...base(size)}>
    <path d="M10 11V5a1.5 1.5 0 0 1 3 0v6" />
    <path d="M13 11V4a1.5 1.5 0 0 1 3 0v7" />
    <path d="M16 11V6a1.5 1.5 0 0 1 3 0v8a7 7 0 0 1-7 7h-1a7 7 0 0 1-7-7v-2a1.5 1.5 0 0 1 3 0" />
    <path d="M7 13V6.5a1.5 1.5 0 0 1 3 0V11" />
  </svg>
)

export const IconRuler = ({ size = 17 }: P) => (
  <svg {...base(size)}>
    <rect x="2" y="8" width="20" height="8" rx="1.5" />
    <path d="M6 8v3M10 8v4M14 8v3M18 8v4" />
  </svg>
)

export const IconComment = ({ size = 17 }: P) => (
  <svg {...base(size)}>
    <path d="M21 12a8 8 0 0 1-8 8H8l-5 3 1.5-4.5A8 8 0 1 1 21 12z" />
  </svg>
)

export const IconSearch = ({ size = 14 }: P) => (
  <svg {...base(size)}>
    <circle cx="11" cy="11" r="7" />
    <path d="m20 20-3.5-3.5" />
  </svg>
)

export const IconChevronLeft = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <path d="m14 6-6 6 6 6" />
  </svg>
)

export const IconChevronRight = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <path d="m10 6 6 6-6 6" />
  </svg>
)

export const IconPlus = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <path d="M12 5v14M5 12h14" />
  </svg>
)

export const IconMinus = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <path d="M5 12h14" />
  </svg>
)

export const IconFit = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" />
  </svg>
)

export const IconAlert = ({ size = 14 }: P) => (
  <svg {...base(size)}>
    <path d="M12 4 2.5 20h19z" />
    <path d="M12 10v4M12 17.5v.01" />
  </svg>
)

export const IconBook = ({ size = 12 }: P) => (
  <svg {...base(size)}>
    <path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5z" />
  </svg>
)

export const IconExport = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <path d="M12 3v11" />
    <path d="m8 7 4-4 4 4" />
    <path d="M4 15v3.5A2.5 2.5 0 0 0 6.5 21h11a2.5 2.5 0 0 0 2.5-2.5V15" />
  </svg>
)

export const IconCheck = ({ size = 12 }: P) => (
  <svg {...base(size)} strokeWidth={2.6}>
    <path d="m5 12.5 4.5 4.5L19 7" />
  </svg>
)

export const IconTrash = ({ size = 14 }: P) => (
  <svg {...base(size)}>
    <path d="M4 7h16M9 7V5h6v2M6 7l1 13h10l1-13" />
  </svg>
)

export const IconLayers = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <path d="m12 3 9 5-9 5-9-5z" />
    <path d="m3 13 9 5 9-5" />
  </svg>
)
