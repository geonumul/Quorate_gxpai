import { useMemo, useState } from 'react'
import { FLOORS, GRADE_STYLE, type FloorId, type Room } from '../data/demoPlan'
import { IconCheck, IconChevronLeft, IconChevronRight, IconLayers, IconSearch } from './Icons'

export interface LayerState {
  rooms: boolean
  labels: boolean
  area: boolean
  gradeColor: boolean
  doors: boolean
  pressure: boolean
  dims: boolean
  violations: boolean
}

export const LAYER_LABELS: { key: keyof LayerState; label: string }[] = [
  { key: 'rooms', label: '실 경계' },
  { key: 'labels', label: '실명 · 실번호' },
  { key: 'area', label: '면적 표기' },
  { key: 'gradeColor', label: '청정등급 색상' },
  { key: 'doors', label: '문 · 인터락' },
  { key: 'pressure', label: '차압 화살표' },
  { key: 'dims', label: '치수선' },
  { key: 'violations', label: '검수 지적' },
]

interface Props {
  open: boolean
  onToggle: () => void
  floor: FloorId
  onFloor: (f: FloorId) => void
  rooms: Room[]
  selectedId: string | null
  onSelect: (id: string) => void
  layers: LayerState
  onLayer: (k: keyof LayerState) => void
  violationRoomNos: Set<string>
}

export function LeftPanel({
  open,
  onToggle,
  floor,
  onFloor,
  rooms,
  selectedId,
  onSelect,
  layers,
  onLayer,
  violationRoomNos,
}: Props) {
  const [q, setQ] = useState('')

  const filtered = useMemo(() => {
    const k = q.trim()
    if (!k) return rooms
    return rooms.filter((r) => r.name.includes(k) || r.no.includes(k))
  }, [rooms, q])

  if (!open) {
    return (
      <aside className="panel">
        <div className="rail">
          <button className="icon-btn" onClick={onToggle} title="패널 열기">
            <IconChevronRight />
          </button>
          <IconLayers />
          <span className="rail-label">도면 구성</span>
        </div>
      </aside>
    )
  }

  return (
    <aside className="panel">
      <div className="panel-head">
        <h2>도면 구성</h2>
        <div className="spacer" />
        <button className="icon-btn" onClick={onToggle} title="패널 접기">
          <IconChevronLeft />
        </button>
      </div>

      <div className="panel-body">
        <div className="block">
          <div className="block-head">
            <h3>층</h3>
          </div>
          {FLOORS.map((f) => (
            <button
              key={f.id}
              className={`floor${floor === f.id ? ' on' : ''}`}
              onClick={() => onFloor(f.id)}
            >
              <span className="floor-tag">{f.id}</span>
              <span className="floor-meta">
                <b>{f.label}</b>
                <span>{f.note}</span>
              </span>
            </button>
          ))}
        </div>

        <div className="block">
          <div className="block-head">
            <h3>레이어</h3>
            <em>
              {LAYER_LABELS.filter((l) => layers[l.key]).length} / {LAYER_LABELS.length}
            </em>
          </div>
          {LAYER_LABELS.map((l) => (
            <div
              key={l.key}
              className={`opt${layers[l.key] ? ' on' : ''}`}
              onClick={() => onLayer(l.key)}
            >
              <span className="check">{layers[l.key] && <IconCheck />}</span>
              {l.label}
            </div>
          ))}
        </div>

        <div className="block">
          <div className="block-head">
            <h3>실 목록</h3>
            <em>{filtered.length}개</em>
          </div>
          <div className="search">
            <IconSearch />
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="실명 또는 실번호"
            />
          </div>
          {filtered.map((r) => (
            <button
              key={r.id}
              className={`room${selectedId === r.id ? ' on' : ''}`}
              onClick={() => onSelect(r.id)}
            >
              <span className="dot" style={{ background: GRADE_STYLE[r.grade].stroke }} />
              <span className="room-main">
                <b>{r.name}</b>
                <span>
                  {r.no} · {r.areaM2.toFixed(1)}m² · {r.pressure}Pa
                </span>
              </span>
              {violationRoomNos.has(r.no) && <span className="mark">!</span>}
            </button>
          ))}
          {filtered.length === 0 && <div className="empty">검색 결과가 없다.</div>}
        </div>
      </div>
    </aside>
  )
}
