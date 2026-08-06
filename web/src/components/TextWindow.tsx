import { useEffect, useRef } from 'react'

/**
 * F2 문자 윈도우 (AutoCAD Text Window).
 *
 * ★명령행은 몇 줄만 보인다. 검수 결과처럼 수십 줄이 나오면 위로 흘러가 버린다.
 *   오토캐드는 그래서 F2 로 이력 전체를 담은 별도 창을 연다.
 *   전에는 F2 가 명령행 줄 수만 늘렸는데, 그건 같은 문제를 조금 미루는 것일 뿐이다.
 *
 * ★복사할 수 있어야 한다.
 *   실사 대응 문서에 붙여 넣으려고 여는 경우가 대부분이다.
 *   그래서 글자를 고를 수 있게 두고 전체 복사 버튼도 둔다.
 */

export function TextWindow({ log, onClose }: { log: string[]; onClose: () => void }) {
  const bodyRef = useRef<HTMLDivElement>(null)

  // 열면 맨 아래(최근)로 간다. 방금 한 일을 보려고 여는 창이다.
  useEffect(() => {
    const el = bodyRef.current
    if (el) el.scrollTop = el.scrollHeight
  }, [log])

  useEffect(() => {
    const esc = (e: KeyboardEvent) => {
      if (e.key === 'Escape' || e.key === 'F2') {
        e.preventDefault()
        onClose()
      }
    }
    document.addEventListener('keydown', esc, true)
    return () => document.removeEventListener('keydown', esc, true)
  }, [onClose])

  return (
    <div className="textwin">
      <div className="textwin-head">
        <span>GXPAI 문자 윈도우</span>
        <button
          onClick={() => void navigator.clipboard?.writeText(log.join('\n'))}
          title="전체를 클립보드로"
        >
          복사
        </button>
        <button onClick={onClose} title="닫기 (F2 또는 Esc)">
          ✕
        </button>
      </div>
      <div className="textwin-body" ref={bodyRef}>
        {log.map((l, i) => (
          <div key={i} className={l.startsWith('명령:') ? 'tw-cmd' : undefined}>
            {l || ' '}
          </div>
        ))}
      </div>
    </div>
  )
}
