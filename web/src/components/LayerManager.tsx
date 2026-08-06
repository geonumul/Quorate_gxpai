import { useMemo, useState } from 'react'
import type { LayerState } from './LayerControl'

/**
 * 도면층 특성 관리자 (LAYER · LA).
 *
 * ★콤보로는 부족하다.
 *   콤보는 "지금 어디에 그릴지" 를 고르는 물건이다.
 *   도면 전체의 도면층을 훑고, 정렬하고, 검색하고, 여러 개를 한꺼번에 끄는 건
 *   표가 있어야 된다. 남의 도면은 도면층이 160종을 넘기도 한다.
 *
 * ★개수를 같이 보여준다.
 *   오토캐드 기본 표에는 없지만 검수에서는 이게 제일 중요하다.
 *   "이 레이어에 객체가 몇 개인가" 를 알아야 어느 레이어가 본체인지 안다.
 *   실측에서 전기 레이어 하나가 53만 개였고 그걸 모르고 벽으로 쓴 적이 있다.
 */

type SortKey = 'name' | 'count'

export function LayerManager({
  layers,
  counts,
  current,
  onCurrent,
  onToggle,
  onToggleMany,
  onClose,
}: {
  layers: LayerState[]
  /** 도면층별 객체 수 */
  counts: Map<string, number>
  current: string
  onCurrent: (n: string) => void
  onToggle: (n: string, key: 'on' | 'frozen' | 'locked') => void
  /** 보이는 것 전부에 같은 손질 */
  onToggleMany: (names: string[], key: 'on' | 'frozen' | 'locked', value: boolean) => void
  onClose: () => void
}) {
  const [q, setQ] = useState('')
  const [sort, setSort] = useState<SortKey>('count')
  const [onlyUsed, setOnlyUsed] = useState(false)

  const rows = useMemo(() => {
    const kw = q.trim().toLowerCase()
    let r = layers.filter((l) => !kw || l.name.toLowerCase().includes(kw))
    if (onlyUsed) r = r.filter((l) => (counts.get(l.name) ?? 0) > 0)
    r = [...r].sort((a, b) =>
      sort === 'count'
        ? (counts.get(b.name) ?? 0) - (counts.get(a.name) ?? 0)
        : a.name.localeCompare(b.name, 'ko'),
    )
    return r
  }, [layers, q, sort, onlyUsed, counts])

  const names = rows.map((r) => r.name)
  const allOn = rows.every((r) => r.on)

  return (
    <div className="modal layman-wrap" onPointerDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="layman">
        <div className="layman-head">
          <span>도면층 특성 관리자</span>
          <button onClick={onClose}>✕</button>
        </div>

        <div className="layman-bar">
          <input
            className="layman-q"
            placeholder="도면층 이름 검색"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            spellCheck={false}
          />
          <label className="layman-chk">
            <input type="checkbox" checked={onlyUsed} onChange={(e) => setOnlyUsed(e.target.checked)} />
            쓰이는 것만
          </label>
          <span className="layman-spring" />
          <button onClick={() => onToggleMany(names, 'on', !allOn)}>
            {allOn ? '보이는 것 모두 끄기' : '보이는 것 모두 켜기'}
          </button>
          <span className="layman-count">
            {rows.length} / {layers.length}
          </span>
        </div>

        <div className="layman-table">
          <div className="layman-row layman-th">
            <span className="c-st">상태</span>
            <button className="c-nm" onClick={() => setSort('name')}>
              이름 {sort === 'name' ? '▾' : ''}
            </button>
            <span className="c-ic">켜기</span>
            <span className="c-ic">동결</span>
            <span className="c-ic">잠금</span>
            <span className="c-co">색상</span>
            <button className="c-ct" onClick={() => setSort('count')}>
              객체 {sort === 'count' ? '▾' : ''}
            </button>
          </div>

          <div className="layman-body">
            {rows.map((l) => {
              const n = counts.get(l.name) ?? 0
              return (
                <div
                  className={`layman-row${l.name === current ? ' cur' : ''}`}
                  key={l.name}
                  onDoubleClick={() => onCurrent(l.name)}
                  title="두 번 누르면 현재 도면층이 된다"
                >
                  <span className="c-st">{l.name === current ? '✔' : ''}</span>
                  <span className="c-nm">{l.name}</span>
                  <button className="c-ic" onClick={() => onToggle(l.name, 'on')}>
                    {l.on ? '💡' : '·'}
                  </button>
                  <button className="c-ic" onClick={() => onToggle(l.name, 'frozen')}>
                    {l.frozen ? '❄' : '·'}
                  </button>
                  <button className="c-ic" onClick={() => onToggle(l.name, 'locked')}>
                    {l.locked ? '🔒' : '·'}
                  </button>
                  <span className="c-co">
                    <i style={{ background: l.color }} />
                  </span>
                  <span className={`c-ct${n === 0 ? ' zero' : ''}`}>{n.toLocaleString()}</span>
                </div>
              )
            })}
            {rows.length === 0 && <div className="layman-empty">해당하는 도면층이 없다.</div>}
          </div>
        </div>

        <div className="layman-foot">
          객체 수가 0 인 도면층은 도면에 아무것도 없다는 뜻이다. 지워도 되는지는 발주처 확인 대상이다.
        </div>
      </div>
    </div>
  )
}
