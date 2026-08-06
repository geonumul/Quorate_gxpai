import { ARROWS, DOORS, GRADE_ORDER, type FloorId, type Room } from '../data/demoPlan'
import { L } from '../cad/layers'
import { penFor, screenToInk, type PlotStyleTable } from '../cad/ctb'
import type { ArrowType, DimStyle, FlowArrowStyle } from '../cad/settings'
import { cloudPath, dimBands, flip, rectOf, type BBox } from './geom'
import type { LayerState } from './LeftPanel'

/**
 * 출력 도면 모드.
 * 선 굵기와 글자 크기를 화면 px 이 아니라 용지 mm 기준으로 잡는다.
 * 그래서 확대해도 도면 비례가 유지되고, 인쇄물과 같은 그림이 나온다.
 */
export const SHEET_SCALE = 100 // 1:100

/** 용지 mm → 모델 mm */
const pm = (mm: number) => mm * SHEET_SCALE

const PAPER_W = pm(841) // A1 가로
const PAPER_H = pm(594)
const M_LEFT = pm(20) // 철할 여백
const M_ETC = pm(10)

const WALL_T = 150 // 벽 두께 (실제 치수)
const EXT_T = 250

const INK = '#12161c'
const INK_2 = '#3a424c'

interface Pen {
  w: number
  c: string
}

const TB_W = pm(180) // 표제란
const TB_H = pm(58)

const HATCH: Record<string, { angle: number; gap: number; double: boolean }> = {
  A: { angle: 45, gap: 3, double: true },
  B: { angle: 45, gap: 4, double: false },
  C: { angle: 45, gap: 7, double: false },
  D: { angle: 135, gap: 10, double: false },
  CNC: { angle: 0, gap: 0, double: false },
}

interface Props {
  rooms: Room[]
  bbox: BBox
  layers: LayerState
  selectedId: string | null
  onPick: (id: string) => void
  interactive: boolean
  violationRoomNos: Set<string>
  floor: FloorId
  facility: string
  drawingNo: string
  /** 어느 CTB 로 출력할지. 선 굵기와 농도가 여기서 나온다. */
  plot: PlotStyleTable
  /** 치수 스타일 (DIMSTYLE) */
  dim: DimStyle
  /** 차압 화살표 스타일 */
  flow: FlowArrowStyle
}

export function sheetBox(bbox: BBox): BBox {
  const cx = (bbox.minX + bbox.maxX) / 2
  const cy = (bbox.minY + bbox.maxY) / 2
  return {
    minX: cx - PAPER_W / 2,
    maxX: cx + PAPER_W / 2,
    minY: cy - PAPER_H / 2,
    maxY: cy + PAPER_H / 2,
    w: PAPER_W,
    h: PAPER_H,
  }
}

export function SheetPlan({
  rooms,
  bbox,
  layers,
  selectedId,
  onPick,
  interactive,
  violationRoomNos,
  floor,
  facility,
  drawingNo,
  plot,
  dim,
  flow,
}: Props) {
  /**
   * 색번호를 펜으로 바꾼다.
   * CAD 도면의 선 굵기는 엔티티가 아니라 플롯 스타일 표가 정한다.
   * 그래서 CTB 를 바꾸면 같은 도면이 다르게 찍힌다. 실제 출력과 같은 거동이다.
   */
  const P = (aci: number) => {
    const p = penFor(plot, aci)
    return { w: pm(p.lw), c: screenToInk(p.screen) }
  }
  const pWall = P(L.wallInt.color)
  const pWallExt = P(L.wallExt.color)
  const pDoor = P(L.door.color)
  const pDim = P(L.dim.color)
  const pText = P(L.textM.color)
  const pForm = P(L.form.color)
  const pTitle = P(L.title.color)
  const pPres = P(L.gxpPres.color)
  const pViol = P(L.gxpViol.color)

  const sheet = sheetBox(bbox)
  const fx0 = sheet.minX + M_LEFT
  const fx1 = sheet.maxX - M_ETC
  const fyTop = flip(sheet.maxY) + M_ETC
  const fyBot = flip(sheet.minY) - M_ETC

  const doors = DOORS.filter((d) => d.floor === floor)
  const arrows = ARROWS.filter((a) => a.floor === floor)
  const bands = dimBands(rooms)
  const topBand = bands.find((b) => b.y1 === bbox.maxY)
  const botBand = bands.find((b) => b.y0 === bbox.minY)

  const font = "'Malgun Gothic','Apple SD Gothic Neo',sans-serif"

  return (
    <g fontFamily={font}>
      <defs>
        {GRADE_ORDER.filter((g) => HATCH[g].gap > 0).map((g) => {
          const h = HATCH[g]
          const s = pm(h.gap)
          return (
            <pattern
              key={g}
              id={`hx-${g}`}
              width={s}
              height={s}
              patternUnits="userSpaceOnUse"
              patternTransform={`rotate(${h.angle})`}
            >
              <line x1={0} y1={0} x2={0} y2={s} stroke={INK_2} strokeWidth={pm(0.13)} />
              {h.double && (
                <line x1={s / 2} y1={0} x2={s / 2} y2={s} stroke={INK_2} strokeWidth={pm(0.13)} />
              )}
            </pattern>
          )
        })}
      </defs>

      {/* 용지 */}
      <rect
        x={sheet.minX}
        y={flip(sheet.maxY)}
        width={PAPER_W}
        height={PAPER_H}
        fill="#ffffff"
        filter="url(#plate)"
      />
      {/* 도곽 */}
      <rect
        x={fx0}
        y={fyTop}
        width={fx1 - fx0}
        height={fyBot - fyTop}
        fill="none"
        stroke={pForm.c}
        strokeWidth={pForm.w}
      />
      <rect
        x={fx0 + pm(2)}
        y={fyTop + pm(2)}
        width={fx1 - fx0 - pm(4)}
        height={fyBot - fyTop - pm(4)}
        fill="none"
        stroke={INK}
        strokeWidth={pm(0.18)}
      />

      {/* 실 + 벽 */}
      {rooms.map((r) => (
        <polygon
          key={r.id}
          points={r.poly.map(([x, y]) => `${x},${flip(y)}`).join(' ')}
          fill="#ffffff"
          stroke={pWall.c}
          strokeWidth={WALL_T}
          strokeLinejoin="miter"
          pointerEvents={interactive ? 'auto' : 'none'}
          style={{ cursor: interactive ? 'pointer' : 'default' }}
          onClick={(e) => {
            e.stopPropagation()
            onPick(r.id)
          }}
        />
      ))}
      {layers.gradeColor &&
        rooms.map((r) =>
          HATCH[r.grade].gap > 0 ? (
            <polygon
              key={`h-${r.id}`}
              points={r.poly.map(([x, y]) => `${x},${flip(y)}`).join(' ')}
              fill={`url(#hx-${r.grade})`}
              stroke="none"
              pointerEvents="none"
            />
          ) : null,
        )}
      <rect
        x={bbox.minX - EXT_T / 2}
        y={flip(bbox.maxY) - EXT_T / 2}
        width={bbox.w + EXT_T}
        height={bbox.h + EXT_T}
        fill="none"
        stroke={pWallExt.c}
        strokeWidth={EXT_T}
        pointerEvents="none"
      />

      {/* 선택 표시 */}
      {selectedId &&
        rooms
          .filter((r) => r.id === selectedId)
          .map((r) => (
            <polygon
              key={`s-${r.id}`}
              points={r.poly.map(([x, y]) => `${x},${flip(y)}`).join(' ')}
              fill="#3182f6"
              fillOpacity={0.1}
              stroke="#3182f6"
              strokeWidth={pm(0.7)}
              pointerEvents="none"
            />
          ))}

      {/* 문 */}
      {layers.doors &&
        doors.map((d) => {
          const half = d.width / 2
          const gap =
            d.axis === 'h'
              ? `M ${d.x - half} ${flip(d.y)} L ${d.x + half} ${flip(d.y)}`
              : `M ${d.x} ${flip(d.y - half)} L ${d.x} ${flip(d.y + half)}`
          const arc =
            d.axis === 'h'
              ? `M ${d.x - half} ${flip(d.y)} L ${d.x - half} ${flip(d.y + d.swing * d.width)} A ${d.width} ${d.width} 0 0 ${d.swing > 0 ? 1 : 0} ${d.x + half} ${flip(d.y)}`
              : `M ${d.x} ${flip(d.y - half)} L ${d.x + d.swing * d.width} ${flip(d.y - half)} A ${d.width} ${d.width} 0 0 ${d.swing > 0 ? 0 : 1} ${d.x} ${flip(d.y + half)}`
          return (
            <g key={d.id} pointerEvents="none">
              <path d={gap} stroke="#ffffff" strokeWidth={WALL_T + 40} strokeLinecap="butt" />
              <path d={arc} fill="none" stroke={pDoor.c} strokeWidth={pDoor.w} />
              {d.interlock && (
                <g>
                  <circle
                    cx={d.x}
                    cy={flip(d.y)}
                    r={pm(2.2)}
                    fill="#ffffff"
                    stroke={INK}
                    strokeWidth={pm(0.25)}
                  />
                  <text
                    x={d.x}
                    y={flip(d.y) + pm(1.2)}
                    textAnchor="middle"
                    fontSize={pm(2.5)}
                    fill={INK}
                  >
                    I
                  </text>
                </g>
              )}
            </g>
          )
        })}

      {/* 차압 화살표 */}
      {layers.pressure &&
        arrows.map((a) => {
          const [x1, y1] = a.from
          const [x2, y2] = a.to
          const ang = (Math.atan2(flip(y2) - flip(y1), x2 - x1) * 180) / Math.PI
          const size = pm(flow.size)
          const t = (ang * Math.PI) / 180
          return (
            <g key={a.id} pointerEvents="none">
              <line
                x1={x1}
                y1={flip(y1)}
                x2={x2 - Math.cos(t) * size * 0.9}
                y2={flip(y2) - Math.sin(t) * size * 0.9}
                stroke={pPres.c}
                strokeWidth={pPres.w}
                strokeDasharray={flow.dashed ? `${pm(2)} ${pm(1.4)}` : undefined}
              />
              <ArrowMark
                at={[x2, flip(y2)]}
                angle={ang}
                type={flow.arrow}
                size={size}
                color={pPres.c}
              />
              {flow.showValue && (
                <text
                  x={(x1 + x2) / 2 + pm(1.5)}
                  y={(flip(y1) + flip(y2)) / 2}
                  fontSize={pm(2.2)}
                  fill={pPres.c}
                >
                  {'Δ'}
                  {a.delta}Pa
                </text>
              )}
            </g>
          )
        })}

      {/* 실명표 */}
      {layers.labels &&
        rooms.map((r) => {
          const { x0, y0, x1, y1 } = rectOf(r.poly)
          const cx = (x0 + x1) / 2
          const cy = flip((y0 + y1) / 2)
          const w = pm(30)
          const h = layers.gradeColor ? pm(17) : pm(13)
          return (
            <g key={`tag-${r.id}`} pointerEvents="none" textAnchor="middle">
              <rect
                x={cx - w / 2}
                y={cy - h / 2}
                width={w}
                height={h}
                fill="#ffffff"
                stroke={pText.c}
                strokeWidth={pText.w}
              />
              <line
                x1={cx - w / 2}
                y1={cy - h / 2 + pm(5.5)}
                x2={cx + w / 2}
                y2={cy - h / 2 + pm(5.5)}
                stroke={INK}
                strokeWidth={pm(0.13)}
              />
              <text
                x={cx}
                y={cy - h / 2 + pm(4)}
                fontSize={pm(3.5)}
                fontWeight={700}
                fill={INK}
                letterSpacing={pm(0.2)}
              >
                {r.no}
              </text>
              <text x={cx} y={cy - h / 2 + pm(9.5)} fontSize={pm(3)} fill={INK}>
                {r.name}
              </text>
              {layers.area && (
                <text x={cx} y={cy - h / 2 + pm(13)} fontSize={pm(2.5)} fill={INK_2}>
                  {r.areaM2.toFixed(1)} m²
                </text>
              )}
              {layers.gradeColor && (
                <text
                  x={cx}
                  y={cy - h / 2 + pm(16)}
                  fontSize={pm(2.5)}
                  fontWeight={700}
                  fill={INK}
                >
                  등급 {r.grade} / {r.pressure} Pa
                </text>
              )}
            </g>
          )
        })}

      {/* 수정 구름표시 */}
      {layers.violations &&
        rooms
          .filter((r) => violationRoomNos.has(r.no))
          .map((r) => {
            const { x0, y0, x1, y1 } = rectOf(r.poly)
            return (
              <g key={`cl-${r.id}`} pointerEvents="none">
                <path
                  d={cloudPath(
                    x0 + 300,
                    flip(y1) + 300,
                    x1 - 300,
                    flip(y0) - 300,
                    pm(2.5),
                  )}
                  fill="none"
                  stroke={pViol.c}
                  strokeWidth={pViol.w}
                />
                <g>
                  <path
                    d={`M ${x1 - 300} ${flip(y1) + 300} l ${-pm(4)} ${-pm(6)} l ${pm(8)} 0 Z`}
                    fill="#ffffff"
                    stroke={INK}
                    strokeWidth={pm(0.25)}
                  />
                  <text
                    x={x1 - 300}
                    y={flip(y1) + 300 - pm(1.6)}
                    textAnchor="middle"
                    fontSize={pm(2.5)}
                    fontWeight={700}
                    fill={INK}
                  >
                    1
                  </text>
                </g>
              </g>
            )
          })}

      {/* 치수 */}
      {layers.dims && (
        <g pointerEvents="none">
          {topBand && (
            <DimChain
              dim={dim}
              pen={pDim}
              xs={topBand.xs}
              y={flip(bbox.maxY) - pm(12)}
              anchorY={flip(topBand.y1)}
            />
          )}
          {botBand && (
            <DimChain
              dim={dim}
              pen={pDim}
              xs={botBand.xs}
              y={flip(bbox.minY) + pm(12)}
              anchorY={flip(botBand.y0)}
            />
          )}
          <DimChain
            dim={dim}
            pen={pDim}
            xs={[bbox.minX, bbox.maxX]}
            y={flip(bbox.minY) + pm(24)}
            anchorY={flip(bbox.minY)}
          />
          <DimChainV
            dim={dim}
            pen={pDim}
            ys={[flip(bbox.maxY), flip(bbox.minY)]}
            x={bbox.minX - pm(16)}
            anchorX={bbox.minX}
          />
        </g>
      )}

      <NorthArrow x={fx1 - pm(24)} y={fyTop + pm(24)} />
      <ScaleBar x={fx0 + pm(10)} y={fyBot - pm(12)} />
      {layers.gradeColor && <Legend x={fx1 - TB_W} y={fyBot - TB_H - pm(46)} />}
      <TitleBlock
        pen={pTitle}
        x={fx1 - TB_W}
        y={fyBot - TB_H}
        facility={facility}
        floor={floor}
        drawingNo={drawingNo}
      />
    </g>
  )
}

/** 치수 화살촉. DIMSTYLE 의 모양·크기를 그대로 따른다. */
function ArrowMark({
  at,
  angle,
  type,
  size,
  color,
}: {
  at: [number, number]
  /** 치수선이 향하는 방향 (도) */
  angle: number
  type: ArrowType
  size: number
  color: string
}) {
  if (type === 'none') return null
  const t = (angle * Math.PI) / 180
  const cos = Math.cos(t)
  const sin = Math.sin(t)
  const back: [number, number] = [at[0] - cos * size, at[1] - sin * size]
  const w = size * 0.36
  const p1: [number, number] = [back[0] - sin * w, back[1] + cos * w]
  const p2: [number, number] = [back[0] + sin * w, back[1] - cos * w]

  if (type === 'tick') {
    const h = size * 0.6
    return (
      <line
        x1={at[0] - cos * h + sin * h}
        y1={at[1] - sin * h - cos * h}
        x2={at[0] + cos * h - sin * h}
        y2={at[1] + sin * h + cos * h}
        stroke={color}
        strokeWidth={size * 0.14}
      />
    )
  }
  if (type === 'dot') return <circle cx={at[0]} cy={at[1]} r={size * 0.28} fill={color} stroke="none" />
  if (type === 'open')
    return (
      <path
        d={`M ${p1[0]} ${p1[1]} L ${at[0]} ${at[1]} L ${p2[0]} ${p2[1]}`}
        fill="none"
        stroke={color}
        strokeWidth={size * 0.12}
      />
    )
  return (
    <polygon
      points={`${at[0]},${at[1]} ${p1[0]},${p1[1]} ${p2[0]},${p2[1]}`}
      fill={type === 'closedFilled' ? color : '#ffffff'}
      stroke={color}
      strokeWidth={size * 0.1}
    />
  )
}

/** 가로 연속 치수. 화살촉·문자 크기·내밀기는 전부 DIMSTYLE 값이다. */
function DimChain({
  xs,
  y,
  anchorY,
  pen,
  dim,
}: {
  xs: number[]
  y: number
  anchorY: number
  pen: Pen
  dim: DimStyle
}) {
  const arrow = pm(dim.arrowSize)
  const th = pm(dim.textHeight)
  const gap = pm(dim.textGap)
  const ext = pm(dim.extend)
  const off = pm(dim.offset)
  const dirDown = y > anchorY
  return (
    <g stroke={pen.c} strokeWidth={pen.w} fill={pen.c}>
      {xs.map((x, i) => (
        <line
          key={i}
          x1={x}
          y1={anchorY + (dirDown ? off : -off)}
          x2={x}
          y2={y + (dirDown ? ext : -ext)}
        />
      ))}
      <line x1={xs[0]} y1={y} x2={xs[xs.length - 1]} y2={y} />
      {xs.map((x, i) => (
        <ArrowMark
          key={`a${i}`}
          at={[x, y]}
          angle={i === 0 ? 180 : 0}
          type={dim.arrow}
          size={arrow}
          color={pen.c}
        />
      ))}
      {xs.slice(0, -1).map((x, i) => (
        <text
          key={`t${i}`}
          x={(x + xs[i + 1]) / 2}
          y={y - gap}
          textAnchor="middle"
          fontSize={th}
          stroke="none"
        >
          {(xs[i + 1] - x).toFixed(dim.precision)}
          {dim.suffix}
        </text>
      ))}
    </g>
  )
}

/** 세로 연속 치수. */
function DimChainV({
  ys,
  x,
  anchorX,
  pen,
  dim,
}: {
  ys: number[]
  x: number
  anchorX: number
  pen: Pen
  dim: DimStyle
}) {
  const arrow = pm(dim.arrowSize)
  const th = pm(dim.textHeight)
  const gap = pm(dim.textGap)
  const ext = pm(dim.extend)
  return (
    <g stroke={pen.c} strokeWidth={pen.w} fill={pen.c}>
      {ys.map((y, i) => (
        <line key={i} x1={anchorX} y1={y} x2={x - ext} y2={y} />
      ))}
      <line x1={x} y1={ys[0]} x2={x} y2={ys[ys.length - 1]} />
      {ys.map((y, i) => (
        <ArrowMark
          key={`a${i}`}
          at={[x, y]}
          angle={i === 0 ? -90 : 90}
          type={dim.arrow}
          size={arrow}
          color={pen.c}
        />
      ))}
      {ys.slice(0, -1).map((y, i) => {
        const my = (y + ys[i + 1]) / 2
        return (
          <text
            key={`t${i}`}
            x={x - gap}
            y={my}
            textAnchor="middle"
            fontSize={th}
            stroke="none"
            transform={`rotate(-90 ${x - gap} ${my})`}
          >
            {Math.abs(ys[i + 1] - y).toFixed(dim.precision)}
            {dim.suffix}
          </text>
        )
      })}
    </g>
  )
}

function NorthArrow({ x, y }: { x: number; y: number }) {
  const r = pm(7)
  return (
    <g pointerEvents="none">
      <circle cx={x} cy={y} r={r} fill="none" stroke={INK} strokeWidth={pm(0.25)} />
      <path
        d={`M ${x} ${y - r * 0.78} L ${x + r * 0.4} ${y + r * 0.6} L ${x} ${y + r * 0.2} L ${x - r * 0.4} ${y + r * 0.6} Z`}
        fill={INK}
      />
      <text
        x={x}
        y={y - r - pm(1.6)}
        textAnchor="middle"
        fontSize={pm(3.5)}
        fontWeight={700}
        fill={INK}
      >
        N
      </text>
    </g>
  )
}

function ScaleBar({ x, y }: { x: number; y: number }) {
  const seg = 5000 // 5 m
  const h = pm(2)
  return (
    <g pointerEvents="none">
      {[0, 1, 2, 3].map((i) => (
        <rect
          key={i}
          x={x + seg * i}
          y={y}
          width={seg}
          height={h}
          fill={i % 2 ? '#ffffff' : INK}
          stroke={INK}
          strokeWidth={pm(0.13)}
        />
      ))}
      {[0, 1, 2, 3, 4].map((i) => (
        <text
          key={i}
          x={x + seg * i}
          y={y - pm(1.4)}
          textAnchor="middle"
          fontSize={pm(2.5)}
          fill={INK}
        >
          {i * 5}
        </text>
      ))}
      <text x={x + seg * 4 + pm(3)} y={y + h} fontSize={pm(2.5)} fill={INK}>
        m
      </text>
      <text x={x} y={y + h + pm(4.5)} fontSize={pm(3)} fontWeight={700} fill={INK}>
        SCALE 1:{SHEET_SCALE}
      </text>
    </g>
  )
}

function Legend({ x, y }: { x: number; y: number }) {
  const rowH = pm(7)
  const w = TB_W
  const rows = GRADE_ORDER
  return (
    <g pointerEvents="none">
      <rect
        x={x}
        y={y}
        width={w}
        height={rowH * (rows.length + 1)}
        fill="#ffffff"
        stroke={INK}
        strokeWidth={pm(0.35)}
      />
      <text x={x + pm(3)} y={y + pm(5)} fontSize={pm(3)} fontWeight={700} fill={INK}>
        범례 · 청정등급
      </text>
      <line
        x1={x}
        y1={y + rowH}
        x2={x + w}
        y2={y + rowH}
        stroke={INK}
        strokeWidth={pm(0.18)}
      />
      {rows.map((g, i) => {
        const ry = y + rowH * (i + 1)
        return (
          <g key={g}>
            <rect
              x={x + pm(3)}
              y={ry + pm(1.5)}
              width={pm(14)}
              height={pm(4)}
              fill={HATCH[g].gap > 0 ? `url(#hx-${g})` : '#ffffff'}
              stroke={INK}
              strokeWidth={pm(0.13)}
            />
            <text x={x + pm(21)} y={ry + pm(5)} fontSize={pm(2.5)} fill={INK}>
              {g === 'CNC' ? 'CNC 비청정 구역' : `${g} 등급 구역`}
            </text>
            {i < rows.length - 1 && (
              <line
                x1={x}
                y1={ry + rowH}
                x2={x + w}
                y2={ry + rowH}
                stroke={INK}
                strokeWidth={pm(0.13)}
              />
            )}
          </g>
        )
      })}
    </g>
  )
}

function TitleBlock({
  x,
  y,
  facility,
  floor,
  drawingNo,
  pen,
}: {
  x: number
  y: number
  facility: string
  floor: FloorId
  drawingNo: string
  pen: Pen
}) {
  const rows = [
    ['발 주 처', '코루제약 주식회사'],
    ['공 사 명', facility],
    ['도 면 명', `${floor} 청정등급 구획도`],
    ['축    척', `1 : ${SHEET_SCALE}`],
    ['작 성 일', '2026-07-31'],
  ]
  const rowH = pm(8)
  const labelW = pm(30)
  const signW = pm(48)

  return (
    <g pointerEvents="none">
      <rect x={x} y={y} width={TB_W} height={TB_H} fill="#ffffff" stroke={pen.c} strokeWidth={pen.w} />

      {/* 결재란 */}
      <g>
        {['설 계', '검 토', '승 인'].map((s, i) => {
          const cw = signW / 3
          return (
            <g key={s}>
              <rect
                x={x + TB_W - signW + cw * i}
                y={y}
                width={cw}
                height={rowH * 2}
                fill="none"
                stroke={INK}
                strokeWidth={pm(0.18)}
              />
              <text
                x={x + TB_W - signW + cw * i + cw / 2}
                y={y + pm(5)}
                textAnchor="middle"
                fontSize={pm(2.5)}
                fill={INK}
              >
                {s}
              </text>
            </g>
          )
        })}
      </g>

      {rows.map((r, i) => (
        <g key={r[0]}>
          <line
            x1={x}
            y1={y + rowH * (i + 1)}
            x2={i < 2 ? x + TB_W - signW : x + TB_W}
            y2={y + rowH * (i + 1)}
            stroke={INK}
            strokeWidth={pm(0.18)}
          />
          <line
            x1={x + labelW}
            y1={y + rowH * i}
            x2={x + labelW}
            y2={y + rowH * (i + 1)}
            stroke={INK}
            strokeWidth={pm(0.18)}
          />
          <text
            x={x + labelW / 2}
            y={y + rowH * i + pm(5.4)}
            textAnchor="middle"
            fontSize={pm(2.8)}
            fill={INK}
          >
            {r[0]}
          </text>
          <text x={x + labelW + pm(3)} y={y + rowH * i + pm(5.4)} fontSize={pm(3)} fill={INK}>
            {r[1]}
          </text>
        </g>
      ))}

      {/* 도면번호 */}
      <text
        x={x + TB_W - pm(3)}
        y={y + TB_H - pm(3)}
        textAnchor="end"
        fontSize={pm(5)}
        fontWeight={700}
        fill={INK}
        letterSpacing={pm(0.3)}
      >
        {drawingNo}
      </text>
      <text x={x + pm(3)} y={y + TB_H - pm(3)} fontSize={pm(3)} fontWeight={700} fill={INK}>
        GXPAI
      </text>
    </g>
  )
}
