export type ViewMode = 'review' | 'sheet' | 'model' | 'iso'

export const VIEW_MODES: { id: ViewMode; label: string; hint: string }[] = [
  { id: 'review', label: '리뷰', hint: '검수용 간소화 화면' },
  { id: 'sheet', label: '도면', hint: '출력 도면 (1:100 · A1)' },
  { id: 'model', label: '작업', hint: 'CAD 작업화면 (모형 공간)' },
  { id: 'iso', label: '3D', hint: '등각 미리보기' },
]

export function ModeSwitcher({
  mode,
  onMode,
}: {
  mode: ViewMode
  onMode: (m: ViewMode) => void
}) {
  return (
    <>
      {VIEW_MODES.map((m) => (
        <button
          key={m.id}
          className={`seg${mode === m.id ? ' on' : ''}`}
          onClick={() => onMode(m.id)}
          title={m.hint}
        >
          {m.label}
        </button>
      ))}
    </>
  )
}
