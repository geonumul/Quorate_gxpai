import { useEffect, useRef, useState } from 'react'

/**
 * 리본 확장 툴팁.
 *
 * ★오토캐드 툴팁은 두 단으로 열린다.
 *   버튼에 커서를 얹으면 먼저 작은 툴팁(이름 + 단축키)이 뜨고,
 *   그대로 더 두면 아래로 늘어나면서 긴 설명과 그림이 붙는다.
 *   이 "두 번째 단" 이 오토캐드 특유의 인상이다. 브라우저 기본 title 로는 절대 안 나온다.
 *
 * ★그래서 title 속성을 버리고 직접 그린다.
 *   기본 title 은 모양을 못 바꾸고, 뜨는 시점도 못 정하고, 줄바꿈도 안 된다.
 *
 * ★설명은 "이 명령이 무엇을 하는가" 를 한 문장으로 쓴다.
 *   이름을 다시 적는 툴팁은 없느니만 못하다. "선: 선을 그립니다" 같은 것.
 */

export type TipInfo = {
  title: string
  /** 단축키. 명령행에 치는 별칭 */
  key?: string
  /** 한 문장 설명 */
  desc?: string
  /** 더 두면 나오는 긴 설명 */
  more?: string
}

export function useRibbonTip() {
  const [tip, setTip] = useState<{ info: TipInfo; at: [number, number] } | null>(null)
  const [expanded, setExpanded] = useState(false)
  const timer = useRef<number>()
  const grow = useRef<number>()

  const show = (info: TipInfo, el: HTMLElement) => {
    window.clearTimeout(timer.current)
    window.clearTimeout(grow.current)
    const r = el.getBoundingClientRect()
    // 오토캐드는 0.5초쯤 뒤에 뜬다. 바로 뜨면 마우스가 지나갈 때마다 번쩍인다.
    timer.current = window.setTimeout(() => {
      setTip({ info, at: [r.left, r.bottom + 4] })
      setExpanded(false)
      // 그 상태로 더 두면 두 번째 단이 열린다
      grow.current = window.setTimeout(() => setExpanded(true), 1100)
    }, 500)
  }

  const hide = () => {
    window.clearTimeout(timer.current)
    window.clearTimeout(grow.current)
    setTip(null)
    setExpanded(false)
  }

  useEffect(() => () => {
    window.clearTimeout(timer.current)
    window.clearTimeout(grow.current)
  }, [])

  const node = tip ? (
    <div
      className="rtip"
      style={{
        left: Math.min(tip.at[0], window.innerWidth - 300),
        top: tip.at[1],
      }}
    >
      <div className="rtip-head">
        <b>{tip.info.title}</b>
        {tip.info.key && <kbd>{tip.info.key}</kbd>}
      </div>
      {tip.info.desc && <div className="rtip-desc">{tip.info.desc}</div>}
      {expanded && tip.info.more && (
        <>
          <div className="rtip-rule" />
          <div className="rtip-more">{tip.info.more}</div>
        </>
      )}
      {!expanded && tip.info.more && (
        <div className="rtip-hint">더 보려면 그대로 두세요</div>
      )}
    </div>
  ) : null

  return { show, hide, node }
}
