import { ARROWS, DOORS, GRADE_STYLE, type FloorId, type Room } from '../data/demoPlan'
import { ruleFor, type DisplayTheme } from '../cad/theme'
import { centroid, flip, type BBox } from './geom'
import type { LayerState } from './LeftPanel'

/** 검수용 간소화 화면. 도면 규범보다 판독성이 우선이다. */
interface Props {
  rooms: Room[]
  bbox: BBox
  layers: LayerState
  selectedId: string | null
  hoverId: string | null
  onHover: (id: string | null) => void
  onPick: (id: string) => void
  violationRoomNos: Set<string>
  px: (v: number) => number
  k: number
  floor: FloorId
  interactive: boolean
  /** 어떤 특성으로 색을 입힐지. ACA 의 화면표시 주제. */
  theme: DisplayTheme
}

export function ReviewPlan({
  rooms,
  bbox,
  layers,
  selectedId,
  hoverId,
  onHover,
  onPick,
  violationRoomNos,
  px,
  k,
  floor,
  interactive,
  theme,
}: Props) {
  const doors = DOORS.filter((d) => d.floor === floor)
  const arrows = ARROWS.filter((a) => a.floor === floor)
  const showLabels = layers.labels && k * 3800 > 44

  return (
    <>
      <rect
        x={bbox.minX - 600}
        y={flip(bbox.maxY) - 600}
        width={bbox.w + 1200}
        height={bbox.h + 1200}
        fill="#ffffff"
        stroke="#dde1e6"
        strokeWidth={px(1)}
        filter="url(#plate)"
      />

      {layers.rooms &&
        rooms.map((r) => {
          // 색은 주제 규칙이 정한다. 등급을 코드에 박아 두면 다른 특성으로 못 본다.
          const st = ruleFor(theme, r) ?? GRADE_STYLE[r.grade]
          const on = selectedId === r.id
          const hov = hoverId === r.id && !on
          const flagged = layers.violations && violationRoomNos.has(r.no)
          return (
            <polygon
              key={r.id}
              points={r.poly.map(([x, y]) => `${x},${flip(y)}`).join(' ')}
              fill={layers.gradeColor ? st.fill : '#ffffff'}
              fillOpacity={hov ? 0.75 : 1}
              stroke={on ? '#3182f6' : flagged ? '#f04452' : layers.gradeColor ? st.stroke : '#c4cad1'}
              strokeWidth={px(on ? 2.4 : flagged ? 1.8 : 1)}
              strokeDasharray={flagged && !on ? `${px(6)} ${px(4)}` : undefined}
              style={{ cursor: interactive ? 'pointer' : 'inherit' }}
              pointerEvents={interactive ? 'auto' : 'none'}
              onMouseEnter={() => onHover(r.id)}
              onMouseLeave={() => onHover(null)}
              onClick={(e) => {
                e.stopPropagation()
                onPick(r.id)
              }}
            />
          )
        })}

      {showLabels &&
        rooms.map((r) => {
          const [cx, cy] = centroid(r.poly)
          const st = ruleFor(theme, r) ?? GRADE_STYLE[r.grade]
          return (
            <g key={`t-${r.id}`} pointerEvents="none" textAnchor="middle">
              <text x={cx} y={flip(cy) - px(3)} fontSize={px(13)} fontWeight={600} fill="#191f28">
                {r.name}
              </text>
              <text x={cx} y={flip(cy) + px(12)} fontSize={px(10.5)} fill="#8b95a1">
                {r.no}
                {layers.area ? ` · ${r.areaM2.toFixed(1)}m²` : ''}
              </text>
              {layers.gradeColor && (
                <text x={cx} y={flip(cy) + px(26)} fontSize={px(10)} fontWeight={700} fill={st.text}>
                  {r.grade}
                  {layers.pressure ? ` · ${r.pressure}Pa` : ''}
                </text>
              )}
            </g>
          )
        })}

      {layers.doors &&
        doors.map((d) => {
          const half = d.width / 2
          const arc =
            d.axis === 'h'
              ? `M ${d.x - half} ${flip(d.y)} L ${d.x - half} ${flip(d.y + d.swing * d.width)} A ${d.width} ${d.width} 0 0 ${d.swing > 0 ? 1 : 0} ${d.x + half} ${flip(d.y)}`
              : `M ${d.x} ${flip(d.y - half)} L ${d.x + d.swing * d.width} ${flip(d.y - half)} A ${d.width} ${d.width} 0 0 ${d.swing > 0 ? 0 : 1} ${d.x} ${flip(d.y + half)}`
          const gap =
            d.axis === 'h'
              ? `M ${d.x - half} ${flip(d.y)} L ${d.x + half} ${flip(d.y)}`
              : `M ${d.x} ${flip(d.y - half)} L ${d.x} ${flip(d.y + half)}`
          return (
            <g key={d.id} pointerEvents="none">
              <path d={gap} stroke="#ffffff" strokeWidth={px(3.5)} strokeLinecap="butt" />
              <path d={arc} fill="none" stroke={d.interlock ? '#3182f6' : '#a8b0b9'} strokeWidth={px(1)} />
              {d.interlock && (
                <circle
                  cx={d.x}
                  cy={flip(d.y)}
                  r={px(3)}
                  fill="#ffffff"
                  stroke="#3182f6"
                  strokeWidth={px(1.2)}
                />
              )}
            </g>
          )
        })}

      {layers.pressure &&
        arrows.map((a) => {
          const [x1, y1] = a.from
          const [x2, y2] = a.to
          const ang = Math.atan2(flip(y2) - flip(y1), x2 - x1)
          const h = px(7)
          const hx = x2
          const hy = flip(y2)
          const p1 = [hx - Math.cos(ang - 0.4) * h, hy - Math.sin(ang - 0.4) * h]
          const p2 = [hx - Math.cos(ang + 0.4) * h, hy - Math.sin(ang + 0.4) * h]
          return (
            <g key={a.id} pointerEvents="none">
              <line
                x1={x1}
                y1={flip(y1)}
                x2={hx - Math.cos(ang) * h * 0.8}
                y2={hy - Math.sin(ang) * h * 0.8}
                stroke="#6ba1f5"
                strokeWidth={px(1.1)}
                strokeDasharray={`${px(5)} ${px(4)}`}
              />
              <polygon points={`${hx},${hy} ${p1[0]},${p1[1]} ${p2[0]},${p2[1]}`} fill="#6ba1f5" />
              {k * 3800 > 44 && (
                <text
                  x={(x1 + x2) / 2 + px(7)}
                  y={(flip(y1) + flip(y2)) / 2}
                  fontSize={px(9.5)}
                  fill="#2e71d6"
                  fontWeight={600}
                >
                  Δ{a.delta}Pa
                </text>
              )}
            </g>
          )
        })}

      {layers.dims && (
        <g pointerEvents="none" stroke="#b0b8c1" strokeWidth={px(0.8)} fill="#8b95a1">
          <line x1={bbox.minX} y1={flip(bbox.minY) + px(34)} x2={bbox.maxX} y2={flip(bbox.minY) + px(34)} />
          <line x1={bbox.minX} y1={flip(bbox.minY) + px(28)} x2={bbox.minX} y2={flip(bbox.minY) + px(40)} />
          <line x1={bbox.maxX} y1={flip(bbox.minY) + px(28)} x2={bbox.maxX} y2={flip(bbox.minY) + px(40)} />
          <text
            x={(bbox.minX + bbox.maxX) / 2}
            y={flip(bbox.minY) + px(29)}
            fontSize={px(10.5)}
            textAnchor="middle"
            stroke="none"
          >
            {bbox.w.toLocaleString()}
          </text>
          <line x1={bbox.minX - px(34)} y1={flip(bbox.minY)} x2={bbox.minX - px(34)} y2={flip(bbox.maxY)} />
          <text
            x={bbox.minX - px(40)}
            y={(flip(bbox.minY) + flip(bbox.maxY)) / 2}
            fontSize={px(10.5)}
            textAnchor="middle"
            stroke="none"
            transform={`rotate(-90 ${bbox.minX - px(40)} ${(flip(bbox.minY) + flip(bbox.maxY)) / 2})`}
          >
            {bbox.h.toLocaleString()}
          </text>
        </g>
      )}
    </>
  )
}
