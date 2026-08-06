import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { GRADE_STYLE, type FloorId, type Room } from '../data/demoPlan'
import { ALL_LAYERS, aciToHex } from '../cad/layers'
import { PLOT_STYLES } from '../cad/ctb'
import { HudPanel } from './HudPanel'
import { legendFor, THEMES, THEME_BY_ID } from '../cad/theme'
import type { DimStyle, FlowArrowStyle } from '../cad/settings'
import { bboxOf, centroid, flip, type BBox } from './geom'
import { ModelPlan } from './ModelPlan'
import { ReviewPlan } from './ReviewPlan'
import { SheetPlan, sheetBox } from './SheetPlan'
import type { LayerState } from './LeftPanel'
import { IconFit, IconMinus, IconPlus, IconTrash } from './Icons'
import type { Tool } from './TopBar'
import { type ViewMode } from './ModeSwitcher'
export type { ViewMode } from './ModeSwitcher'

interface Props {
  floor: FloorId
  rooms: Room[]
  selectedId: string | null
  onSelect: (id: string | null) => void
  layers: LayerState
  violationRoomNos: Set<string>
  tool: Tool
  onTool: (t: Tool) => void
  mode: ViewMode
  facility: string
  drawingNo: string
  dimStyle: DimStyle
  flowStyle: FlowArrowStyle
}

interface View {
  /** 화면 px / 도면 mm */
  k: number
  tx: number
  ty: number
}

/** CSS px 하나의 실제 크기. 축척 1:N 을 정직하게 계산하려면 필요하다. */
const MM_PER_PX = 25.4 / 96

const WALL_H = 3200
const ISO_C = Math.cos(Math.PI / 6)
const ISO_S = Math.sin(Math.PI / 6)
const GRID_STEPS = [10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 50000]

interface Pin {
  id: number
  x: number
  y: number
}

export function CanvasView({
  floor,
  rooms,
  selectedId,
  onSelect,
  layers,
  violationRoomNos,
  tool,
  onTool,
  mode,
  facility,
  drawingNo,
  dimStyle,
  flowStyle,
}: Props) {
  const hostRef = useRef<HTMLDivElement>(null)
  const [size, setSize] = useState({ w: 900, h: 620 })
  const [view, setView] = useState<View>({ k: 0.02, tx: 0, ty: 0 })
  const [kFit, setKFit] = useState(0.02)
  const [plotId, setPlotId] = useState(PLOT_STYLES[0].id)
  const [themeId, setThemeId] = useState('grade')
  const [cursor, setCursor] = useState<[number, number] | null>(null)
  const [screenCursor, setScreenCursor] = useState<[number, number] | null>(null)
  const [hoverId, setHoverId] = useState<string | null>(null)
  const [measure, setMeasure] = useState<{ a: [number, number]; b: [number, number] | null } | null>(
    null,
  )
  const [pins, setPins] = useState<Pin[]>([])
  const [spaceDown, setSpaceDown] = useState(false)
  const [cmd, setCmd] = useState('')
  const [cmdLog, setCmdLog] = useState<string[]>(['GXPAI 모델공간. ? 를 입력하면 명령 목록.'])
  const drag = useRef<{ x: number; y: number; tx: number; ty: number; moved: boolean } | null>(null)
  const [dragging, setDragging] = useState(false)

  const bbox = useMemo(() => bboxOf(rooms), [rooms])
  const dark = mode === 'model'
  const plot = PLOT_STYLES.find((p) => p.id === plotId) ?? PLOT_STYLES[0]
  const theme = THEME_BY_ID.get(themeId) ?? THEMES[0]

  const fitBox: BBox = useMemo(() => {
    if (mode === 'sheet') return sheetBox(bbox)
    if (mode === 'iso') {
      return {
        minX: (bbox.minX - bbox.maxY) * ISO_C,
        maxX: (bbox.maxX - bbox.minY) * ISO_C,
        minY: 0,
        maxY: 0,
        w: (bbox.w + bbox.h) * ISO_C,
        h: (bbox.w + bbox.h) * ISO_S + WALL_H,
      }
    }
    return bbox
  }, [bbox, mode])

  useLayoutEffect(() => {
    const el = hostRef.current
    if (!el) return
    const ro = new ResizeObserver(([e]) => {
      const { width, height } = e.contentRect
      setSize({ w: Math.max(1, width), h: Math.max(1, height) })
    })
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  const fit = useCallback(() => {
    const pad = mode === 'sheet' ? 24 : 80
    const k = Math.min((size.w - pad * 2) / fitBox.w, (size.h - pad * 2) / fitBox.h)
    setKFit(k)
    if (mode === 'iso') {
      const isoMinY = (bbox.minX + bbox.minY) * ISO_S - WALL_H
      setView({
        k,
        tx: (size.w - fitBox.w * k) / 2 - fitBox.minX * k,
        ty: (size.h - fitBox.h * k) / 2 - isoMinY * k,
      })
      return
    }
    setView({
      k,
      tx: (size.w - fitBox.w * k) / 2 - fitBox.minX * k,
      ty: (size.h - fitBox.h * k) / 2 - flip(fitBox.maxY) * k,
    })
  }, [fitBox, bbox, size, mode])

  useEffect(() => {
    fit()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [floor, mode, size.w, size.h])

  const zoomAt = (factor: number, px: number, py: number) => {
    setView((v) => {
      const k = Math.min(kFit * 80, Math.max(kFit * 0.2, v.k * factor))
      const r = k / v.k
      return { k, tx: px - (px - v.tx) * r, ty: py - (py - v.ty) * r }
    })
  }

  const runCommand = useCallback(
    (raw: string) => {
      const c = raw.trim().toUpperCase()
      const say = (s: string) => setCmdLog((l) => [...l.slice(-40), s])
      say(`명령: ${raw}`)
      switch (c) {
        case '':
          break
        case '?':
        case 'HELP':
          say('E/ZE 전체보기 · D/DIST 거리측정 · P/PAN 화면이동 · LA 레이어 · RE 재생성 · S 선택')
          break
        case 'E':
        case 'ZE':
        case 'ZOOM E':
          fit()
          say('모형 범위에 맞춰 확대했다.')
          break
        case 'D':
        case 'DIST':
          onTool('measure')
          say('첫 번째 점을 지정. Shift 로 직교 구속.')
          break
        case 'P':
        case 'PAN':
          onTool('pan')
          say('화면 이동. 드래그로 밀면 된다.')
          break
        case 'S':
        case 'SELECT':
          onTool('select')
          say('객체 선택.')
          break
        case 'LA':
        case 'LAYER':
          ALL_LAYERS.forEach((l) => say(`  ${l.name.padEnd(11)} 색 ${String(l.color).padStart(3)}  ${l.desc}`))
          break
        case 'RE':
        case 'REGEN':
          say('모형을 재생성했다.')
          break
        default:
          say(`알 수 없는 명령: ${c}`)
      }
      setCmd('')
    },
    [fit, onTool],
  )

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement
      if (t && (t.tagName === 'INPUT' || t.tagName === 'SELECT' || t.tagName === 'TEXTAREA')) return
      if (e.code === 'Space') {
        e.preventDefault()
        setSpaceDown(true)
        return
      }
      switch (e.key.toLowerCase()) {
        case 'v':
          onTool('select')
          break
        case 'h':
          onTool('pan')
          break
        case 'm':
          onTool('measure')
          break
        case 'n':
          onTool('note')
          break
        case 'e':
          fit()
          break
        case 'escape':
          setMeasure(null)
          onSelect(null)
          onTool('select')
          break
      }
    }
    const up = (e: KeyboardEvent) => {
      if (e.code === 'Space') setSpaceDown(false)
    }
    window.addEventListener('keydown', down)
    window.addEventListener('keyup', up)
    return () => {
      window.removeEventListener('keydown', down)
      window.removeEventListener('keyup', up)
    }
  }, [fit, onSelect, onTool])

  const toWorld = (px: number, py: number): [number, number] => [
    (px - view.tx) / view.k,
    -((py - view.ty) / view.k),
  ]

  const onWheel = (e: React.WheelEvent) => {
    // HUD 위에서 굴린 휠은 캔버스 확대가 아니라 그 목록의 스크롤이어야 한다.
    if (!(e.target as Element).closest?.('svg.canvas-svg')) return
    const rect = hostRef.current!.getBoundingClientRect()
    zoomAt(Math.exp(-e.deltaY * 0.0015), e.clientX - rect.left, e.clientY - rect.top)
  }

  const panMode = tool === 'pan' || spaceDown

  const onPointerDown = (e: React.PointerEvent) => {
    if (e.button !== 0 && e.button !== 1) return
    // 캔버스 위에 떠 있는 HUD(모드 전환·줌·CTB 선택)에서 시작한 클릭은 건드리지 않는다.
    // 여기서 포인터를 캡처해 버리면 그 버튼들이 click 을 못 받는다.
    if (!(e.target as Element).closest?.('svg.canvas-svg')) return
    ;(e.target as Element).setPointerCapture?.(e.pointerId)
    drag.current = { x: e.clientX, y: e.clientY, tx: view.tx, ty: view.ty, moved: false }
  }

  const onPointerMove = (e: React.PointerEvent) => {
    const rect = hostRef.current!.getBoundingClientRect()
    const px = e.clientX - rect.left
    const py = e.clientY - rect.top
    setCursor(toWorld(px, py))
    setScreenCursor([px, py])

    const d = drag.current
    if (!d) return
    const dx = e.clientX - d.x
    const dy = e.clientY - d.y
    if (!d.moved && Math.hypot(dx, dy) > 3) {
      d.moved = true
      setDragging(true)
    }
    if (d.moved) setView((v) => ({ ...v, tx: d.tx + dx, ty: d.ty + dy }))
  }

  const endDrag = () => {
    drag.current = null
    setTimeout(() => setDragging(false), 0)
  }

  const orthoSnap = (a: [number, number], b: [number, number], on: boolean): [number, number] => {
    if (!on) return b
    return Math.abs(b[0] - a[0]) >= Math.abs(b[1] - a[1]) ? [b[0], a[1]] : [a[0], b[1]]
  }

  const onCanvasClick = (e: React.MouseEvent) => {
    if (dragging || panMode) return
    const rect = hostRef.current!.getBoundingClientRect()
    const p = toWorld(e.clientX - rect.left, e.clientY - rect.top)

    if (tool === 'measure') {
      setMeasure((m) => {
        if (!m || m.b) return { a: p, b: null }
        return { a: m.a, b: orthoSnap(m.a, p, e.shiftKey) }
      })
      return
    }
    if (tool === 'note') {
      setPins((ps) => [...ps, { id: (ps.at(-1)?.id ?? 0) + 1, x: p[0], y: p[1] }])
      return
    }
    onSelect(null)
  }

  const px = (v: number) => v / view.k
  const selected = rooms.find((r) => r.id === selectedId) ?? null
  const scaleDenom = Math.round(1 / (view.k * MM_PER_PX))
  const crosshair = tool === 'measure' || tool === 'note' || (dark && tool === 'select')
  const cursorStyle =
    dragging && panMode ? 'grabbing' : panMode ? 'grab' : crosshair ? 'none' : 'default'
  const liveMeasureEnd = measure && !measure.b && cursor ? cursor : null
  const interactive = tool === 'select' && !panMode

  return (
    <div
      className={`canvas-wrap${dark ? ' dark' : ''}${dark ? ' has-cmd' : ''}`}
      ref={hostRef}
      onWheel={onWheel}
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onPointerUp={endDrag}
      onPointerLeave={() => {
        endDrag()
        setCursor(null)
        setScreenCursor(null)
        setHoverId(null)
      }}
    >
      <svg
        className={`canvas-svg${dragging ? ' dragging' : ''}`}
        style={{ cursor: cursorStyle }}
        onClick={onCanvasClick}
      >
        <defs>
          <filter id="plate" x="-10%" y="-10%" width="120%" height="120%">
            <feDropShadow dx="0" dy="2" stdDeviation="3" floodColor="#191f28" floodOpacity="0.06" />
            <feDropShadow dx="0" dy="14" stdDeviation="22" floodColor="#191f28" floodOpacity="0.10" />
          </filter>
        </defs>

        <rect width="100%" height="100%" fill={dark ? '#22262c' : mode === 'sheet' ? '#eceef1' : '#f7f8fa'} />

        {mode !== 'sheet' && mode !== 'iso' && <Grid view={view} size={size} dark={dark} />}

        <g transform={`translate(${view.tx},${view.ty}) scale(${view.k})`}>
          {mode === 'review' && (
            <ReviewPlan
              rooms={rooms}
              bbox={bbox}
              layers={layers}
              selectedId={selectedId}
              hoverId={hoverId}
              onHover={setHoverId}
              onPick={(id) => interactive && onSelect(id)}
              violationRoomNos={violationRoomNos}
              px={px}
              k={view.k}
              floor={floor}
              interactive={interactive}
              theme={theme}
            />
          )}
          {mode === 'sheet' && (
            <SheetPlan
              rooms={rooms}
              bbox={bbox}
              layers={layers}
              selectedId={selectedId}
              onPick={(id) => interactive && onSelect(id)}
              interactive={interactive}
              violationRoomNos={violationRoomNos}
              floor={floor}
              facility={facility}
              drawingNo={drawingNo}
              plot={plot}
              dim={dimStyle}
              flow={flowStyle}
            />
          )}
          {mode === 'model' && (
            <ModelPlan
              rooms={rooms}
              bbox={bbox}
              layers={layers}
              selectedId={selectedId}
              hoverId={hoverId}
              onHover={setHoverId}
              onPick={(id) => interactive && onSelect(id)}
              interactive={interactive}
              violationRoomNos={violationRoomNos}
              floor={floor}
              px={px}
              k={view.k}
            />
          )}
          {mode === 'iso' && (
            <IsoPlan
              rooms={rooms}
              selectedId={selectedId}
              onPick={(id) => !dragging && !panMode && onSelect(id)}
              layers={layers}
              px={px}
            />
          )}

          {pins.map((p) => (
            <g key={p.id} transform={`translate(${p.x},${flip(p.y)})`} pointerEvents="none">
              <circle r={px(11)} fill="#3182f6" />
              <circle r={px(11)} fill="none" stroke="#fff" strokeWidth={px(2)} />
              <text y={px(4)} textAnchor="middle" fontSize={px(11)} fontWeight={700} fill="#fff">
                {p.id}
              </text>
            </g>
          ))}

          {measure && (
            <Measure a={measure.a} b={measure.b ?? liveMeasureEnd} settled={!!measure.b} px={px} />
          )}
        </g>

        {/* 십자 커서 */}
        {crosshair && screenCursor && !dragging && (
          <g pointerEvents="none">
            <line
              x1={0}
              y1={screenCursor[1]}
              x2={size.w}
              y2={screenCursor[1]}
              stroke={dark ? '#c8ccd2' : '#8b95a1'}
              strokeWidth={0.8}
            />
            <line
              x1={screenCursor[0]}
              y1={0}
              x2={screenCursor[0]}
              y2={size.h}
              stroke={dark ? '#c8ccd2' : '#8b95a1'}
              strokeWidth={0.8}
            />
            <rect
              x={screenCursor[0] - 6}
              y={screenCursor[1] - 6}
              width={12}
              height={12}
              fill="none"
              stroke={dark ? '#c8ccd2' : '#8b95a1'}
              strokeWidth={1}
            />
          </g>
        )}

        {/* UCS 아이콘 */}
        {dark && <UcsIcon x={22} y={size.h - 118} />}
      </svg>

      {mode === 'sheet' && (
        <HudPanel id="plot" title="플롯 스타일 (CTB)" className="hud-plot">
          {PLOT_STYLES.map((p) => (
            <button
              key={p.id}
              className={`plotpick${plotId === p.id ? ' on' : ''}`}
              onClick={() => setPlotId(p.id)}
            >
              <b>{p.name}</b>
              <span>{p.desc}</span>
            </button>
          ))}
        </HudPanel>
      )}

      {mode === 'review' && (
        <HudPanel id="theme" title="실 색 구분" className="hud-theme">
          {/* 화면표시 주제 범례. 색만 칠하고 범례가 없으면 그 색이 무슨 뜻인지 모른다. */}
          <div className="theme-pick">
            {THEMES.map((t) => (
              <button
                key={t.id}
                className={themeId === t.id ? 'on' : ''}
                onClick={() => setThemeId(t.id)}
                title={t.desc}
              >
                {t.name}
              </button>
            ))}
          </div>
          {legendFor(theme, rooms).map(({ rule, count }) => (
            <div className="lg" key={rule.label}>
              <i style={{ background: rule.fill, borderColor: rule.stroke }} />
              {rule.label}
              <b>{count}</b>
            </div>
          ))}
        </HudPanel>
      )}

      {dark && (
        <HudPanel id="layers" title="레이어 색" className="hud-dark">
          {ALL_LAYERS.slice(0, 8).map((l) => (
            <div className="lg" key={l.name}>
              <i style={{ background: aciToHex(l.color), borderColor: aciToHex(l.color) }} />
              {l.name}
            </div>
          ))}
        </HudPanel>
      )}

      {/* 모드 전환은 상단바로 옮겼다. 화면마다 자리가 달라 모드를 바꿀 때 튀었다. */}

      <div className={`hud hud-status${dark ? ' hud-dark' : ''}`}>
        <span>
          축척 <b>1:{scaleDenom.toLocaleString()}</b>
        </span>
        <span>
          X <b>{cursor ? Math.round(cursor[0]).toLocaleString() : '-'}</b> Y{' '}
          <b>{cursor ? Math.round(cursor[1]).toLocaleString() : '-'}</b>
        </span>
        <span>
          선택 <b>{selected ? `${selected.no} ${selected.name}` : '없음'}</b>
        </span>
        {measure?.b && (
          <span>
            거리{' '}
            <b>
              {Math.round(Math.hypot(measure.b[0] - measure.a[0], measure.b[1] - measure.a[1]))} mm
            </b>
          </span>
        )}
      </div>

      <div className={`hud hud-zoom${dark ? ' hud-dark' : ''}`}>
        {pins.length > 0 && (
          <button className="icon-btn" onClick={() => setPins([])} title="검토 의견 모두 지우기">
            <IconTrash size={15} />
          </button>
        )}
        <button className="icon-btn" onClick={() => zoomAt(1 / 1.3, size.w / 2, size.h / 2)} title="축소">
          <IconMinus />
        </button>
        <span className="zoom-val">{Math.round((view.k / kFit) * 100)}%</span>
        <button className="icon-btn" onClick={() => zoomAt(1.3, size.w / 2, size.h / 2)} title="확대">
          <IconPlus />
        </button>
        <button className="icon-btn" onClick={fit} title="전체 보기 (E)">
          <IconFit />
        </button>
      </div>

      {dark && (
        <div className="cmdline">
          <div className="cmd-log">
            {cmdLog.slice(-4).map((l, i) => (
              <div key={i}>{l}</div>
            ))}
          </div>
          <div className="cmd-in">
            <span>명령:</span>
            <input
              value={cmd}
              onChange={(e) => setCmd(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') runCommand(cmd)
                if (e.key === 'Escape') setCmd('')
              }}
              placeholder="명령 입력 (? 도움말)"
              spellCheck={false}
            />
          </div>
        </div>
      )}
    </div>
  )
}

function UcsIcon({ x, y }: { x: number; y: number }) {
  const len = 46
  return (
    <g pointerEvents="none" stroke="#7fd4a0" fill="#7fd4a0" strokeWidth={1.4}>
      <line x1={x} y1={y} x2={x + len} y2={y} />
      <polygon points={`${x + len},${y} ${x + len - 7},${y - 3.5} ${x + len - 7},${y + 3.5}`} />
      <line x1={x} y1={y} x2={x} y2={y - len} />
      <polygon points={`${x},${y - len} ${x - 3.5},${y - len + 7} ${x + 3.5},${y - len + 7}`} />
      <text x={x + len + 6} y={y + 4} fontSize={11} stroke="none" fontFamily="monospace">
        X
      </text>
      <text x={x - 4} y={y - len - 6} fontSize={11} stroke="none" fontFamily="monospace">
        Y
      </text>
      <rect x={x} y={y - 9} width={9} height={9} fill="none" strokeWidth={1} />
    </g>
  )
}

function Grid({ view, size, dark }: { view: View; size: { w: number; h: number }; dark: boolean }) {
  const step = GRID_STEPS.find((s) => s * view.k >= 11) ?? GRID_STEPS[GRID_STEPS.length - 1]
  const major = step * 5

  const left = (0 - view.tx) / view.k
  const right = (size.w - view.tx) / view.k
  const top = view.ty / view.k
  const bottom = (view.ty - size.h) / view.k

  const lines: { d: string; major: boolean }[] = []
  if ((right - left) / step < 600) {
    for (let x = Math.ceil(left / step) * step; x <= right; x += step) {
      lines.push({ d: `M${x * view.k + view.tx} 0V${size.h}`, major: Math.abs(x % major) < 1e-6 })
    }
  }
  if ((top - bottom) / step < 600) {
    for (let y = Math.ceil(bottom / step) * step; y <= top; y += step) {
      lines.push({
        d: `M0 ${flip(y) * view.k + view.ty}H${size.w}`,
        major: Math.abs(y % major) < 1e-6,
      })
    }
  }

  return (
    <g pointerEvents="none">
      {lines.map((l, i) => (
        <path
          key={i}
          d={l.d}
          stroke={dark ? (l.major ? '#31363d' : '#292d33') : l.major ? '#e3e7ec' : '#eef1f4'}
          strokeWidth={1}
          shapeRendering="crispEdges"
        />
      ))}
    </g>
  )
}

function Measure({
  a,
  b,
  settled,
  px,
}: {
  a: [number, number]
  b: [number, number] | null
  settled: boolean
  px: (v: number) => number
}) {
  const tick = (p: [number, number]) => (
    <g>
      <line x1={p[0] - px(6)} y1={flip(p[1])} x2={p[0] + px(6)} y2={flip(p[1])} stroke="#3182f6" strokeWidth={px(1.4)} />
      <line x1={p[0]} y1={flip(p[1]) - px(6)} x2={p[0]} y2={flip(p[1]) + px(6)} stroke="#3182f6" strokeWidth={px(1.4)} />
    </g>
  )

  if (!b) return <g pointerEvents="none">{tick(a)}</g>

  const dist = Math.hypot(b[0] - a[0], b[1] - a[1])
  const mx = (a[0] + b[0]) / 2
  const my = (flip(a[1]) + flip(b[1])) / 2
  const label = `${Math.round(dist).toLocaleString()} mm`
  const wBox = px(label.length * 7 + 16)

  return (
    <g pointerEvents="none">
      <line
        x1={a[0]}
        y1={flip(a[1])}
        x2={b[0]}
        y2={flip(b[1])}
        stroke="#3182f6"
        strokeWidth={px(settled ? 1.6 : 1.2)}
        strokeDasharray={settled ? undefined : `${px(6)} ${px(4)}`}
      />
      {tick(a)}
      {tick(b)}
      <rect x={mx - wBox / 2} y={my - px(11)} width={wBox} height={px(22)} rx={px(4)} fill="#3182f6" />
      <text x={mx} y={my + px(4)} textAnchor="middle" fontSize={px(12)} fontWeight={600} fill="#fff">
        {label}
      </text>
    </g>
  )
}

function IsoPlan({
  rooms,
  selectedId,
  onPick,
  layers,
  px,
}: {
  rooms: Room[]
  selectedId: string | null
  onPick: (id: string) => void
  layers: LayerState
  px: (v: number) => number
}) {
  const iso = (x: number, y: number, z: number): [number, number] => [
    (x - y) * ISO_C,
    (x + y) * ISO_S - z,
  ]
  const sorted = [...rooms].sort((a, b) => {
    const ca = centroid(a.poly)
    const cb = centroid(b.poly)
    return ca[0] + ca[1] - (cb[0] + cb[1])
  })

  return (
    <>
      {sorted.map((r) => {
        const st = GRADE_STYLE[r.grade]
        const on = selectedId === r.id
        const floorPts = r.poly.map(([x, y]) => iso(x, y, 0))
        const walls = r.poly.map((p, i) => {
          const q = r.poly[(i + 1) % r.poly.length]
          const a = iso(p[0], p[1], 0)
          const b = iso(q[0], q[1], 0)
          const c = iso(q[0], q[1], WALL_H)
          const d = iso(p[0], p[1], WALL_H)
          const front = b[0] - a[0] > 0 || b[1] - a[1] > 0
          return { pts: [a, b, c, d], front }
        })
        return (
          <g
            key={r.id}
            style={{ cursor: 'pointer' }}
            onClick={(e) => {
              e.stopPropagation()
              onPick(r.id)
            }}
          >
            <polygon
              points={floorPts.map((p) => p.join(',')).join(' ')}
              fill={layers.gradeColor ? st.fill : '#f2f4f6'}
              stroke={on ? '#3182f6' : '#d5dae0'}
              strokeWidth={px(on ? 2.2 : 0.9)}
            />
            {walls.map((w, i) => (
              <polygon
                key={i}
                points={w.pts.map((p) => p.join(',')).join(' ')}
                fill={w.front ? '#ffffff' : '#eef1f4'}
                fillOpacity={w.front ? 0.5 : 0.85}
                stroke={on ? '#3182f6' : '#dfe3e8'}
                strokeWidth={px(on ? 1.5 : 0.7)}
              />
            ))}
          </g>
        )
      })}
    </>
  )
}
