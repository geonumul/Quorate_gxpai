import { useEffect, useRef, useState } from 'react'

/**
 * 도면층 콤보. 오토캐드 홈 탭 도면층 패널 맨 위에 있는 그것이다.
 *
 * ★목록을 펴면 줄마다 아이콘 네 개가 붙는다.
 *   전구(켜기/끄기) · 해(동결) · 자물쇠(잠금) · 색 네모.
 *   이 아이콘들을 **목록을 닫지 않고** 누를 수 있어야 한다.
 *   레이어를 끄려고 열었는데 클릭하면 목록이 닫히고 그 레이어가 현재 레이어가 되면
 *   쓸 수가 없다. 오토캐드가 그렇게 안 하는 이유다.
 *
 * ★현재 도면층은 "앞으로 그릴 것이 놓일 곳"이다.
 *   선택한 객체를 옮기는 게 아니다. 둘을 헷갈리면 도면이 망가진다.
 *   그래서 선택이 있을 때는 콤보 밑에 그 사실을 적어 준다.
 */

export type LayerState = {
  name: string
  color: string
  on: boolean
  frozen: boolean
  locked: boolean
}

const ico = (d: string, on: boolean, alt?: string) => (
  <svg viewBox="0 0 16 16" width={13} height={13} fill="none" stroke={on ? '#e8c56a' : '#6d747c'} strokeWidth={1.3}>
    <path d={on ? d : (alt ?? d)} />
  </svg>
)

const BULB_ON = 'M8 2a4 4 0 0 0-2.5 7.1V11h5V9.1A4 4 0 0 0 8 2M6.5 13h3'
const SUN = 'M8 5.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0-5M8 1.5v2M8 12.5v2M1.5 8h2M12.5 8h2'
const SNOW = 'M8 2v12M3 5l10 6M13 5L3 11'
const LOCK_OPEN = 'M5 7.5h6v5H5zM6.5 7.5V5a1.5 1.5 0 0 1 3 0'
const LOCK_SHUT = 'M5 7.5h6v5H5zM6.5 7.5V5.5a1.5 1.5 0 0 1 3 0v2'

export function LayerControl({
  layers,
  current,
  onCurrent,
  onToggle,
  selCount,
  onMoveSelection,
}: {
  layers: LayerState[]
  current: string
  onCurrent: (name: string) => void
  onToggle: (name: string, key: 'on' | 'frozen' | 'locked') => void
  selCount: number
  onMoveSelection: (name: string) => void
}) {
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    const away = (e: MouseEvent) => {
      if (!ref.current?.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('pointerdown', away, true)
    return () => document.removeEventListener('pointerdown', away, true)
  }, [open])

  const cur = layers.find((l) => l.name === current) ?? layers[0]

  return (
    <div className="laycombo" ref={ref}>
      <button className="laycombo-btn" onClick={() => setOpen((v) => !v)} title="현재 도면층">
        <i className="sw" style={{ background: cur?.color ?? '#fff' }} />
        <span>{cur?.name ?? '0'}</span>
        <em>▾</em>
      </button>

      {selCount > 0 && (
        <button
          className="laycombo-move"
          title={`선택한 ${selCount}개를 현재 도면층으로 옮긴다`}
          onClick={() => onMoveSelection(current)}
        >
          선택 {selCount}개를 여기로
        </button>
      )}

      {open && (
        <div className="laycombo-list">
          {layers.map((l) => (
            <div className={`layrow${l.name === current ? ' on' : ''}`} key={l.name}>
              {/* 아이콘은 목록을 닫지 않는다. 여기서 여러 개를 연달아 끄고 켠다. */}
              <button
                className="layico"
                title={l.on ? '켜짐' : '꺼짐'}
                onClick={(e) => {
                  e.stopPropagation()
                  onToggle(l.name, 'on')
                }}
              >
                {ico(BULB_ON, l.on)}
              </button>
              <button
                className="layico"
                title={l.frozen ? '동결됨' : '동결 안 됨'}
                onClick={(e) => {
                  e.stopPropagation()
                  onToggle(l.name, 'frozen')
                }}
              >
                {ico(l.frozen ? SNOW : SUN, !l.frozen)}
              </button>
              <button
                className="layico"
                title={l.locked ? '잠김' : '안 잠김'}
                onClick={(e) => {
                  e.stopPropagation()
                  onToggle(l.name, 'locked')
                }}
              >
                {ico(l.locked ? LOCK_SHUT : LOCK_OPEN, l.locked)}
              </button>
              <i className="sw" style={{ background: l.color }} />
              <button
                className="layname"
                onClick={() => {
                  onCurrent(l.name)
                  setOpen(false)
                }}
              >
                {l.name}
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
