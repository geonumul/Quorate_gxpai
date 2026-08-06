import { useEffect, useRef } from 'react'

/**
 * 우클릭 상황별 메뉴.
 *
 * ★오토캐드에서 우클릭은 상황마다 다른 메뉴를 낸다. 세 가지다.
 *   1. 명령이 돌고 있을 때  → 그 명령의 옵션 + 확인 + 취소
 *   2. 객체가 선택돼 있을 때 → 편집 메뉴 (이동·복사·축척·회전·지우기·특성)
 *   3. 아무것도 없을 때     → 기본 메뉴 (반복·최근입력·클립보드·줌·옵션)
 *
 * ★그냥 Enter 로 처리하면 안 된다.
 *   전에는 우클릭이 무조건 Enter 였다. 그러면 명령 옵션을 마우스로 고를 수 없다.
 *   오토캐드 쓰던 사람은 TRIM 중에 우클릭해서 "울타리" 를 고른다.
 *   그 길이 막혀 있으면 명령행에 F 를 타이핑해야 하고, 그때 "이건 캐드가 아니네" 가 된다.
 *
 * ★첫 항목은 늘 확인이다.
 *   우클릭 후 바로 왼쪽 클릭이면 Enter 와 같은 손동작이 되게. 손에 밴 흐름을 안 끊는다.
 */

export type MenuItem =
  | { kind: 'item'; label: string; hint?: string; run: () => void; disabled?: boolean }
  | { kind: 'sep' }

export function ContextMenu({
  at,
  items,
  onClose,
}: {
  at: [number, number]
  items: MenuItem[]
  onClose: () => void
}) {
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const away = (e: MouseEvent) => {
      if (!ref.current?.contains(e.target as Node)) onClose()
    }
    const esc = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    // 캡처 단계에서 잡는다. 캔버스가 먼저 클릭을 먹으면 메뉴가 안 닫힌다.
    document.addEventListener('pointerdown', away, true)
    document.addEventListener('keydown', esc, true)
    return () => {
      document.removeEventListener('pointerdown', away, true)
      document.removeEventListener('keydown', esc, true)
    }
  }, [onClose])

  // 화면 밖으로 나가지 않게 민다
  const style: React.CSSProperties = {
    left: Math.min(at[0], window.innerWidth - 210),
    top: Math.min(at[1], window.innerHeight - items.length * 23 - 16),
  }

  return (
    <div className="ctxmenu" style={style} ref={ref} onContextMenu={(e) => e.preventDefault()}>
      {items.map((it, i) =>
        it.kind === 'sep' ? (
          <div className="ctx-sep" key={i} />
        ) : (
          <button
            key={i}
            className="ctx-item"
            disabled={it.disabled}
            onClick={() => {
              onClose()
              it.run()
            }}
          >
            <span>{it.label}</span>
            {it.hint && <i>{it.hint}</i>}
          </button>
        ),
      )}
    </div>
  )
}
