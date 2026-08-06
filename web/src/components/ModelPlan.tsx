import { ARROWS, DOORS, type FloorId, type Room } from '../data/demoPlan'
import { aciToHex, L } from '../cad/layers'
import { centroid, flip, rectOf, dimBands, type BBox } from './geom'
import type { LayerState } from './LeftPanel'

/**
 * CAD 작업화면 모드.
 * 어두운 모델공간에 레이어 색(ACI)을 그대로 쓴다. 채움 없이 선만 그린다.
 * 선 굵기는 화면 기준으로 고정해서 확대해도 얇게 유지된다. CAD 편집 화면과 같은 거동이다.
 */
interface Props {
  rooms: Room[]
  bbox: BBox
  layers: LayerState
  selectedId: string | null
  hoverId: string | null
  onHover: (id: string | null) => void
  onPick: (id: string) => void
  interactive: boolean
  violationRoomNos: Set<string>
  floor: FloorId
  px: (v: number) => number
  k: number
}

const C = {
  wallExt: aciToHex(L.wallExt.color),
  wallInt: aciToHex(L.wallInt.color),
  door: aciToHex(L.door.color),
  dim: aciToHex(L.dim.color),
  textM: aciToHex(L.textM.color),
  textS: aciToHex(L.textS.color),
  pres: aciToHex(L.gxpPres.color),
  viol: aciToHex(L.gxpViol.color),
  room: aciToHex(L.gxpRoom.color),
  grade: aciToHex(L.gxpGrade.color),
}

const SEL = '#ffffff'

export function ModelPlan({
  rooms,
  bbox,
  layers,
  selectedId,
  hoverId,
  onHover,
  onPick,
  interactive,
  violationRoomNos,
  floor,
  px,
  k,
}: Props) {
  const doors = DOORS.filter((d) => d.floor === floor)
  const arrows = ARROWS.filter((a) => a.floor === floor)
  const showText = layers.labels && k * 3800 > 40
  const bands = dimBands(rooms)
  const topBand = bands.find((b) => b.y1 === bbox.maxY)

  return (
    <g fontFamily="'Consolas','D2Coding',monospace">
      {/* 실 경계 = 내벽 */}
      {layers.rooms &&
        rooms.map((r) => {
          const on = selectedId === r.id
          const hov = hoverId === r.id && !on
          const flagged = layers.violations && violationRoomNos.has(r.no)
          return (
            <polygon
              key={r.id}
              points={r.poly.map(([x, y]) => `${x},${flip(y)}`).join(' ')}
              fill={on ? 'rgba(255,255,255,0.07)' : 'transparent'}
              stroke={on ? SEL : flagged ? C.viol : hov ? '#ffffff' : C.wallInt}
              strokeWidth={px(on ? 1.6 : 1)}
              strokeDasharray={on ? `${px(6)} ${px(3)}` : undefined}
              style={{ cursor: interactive ? 'crosshair' : 'inherit' }}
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

      {/* 외벽 */}
      <rect
        x={bbox.minX}
        y={flip(bbox.maxY)}
        width={bbox.w}
        height={bbox.h}
        fill="none"
        stroke={C.wallExt}
        strokeWidth={px(1.6)}
        pointerEvents="none"
      />

      {/* 선택 그립 */}
      {selectedId &&
        rooms
          .filter((r) => r.id === selectedId)
          .flatMap((r) =>
            r.poly.map(([x, y], i) => (
              <rect
                key={`g-${i}`}
                x={x - px(3.5)}
                y={flip(y) - px(3.5)}
                width={px(7)}
                height={px(7)}
                fill="#4a9eff"
                stroke="#ffffff"
                strokeWidth={px(0.8)}
                pointerEvents="none"
              />
            )),
          )}

      {/* 문 */}
      {layers.doors &&
        doors.map((d) => {
          const half = d.width / 2
          const arc =
            d.axis === 'h'
              ? `M ${d.x - half} ${flip(d.y)} L ${d.x - half} ${flip(d.y + d.swing * d.width)} A ${d.width} ${d.width} 0 0 ${d.swing > 0 ? 1 : 0} ${d.x + half} ${flip(d.y)}`
              : `M ${d.x} ${flip(d.y - half)} L ${d.x + d.swing * d.width} ${flip(d.y - half)} A ${d.width} ${d.width} 0 0 ${d.swing > 0 ? 0 : 1} ${d.x} ${flip(d.y + half)}`
          return (
            <g key={d.id} pointerEvents="none">
              <path d={arc} fill="none" stroke={C.door} strokeWidth={px(0.9)} />
              {d.interlock && (
                <rect
                  x={d.x - px(4)}
                  y={flip(d.y) - px(4)}
                  width={px(8)}
                  height={px(8)}
                  fill="none"
                  stroke={C.door}
                  strokeWidth={px(0.9)}
                />
              )}
            </g>
          )
        })}

      {/* 차압 */}
      {layers.pressure &&
        arrows.map((a) => {
          const [x1, y1] = a.from
          const [x2, y2] = a.to
          const ang = Math.atan2(flip(y2) - flip(y1), x2 - x1)
          const h = px(6)
          return (
            <g key={a.id} pointerEvents="none">
              <line
                x1={x1}
                y1={flip(y1)}
                x2={x2 - Math.cos(ang) * h}
                y2={flip(y2) - Math.sin(ang) * h}
                stroke={C.pres}
                strokeWidth={px(0.8)}
              />
              <polygon
                points={`${x2},${flip(y2)} ${x2 - Math.cos(ang - 0.36) * h},${flip(y2) - Math.sin(ang - 0.36) * h} ${x2 - Math.cos(ang + 0.36) * h},${flip(y2) - Math.sin(ang + 0.36) * h}`}
                fill={C.pres}
              />
            </g>
          )
        })}

      {/* 문자 */}
      {showText &&
        rooms.map((r) => {
          const [cx, cy] = centroid(r.poly)
          return (
            <g key={`t-${r.id}`} pointerEvents="none" textAnchor="middle">
              <text x={cx} y={flip(cy) - px(2)} fontSize={px(12)} fill={C.textM}>
                {r.name}
              </text>
              <text x={cx} y={flip(cy) + px(11)} fontSize={px(10)} fill={C.textS}>
                {r.no}
                {layers.area ? `  ${r.areaM2.toFixed(1)}m2` : ''}
              </text>
              {layers.gradeColor && (
                <text x={cx} y={flip(cy) + px(23)} fontSize={px(10)} fill={C.grade}>
                  {r.grade} / {r.pressure}Pa
                </text>
              )}
            </g>
          )
        })}

      {/* 지적 사항 - 작업화면에서는 표식만 */}
      {layers.violations &&
        rooms
          .filter((r) => violationRoomNos.has(r.no))
          .map((r) => {
            const { x0, y0, x1, y1 } = rectOf(r.poly)
            return (
              <rect
                key={`v-${r.id}`}
                x={x0 + px(4)}
                y={flip(y1) + px(4)}
                width={x1 - x0 - px(8)}
                height={y1 - y0 - px(8)}
                fill="none"
                stroke={C.viol}
                strokeWidth={px(0.9)}
                strokeDasharray={`${px(10)} ${px(5)}`}
                pointerEvents="none"
              />
            )
          })}

      {/* 치수 */}
      {layers.dims && topBand && (
        <g pointerEvents="none" stroke={C.dim} strokeWidth={px(0.7)} fill={C.dim}>
          {topBand.xs.map((x, i) => (
            <line
              key={i}
              x1={x}
              y1={flip(bbox.maxY)}
              x2={x}
              y2={flip(bbox.maxY) - px(46)}
            />
          ))}
          <line
            x1={topBand.xs[0]}
            y1={flip(bbox.maxY) - px(38)}
            x2={topBand.xs[topBand.xs.length - 1]}
            y2={flip(bbox.maxY) - px(38)}
          />
          {topBand.xs.slice(0, -1).map((x, i) => (
            <text
              key={i}
              x={(x + topBand.xs[i + 1]) / 2}
              y={flip(bbox.maxY) - px(42)}
              textAnchor="middle"
              fontSize={px(10)}
              stroke="none"
            >
              {Math.round(topBand.xs[i + 1] - x)}
            </text>
          ))}
        </g>
      )}
    </g>
  )
}
