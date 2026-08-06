import { useEffect, useState, type ReactNode } from 'react'

/**
 * 접었다 펼 수 있는 좌상단 떠 있는 상자.
 *
 * ★도면 위에 늘 떠 있는 상자는 도면을 가린다.
 *   범례·CTB 목록은 한 번 정하고 나면 계속 볼 일이 없는데,
 *   왼쪽 위는 하필 도곽 제목과 첫 실이 있는 자리다.
 *   그래서 접을 수 있어야 한다. 지울 수는 없다. 색이 무슨 뜻인지 다시 봐야 할 때가 온다.
 *
 * ★접힌 상태를 기억한다.
 *   접었는데 모드를 바꿨다 돌아올 때마다 다시 펴져 있으면 접는 뜻이 없다.
 *   localStorage 에 두어 새로고침해도 남게 한다.
 *
 * ★접어도 제목은 남긴다.
 *   완전히 사라지면 다시 펴는 방법을 못 찾는다.
 *   접힌 상태는 제목만 있는 작은 알약 모양이 되고, 누르면 도로 펴진다.
 */

export function HudPanel({
  id,
  title,
  className = '',
  defaultOpen = true,
  children,
}: {
  /** 접힘 상태를 기억할 열쇠. 상자마다 달라야 한다. */
  id: string
  title: string
  className?: string
  defaultOpen?: boolean
  children: ReactNode
}) {
  const key = `gxpai.hud.${id}`
  const [open, setOpen] = useState(() => {
    try {
      const v = localStorage.getItem(key)
      return v === null ? defaultOpen : v === '1'
    } catch {
      return defaultOpen
    }
  })

  useEffect(() => {
    try {
      localStorage.setItem(key, open ? '1' : '0')
    } catch {
      // 사파리 비공개 모드 등에서 막힐 수 있다. 못 적어도 동작에는 지장이 없다.
    }
  }, [key, open])

  return (
    <div className={`hud hud-legend hudp${open ? '' : ' folded'} ${className}`}>
      <button className="hudp-head" onClick={() => setOpen((v) => !v)} title={open ? '접기' : '펴기'}>
        <span className="hudp-caret">{open ? '▾' : '▸'}</span>
        <span className="hudp-title">{title}</span>
      </button>
      {open && <div className="hudp-body">{children}</div>}
    </div>
  )
}
