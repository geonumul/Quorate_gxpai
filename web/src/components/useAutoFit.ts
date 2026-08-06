import { useEffect, useState, type RefObject } from 'react'

/**
 * 가로 한 줄 도구막대를 창 폭에 맞춰 단계적으로 줄인다.
 *
 * ★미디어 쿼리로 하면 안 되는 이유
 *   같은 1280px 라도 시설 이름이 길면 넘치고 짧으면 남는다.
 *   화면 폭이 아니라 **내용 폭**을 재야 맞다.
 *
 * ★진짜로 넘치는지 재서 단계를 올린다
 *   scrollWidth 가 clientWidth 보다 크면 넘친 것이다. 한 단계 줄이고 다시 잰다.
 *   줄일수록 정보가 사라지므로 필요한 만큼만 줄인다.
 *
 * ★줄였다 폈다 떨리는 것을 막는다
 *   딱 맞는 지점에서는 한 단계 줄이면 자리가 남고, 그러면 도로 펴고, 또 넘치고를
 *   무한히 반복한다. 그래서 **펼 때는 여유가 넉넉할 때만** 편다(이력 현상).
 */
export function useAutoFit(ref: RefObject<HTMLElement>, maxLevel: number) {
  const [level, setLevel] = useState(0)

  useEffect(() => {
    const el = ref.current
    if (!el) return

    let raf = 0
    const measure = () => {
      cancelAnimationFrame(raf)
      raf = requestAnimationFrame(() => {
        setLevel((cur) => {
          const over = el.scrollWidth - el.clientWidth
          if (over > 1 && cur < maxLevel) return cur + 1
          // 되돌릴 때는 여유가 확실할 때만. 안 그러면 한 칸씩 떨린다.
          if (over <= 0 && el.clientWidth - el.scrollWidth > 96 && cur > 0) return cur - 1
          return cur
        })
      })
    }

    const ro = new ResizeObserver(measure)
    ro.observe(el)
    // 자식이 바뀌어도(시설 이름 변경 등) 다시 잰다
    const mo = new MutationObserver(measure)
    mo.observe(el, { childList: true, subtree: true, characterData: true })
    measure()

    return () => {
      cancelAnimationFrame(raf)
      ro.disconnect()
      mo.disconnect()
    }
  }, [ref, maxLevel])

  // 단계가 바뀌면 폭이 달라지므로 한 번 더 재게 한다
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const id = requestAnimationFrame(() => {
      const over = el.scrollWidth - el.clientWidth
      if (over > 1) setLevel((c) => (c < maxLevel ? c + 1 : c))
    })
    return () => cancelAnimationFrame(id)
  }, [level, ref, maxLevel])

  return level
}
