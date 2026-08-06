import { useEffect, useState } from 'react'

/**
 * 처음 들어온 사람에게 단축키가 있다는 사실만 알린다.
 *
 * 도움말을 만들어 둬도 있는 줄 모르면 없는 것과 같다.
 * 그래서 첫 방문에 한 번만 띄우고, 닫으면 다시 안 나온다.
 * 자동으로 도움말을 열어버리면 방해가 되니 알리기만 한다.
 */
const KEY = 'gxpai.tipSeen'

export function FirstRunTip({ onOpen }: { onOpen: () => void }) {
  const [show, setShow] = useState(false)

  useEffect(() => {
    if (localStorage.getItem(KEY) === '1') return
    const t = setTimeout(() => setShow(true), 900)
    return () => clearTimeout(t)
  }, [])

  const dismiss = () => {
    localStorage.setItem(KEY, '1')
    setShow(false)
  }

  if (!show) return null

  return (
    <div className="tip">
      <div className="tip-body">
        <b>단축키로 훨씬 빠르게 쓸 수 있다</b>
        <span>
          <kbd>F1</kbd> 을 누르면 전체 목록이 나온다. 키를 눌러보면 해당 줄에 불이 들어온다.
        </span>
      </div>
      <button
        className="btn btn-primary"
        onClick={() => {
          dismiss()
          onOpen()
        }}
      >
        보기
      </button>
      <button className="tip-x" onClick={dismiss} title="다시 보지 않기">
        ✕
      </button>
    </div>
  )
}
