import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { aciToHex, ALL_LAYERS, L } from '../cad/layers'
import {
  bboxOfEnt,
  commit,
  dist,
  gripsOf,
  inWindow,
  moveGrip,
  rad,
  redoDoc,
  undoDoc,
  type DocState,
  type Entity,
  type Pt,
} from '../cad/doc'
import {
  COMMANDS,
  parseOptions,
  pickAllAt,
  pickAt,
  resolveWithArgs,
  suggestCommands,
  type Ctx,
  type Req,
  type Res,
  type Preview,
} from '../cad/commands'
import { applyOrtho, applyPolar, findSnap, type SnapHit } from '../cad/osnap'
import { deg, doorPlacement, mirrorEnt, moveEnt, wallFaceSegments } from '../cad/doc'
import { decodeDxf, importDxf } from '../cad/dxfImport'
import { CadCanvas2D, type LayerColors } from './CadCanvas2D'
import { Ribbon, QuickAccess } from './Ribbon'
import { StatusBar } from './StatusBar'
import { ContextMenu, type MenuItem } from './ContextMenu'
import { PropertiesPalette } from './PropertiesPalette'
import { NavBar } from './NavBar'
import { LayerControl, type LayerState } from './LayerControl'
import { TextWindow } from './TextWindow'
import { LayerManager } from './LayerManager'
import { HudPanel } from './HudPanel'
import { PlotDialog } from './PlotDialog'
import { PLOT_STYLES, penFor as ctbPen } from '../cad/ctb'
import type { CadSettings } from '../cad/settings'
import { OSNAP_LABEL } from '../cad/settings'

const flip = (y: number) => -y
const ACI = new Map(ALL_LAYERS.map((l) => [l.name, l.color]))
const colorOf = (e: Entity) => aciToHex(e.color || ACI.get(e.layer) || 7)

interface Props {
  doc: DocState
  setDoc: (d: DocState) => void
  settings: CadSettings
  setSettings: (s: CadSettings) => void
  onOpenOptions: () => void
  onOpenDimStyle: () => void
}

interface View {
  k: number
  tx: number
  ty: number
}

type Pending =
  | { req: Req; resolve: (r: Res) => void }
  | null

export function CadWorkspace({
  doc,
  setDoc,
  settings,
  setSettings,
  onOpenOptions,
  onOpenDimStyle,
}: Props) {
  const hostRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const [size, setSize] = useState({ w: 900, h: 620 })
  const [view, setView] = useState<View>({ k: 0.02, tx: 0, ty: 0 })
  const [cursor, setCursor] = useState<Pt | null>(null)
  const [screenPt, setScreenPt] = useState<Pt | null>(null)
  const [sel, setSel] = useState<string[]>([])
  const [snap, setSnap] = useState<SnapHit | null>(null)
  const [line, setLine] = useState('')
  const [log, setLog] = useState<string[]>([
    'GXPAI 모형 공간. 명령을 입력하거나 ? 를 눌러 목록을 본다.',
  ])
  const [prompt, setPrompt] = useState('명령 입력')
  const [lastCmd, setLastCmd] = useState('')
  /**
   * 창/걸침 선택 상자.
   *   drag  버튼을 누른 채 끌고 있는 중
   *   armed 한 번 클릭해서 첫 구석만 찍힌 상태. 두 번째 클릭을 기다린다.
   * CAD 는 두 방식 다 된다. 하나만 되면 손에 안 맞는다.
   */
  const [band, setBand] = useState<{ a: Pt; b: Pt; mode: 'drag' | 'armed' } | null>(null)
  const [gripDrag, setGripDrag] = useState<{ id: string; index: number; before: Entity[] } | null>(
    null,
  )
  const [panning, setPanning] = useState(false)
  /**
   * 화면을 굴리는 중인가.
   * ★끄는 것(panning)과 달리 휠은 '끝' 이 없다. 손을 떼는 순간이 없어서
   *   마지막 굴림 뒤 잠깐 기다렸다가 끝난 것으로 본다.
   */
  const [wheeling, setWheeling] = useState(false)
  const wheelTimer = useRef<number>()
  /** 커서 아래 후보가 여럿일 때 띄우는 선택 순환 목록 (공식 팁 6) */
  const [cycle, setCycle] = useState<{ at: Pt; items: Entity[] } | null>(null)
  /** 마우스를 올린 객체. 길이를 즉시 보여준다 (공식 팁 5 빠른 측정) */
  const [hover, setHover] = useState<Entity | null>(null)
  /** TRIM 처럼 훑는 명령에서 끌고 지나간 자취 */
  const [trimPath, setTrimPath] = useState<Pt[] | null>(null)
  const [loading, setLoading] = useState<string | null>(null)
  /** 도면에서 읽어온 레이어 색 */
  const [layerColors, setLayerColors] = useState<LayerColors>(new Map())
  /** 도면에서 읽어온 레이어의 색번호. 선가중치를 CTB 에서 찾을 때 쓴다. */
  const [layerAci, setLayerAci] = useState<Map<string, number>>(new Map())
  /** 레이어별 선종류와 도면 전체 선종류 축척. 도면에서 읽어 온다. */
  const [layerLtype, setLayerLtype] = useState<Map<string, string>>(new Map())
  const [ltScale, setLtScale] = useState(1)
  const [drawnCount, setDrawnCount] = useState(0)
  const [ribTab, setRibTab] = useState('홈')
  const [ribCollapsed, setRibCollapsed] = useState(false)
  const [space, setSpace] = useState('모형')
  const [docName, setDocName] = useState('Drawing1.dwg')
  const [menu, setMenu] = useState<{ at: [number, number]; items: MenuItem[] } | null>(null)
  const [propsOpen, setPropsOpen] = useState(false)
  const [textWin, setTextWin] = useState(false)
  const [layManOpen, setLayManOpen] = useState(false)
  const [plotOpen, setPlotOpen] = useState(false)
  const [ctbId, setCtbId] = useState('dean')
  /**
   * 명령 이력. 위 화살표로 되불러 온다.
   * ★오토캐드를 쓰던 사람은 같은 명령을 반복할 때 위 화살표를 누른다.
   *   Enter 로 직전 명령을 되풀이하는 것과는 다르다. 그건 하나뿐이고
   *   이력은 몇 단계 뒤까지 거슬러 간다.
   */
  const history = useRef<string[]>([])
  const histIdx = useRef(-1)
  const [curLayer, setCurLayer] = useState<string>(L.gxpRoom.name)
  // ctx 는 한 번 만들어 두고 쓰므로 현재 레이어를 ref 로 들고 있어야 최신 값이 간다.
  const curLayerRef = useRef(curLayer)
  curLayerRef.current = curLayer
  /**
   * 도면층 켜기·동결·잠금 상태. 이름만 들고 있는다.
   * ★끄면 화면에서 실제로 사라져야 하고 잠그면 실제로 안 잡혀야 한다.
   *   안 그러면 스위치가 아니라 장식이다.
   */
  const [layerFlags, setLayerFlags] = useState<Record<string, { on: boolean; frozen: boolean; locked: boolean }>>({})
  /**
   * 도면층 목록. 읽어온 도면의 레이어와 우리 표준 레이어를 합친다.
   * 도면을 열었는데 특성 창에 우리 레이어만 나오면 원래 레이어로 되돌릴 길이 없다.
   */
  const layerNames = useMemo(() => {
    const set = new Set<string>(ALL_LAYERS.map((l) => l.name))
    for (const k of layerColors.keys()) set.add(k)
    for (const e of doc.entities) set.add(e.layer)
    return [...set].sort((a, b) => a.localeCompare(b, 'ko'))
  }, [layerColors, doc.entities])

  const layerStates = useMemo<LayerState[]>(
    () =>
      layerNames.map((name) => {
        const f = layerFlags[name] ?? { on: true, frozen: false, locked: false }
        return {
          name,
          color: layerColors.get(name) ?? aciToHex(ACI.get(name) ?? 7),
          ...f,
        }
      }),
    [layerNames, layerFlags, layerColors],
  )

  /**
   * 도면층별 객체 수.
   * ★검수에서 제일 중요한 숫자다. 어느 레이어가 도면의 본체인지 이걸로 안다.
   *   실측에서 전기 레이어 하나가 53만 개였다. 그걸 모르고 벽으로 쓴 적이 있다.
   */
  const layerCounts = useMemo(() => {
    const m = new Map<string, number>()
    for (const e of doc.entities) m.set(e.layer, (m.get(e.layer) ?? 0) + 1)
    return m
  }, [doc.entities])

  /**
   * 색번호 → 출력 선굵기(mm). 지금 고른 CTB 에서 가져온다.
   * ★같은 도면도 CTB 를 바꾸면 굵기가 달라진다. 그게 CTB 가 하는 일이다.
   */
  const lwFor = useMemo(() => {
    const t = PLOT_STYLES.find((p) => p.id === ctbId) ?? PLOT_STYLES[0]
    return (aci: number) => ctbPen(t, aci).lw
  }, [ctbId])

  /** 화면에서 뺄 도면층. 끈 것과 동결한 것. */
  const hiddenLayers = useMemo(
    () => new Set(layerStates.filter((l) => !l.on || l.frozen).map((l) => l.name)),
    [layerStates],
  )

  /**
   * 고를 수 있는 객체만 남긴 목록.
   * 꺼진 도면층은 안 보이니 못 고르고, 잠근 도면층은 보이지만 못 고른다.
   * ★선택 경로가 여러 군데(클릭·창선택·훑기)라 한 곳만 고치면 나머지가 뚫린다.
   *   그래서 목록을 하나 만들어 선택하는 곳에서는 전부 이것만 쓴다.
   */
  const pickable = useMemo(() => {
    const locked = new Set(layerStates.filter((l) => l.locked).map((l) => l.name))
    if (locked.size === 0 && hiddenLayers.size === 0) return doc.entities
    return doc.entities.filter((e) => !locked.has(e.layer) && !hiddenLayers.has(e.layer))
  }, [doc.entities, layerStates, hiddenLayers])
  /** 축척 비율을 클릭으로 줄 때의 기준 길이. 처음 움직인 거리를 1 로 본다. */
  const refLen = useRef(0)
  const fileRef = useRef<HTMLInputElement>(null)

  const pending = useRef<Pending>(null)
  const selBuf = useRef<string[]>([])
  const docRef = useRef(doc)
  docRef.current = doc

  const say = useCallback((s: string) => setLog((l) => [...l.slice(-200), s]), [])

  // ── 뷰포트 ───────────────────────────────────────────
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

  /**
   * DXF 를 읽어 화면에 올린다.
   * 큰 파일은 수십만 개가 나오므로 읽는 동안 화면을 막고 진행을 알린다.
   */
  const openDxf = useCallback(
    async (file: File) => {
      setLoading(`${file.name} 읽는 중`)
      await new Promise((r) => setTimeout(r, 30)) // 화면이 먼저 갱신되게
      try {
        const buf = await file.arrayBuffer()
        const t0 = performance.now()
        const text = decodeDxf(buf)
        const r = importDxf(text)
        const ms = Math.round(performance.now() - t0)
        const lc: LayerColors = new Map()
        const la = new Map<string, number>()
        const lt = new Map<string, string>()
        for (const l of r.layers) {
          lc.set(l.name, aciToHex(l.color))
          la.set(l.name, l.color)
          lt.set(l.name, l.ltype)
        }
        setLayerColors(lc)
        setLayerAci(la)
        setLayerLtype(lt)
        setLtScale(r.ltScale)
        setDoc({ entities: r.entities, undo: [], redo: [] })
        docRef.current = { entities: r.entities, undo: [], redo: [] }
        setSel([])
        selBuf.current = []
        // 제목줄과 파일 탭에 실제 파일명을 띄운다. 도면을 열었는데
        // 위쪽이 Drawing1 그대로면 어느 도면을 보는지 알 수 없다.
        setDocName(file.name)
        say(`${file.name} 를 읽었다. ${ms}ms`)
        say(
          `  객체 ${r.entities.length.toLocaleString()}개 (모델공간 ${r.stats.modelSpace.toLocaleString()}, 블록 안 ${r.stats.fromBlocks.toLocaleString()})`,
        )
        say(`  블록 정의 ${r.stats.blocks} · 최대 중첩 ${r.stats.maxDepth}단 · 레이어 ${r.layers.length} · LTSCALE ${r.ltScale}`)
        r.warnings.forEach((w) => say(`  ${w}`))
        setTimeout(zoomExtentsRef.current, 30)
      } catch (err) {
        say(`읽지 못했다: ${err instanceof Error ? err.message : String(err)}`)
      } finally {
        setLoading(null)
      }
    },
    [say, setDoc],
  )

  // 딸린 타이머를 치운다. 안 그러면 화면을 떠난 뒤에도 상태를 건드린다.
  useEffect(() => () => window.clearTimeout(wheelTimer.current), [])

  const zoomExtentsRef = useRef<() => void>(() => {})

  const zoomExtents = useCallback(() => {
    const ents = docRef.current.entities
    if (ents.length === 0) return
    let minX = Infinity
    let minY = Infinity
    let maxX = -Infinity
    let maxY = -Infinity
    for (const e of ents) {
      const bb = bboxOfEnt(e)
      minX = Math.min(minX, bb.min[0])
      minY = Math.min(minY, bb.min[1])
      maxX = Math.max(maxX, bb.max[0])
      maxY = Math.max(maxY, bb.max[1])
    }
    const pad = 60
    const k = Math.min((size.w - pad * 2) / (maxX - minX), (size.h - pad * 2 - 120) / (maxY - minY))
    setView({
      k,
      tx: (size.w - (maxX - minX) * k) / 2 - minX * k,
      ty: (size.h - 120 - (maxY - minY) * k) / 2 - flip(maxY) * k,
    })
  }, [size])

  zoomExtentsRef.current = zoomExtents

  useEffect(() => {
    zoomExtents()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [size.w, size.h])

  const toWorld = useCallback(
    (px: number, py: number): Pt => [(px - view.tx) / view.k, -((py - view.ty) / view.k)],
    [view],
  )
  const toScreen = useCallback(
    (p: Pt): Pt => [p[0] * view.k + view.tx, flip(p[1]) * view.k + view.ty],
    [view],
  )
  const px = (v: number) => v / view.k

  // ── 명령 실행 ────────────────────────────────────────
  /** 이번 명령에서 아직 미리 선택분을 쓰지 않았는가 */
  const pickFirst = useRef(false)

  /** CAD 프롬프트는 기본값을 <> 안에 보여주고 Enter 로 받는다. */
  const promptText = (req: Req) => {
    if ((req.kind === 'num' || req.kind === 'text') && req.def !== undefined) {
      return `${req.msg} <${req.def}>`
    }
    /*
     * ★선택 프롬프트는 끝내는 방법을 같이 적는다.
     *   오토캐드를 쓰던 사람은 Enter 로 끝낸다는 걸 알지만 처음 쓰는 사람은 모른다.
     *   고르고 나서 아무 일도 안 일어나면 "이 명령은 안 되는구나" 로 끝난다.
     */
    if (req.kind === 'select') return `${req.msg} (고른 뒤 Enter · ALL 이면 전체)`
    return req.msg
  }

  const ask = useCallback((req: Req): Promise<Res> => {
    if (req.kind === 'select') {
      // 명령을 치기 전에 이미 골라 둔 것이 있으면 그대로 쓴다.
      // AutoCAD 가 PICKFIRST 로 하는 일이다. 이게 없으면
      // "드래그로 고르고 E 를 눌렀는데 아무것도 안 지워진다"가 된다.
      if (pickFirst.current && selBuf.current.length > 0) {
        pickFirst.current = false
        const ids = [...selBuf.current]
        setPrompt(promptText(req))
        return Promise.resolve({ ids })
      }
      selBuf.current = []
      setSel([])
    }
    setPrompt(promptText(req))
    if (req.kind === 'num' && req.numFrom === 'factor') refLen.current = 0
    return new Promise<Res>((resolve) => {
      pending.current = { req, resolve }
    })
  }, [])

  const ctx: Ctx = useMemo(
    () => ({
      ents: () => docRef.current.entities,
      setEnts: (next) => {
        const d = commit(docRef.current, next)
        docRef.current = d
        setDoc(d)
      },
      sel: () => selBuf.current,
      setSel: (ids) => {
        selBuf.current = ids
        setSel(ids)
      },
      log: say,
      // ★새로 그리는 것은 **현재 도면층**에 놓인다.
      //   전에는 늘 GXP-ROOM 에 박혀 있었다. 그러면 리본의 도면층 콤보를 바꿔도
      //   그린 것이 딴 데로 가서, 콤보가 아무 일도 안 하는 장식이 된다.
      layer: curLayerRef.current,
      ui: (action) => {
        if (action === 'options') onOpenOptions()
        else if (action === 'dimstyle') onOpenDimStyle()
        else if (action === 'zoomExtents') zoomExtents()
        else if (action === 'layer') {
          // ★명령행에 목록을 뿌리던 것을 표로 바꿨다.
          //   남의 도면은 도면층이 160종을 넘는다. 흘러가는 글자로는 못 본다.
          setLayManOpen(true)
        } else if (action === 'undo') {
          const d = undoDoc(docRef.current)
          if (d) {
            docRef.current = d
            setDoc(d)
            say('되돌렸다.')
          } else say('되돌릴 것이 없다.')
        } else if (action === 'redo') {
          const d = redoDoc(docRef.current)
          if (d) {
            docRef.current = d
            setDoc(d)
            say('다시 실행했다.')
          } else say('다시 실행할 것이 없다.')
        }
      },
    }),
    [say, setDoc, onOpenOptions, onOpenDimStyle, zoomExtents],
  )

  const running = useRef(false)

  const runCommand = useCallback(
    async (raw: string) => {
      /*
       * 화면만 여닫는 명령은 명령 엔진을 안 탄다.
       * 명령 엔진은 프롬프트를 주고받는 대화용이라 팔레트를 여는 데는 안 맞는다.
       * 그래도 명령행에 PROPERTIES 를 쳐서 열 수 있어야 한다. 리본도 같은 길을 쓴다.
       */
      const ui = raw.trim().toUpperCase()
      if (ui === 'PROPERTIES' || ui === 'PR' || ui === 'CH' || ui === 'MO') {
        setLastCmd(raw)
        setPropsOpen(true)
        say('명령: PROPERTIES')
        return
      }
      if (ui === 'PROPERTIESCLOSE' || ui === 'PRCLOSE') {
        setPropsOpen(false)
        return
      }
      if (ui === 'PLOT' || ui === 'PRINT' || ui === 'PUBLISH') {
        setLastCmd(raw)
        setPlotOpen(true)
        say('명령: PLOT')
        return
      }

      const { cmd, args } = resolveWithArgs(raw)
      if (!cmd) {
        say(`명령: ${raw}`)
        say(`알 수 없는 명령 "${raw.trim().toUpperCase()}". ? 를 입력하면 목록이 나온다.`)
        return
      }
      setLastCmd(raw)
      // 같은 것을 연달아 두 번 넣지 않는다. 이력이 같은 글자로 채워지면 못 쓴다.
      if (history.current[history.current.length - 1] !== raw) history.current.push(raw)
      histIdx.current = -1
      say(`명령: ${cmd.name}`)
      running.current = true
      // 명령을 시작할 때 화면에 이미 골라 둔 것이 있으면 그것을 첫 선택으로 넘긴다.
      pickFirst.current = selBuf.current.length > 0
      const gen = cmd.run(ctx)
      // 한 줄에 같이 친 인수를 앞쪽 프롬프트가 차례로 먹는다. "ZOOM E" 가 이렇게 돈다.
      const queue = [...args]
      try {
        let res: Res = {}
        for (;;) {
          const step = gen.next(res)
          if (step.done) break
          const pre = queue.shift()
          if (pre !== undefined) {
            const req = step.value
            const n = Number(pre)
            res =
              req.kind === 'num' && Number.isFinite(n)
                ? { num: n }
                : req.kind === 'text'
                  ? { str: pre }
                  : { key: pre.toUpperCase() }
            continue
          }
          res = await ask(step.value)
        }
      } catch {
        say('*취소*')
      } finally {
        running.current = false
        pending.current = null
        setPrompt('명령 입력')
        setBand(null)
        selBuf.current = []
      }
    },
    [ask, ctx, say],
  )

  const cancel = useCallback(() => {
    if (pending.current) {
      const p = pending.current
      pending.current = null
      p.resolve({})
    }
    running.current = false
    setBand(null)
    setPrompt('명령 입력')
    setLine('')
    setSel([])
    selBuf.current = []
  }, [])

  /** Enter / Space 를 받았을 때. CAD 에서 이 둘은 같은 키다. */
  const accept = useCallback(() => {
    const p = pending.current
    if (p) {
      pending.current = null
      if (p.req.kind === 'select') p.resolve({ ids: selBuf.current })
      else if (p.req.kind === 'num' && p.req.def !== undefined) p.resolve({ num: p.req.def })
      else if (p.req.kind === 'keyword') p.resolve({ key: p.req.opts[0]?.key })
      else p.resolve({})
      return
    }
    if (line.trim()) {
      const t = line
      setLine('')
      void runCommand(t)
      return
    }
    // 빈 상태에서 Enter/Space 는 직전 명령을 다시 실행한다. CAD 관례다.
    if (lastCmd) void runCommand(lastCmd)
  }, [line, lastCmd, runCommand])

  /** 명령행에 값을 쳐서 넣는 경우 (좌표·거리·각도·문자) */
  const submitTyped = useCallback(() => {
    const p = pending.current
    const t = line.trim()
    if (!p) {
      accept()
      return
    }
    if (!t) {
      accept()
      return
    }
    setLine('')
    pending.current = null
    const up = t.toUpperCase()

    /*
     * ★선택을 묻는 중에 글자를 친 경우.
     *   이 갈래가 없어서 명령이 통째로 멈춰 있었다. pending 은 비워 놓고
     *   아무도 응답을 안 주니 EXPLODE 가 영영 기다린다.
     *   화면에는 아무 일도 안 일어나고 오류도 안 난다. 제일 찾기 어려운 종류다.
     */
    if (p.req.kind === 'select') {
      if (up === 'ALL') {
        const all = docRef.current.entities.map((x) => x.id)
        selBuf.current = all
        setSel(all)
        p.resolve({ ids: all })
        return
      }
      // 그 밖의 글자는 무시하고 지금까지 고른 것으로 넘긴다
      p.resolve({ ids: selBuf.current })
      return
    }

    if (p.req.kind === 'keyword') {
      p.resolve({ key: up })
      return
    }
    if (p.req.kind === 'text') {
      p.resolve({ str: t })
      return
    }
    if (p.req.kind === 'num') {
      const n = Number(t)
      p.resolve(Number.isFinite(n) ? { num: n } : {})
      return
    }
    if (p.req.kind === 'point') {
      // 옵션 키워드 먼저
      if (/^[A-Z]$/.test(up)) {
        p.resolve({ key: up })
        return
      }
      // 절대좌표 "x,y" 또는 상대좌표 "@dx,dy"
      const rel = t.startsWith('@')
      const body = rel ? t.slice(1) : t
      const m = body.split(',')
      if (m.length === 2) {
        const x = Number(m[0])
        const y = Number(m[1])
        if (Number.isFinite(x) && Number.isFinite(y)) {
          const base = p.req.base ?? [0, 0]
          p.resolve({ pt: rel ? [base[0] + x, base[1] + y] : [x, y] })
          return
        }
      }
      // 거리만 친 경우: 기준점에서 커서 방향으로 그 거리
      const d = Number(body)
      if (Number.isFinite(d) && p.req.base && cursor) {
        const b = p.req.base
        const a = Math.atan2(cursor[1] - b[1], cursor[0] - b[0])
        p.resolve({ pt: [b[0] + d * Math.cos(a), b[1] + d * Math.sin(a)] })
        return
      }
    }
    p.resolve({})
  }, [line, accept, cursor])

  // ── 입력 좌표 확정 ────────────────────────────────────
  const resolvePoint = useCallback(
    (raw: Pt): Pt => {
      let p = raw
      const base = pending.current?.req.kind === 'point' ? pending.current.req.base : undefined
      // 객체 스냅이 제일 세다. 객체에 물렸으면 격자·직교를 무시한다. CAD 관례다.
      if (snap) return snap.pt
      if (base) {
        if (settings.orthoOn) p = applyOrtho(base, p)
        else if (settings.polarOn) p = applyPolar(base, p, settings.polarAngle)
      }
      // 격자 스냅(F9). 직교·극좌표 뒤에 건다. 순서를 바꾸면 각도가 틀어진다.
      if (settings.snapOn && settings.snapStep > 0) {
        const s = settings.snapStep
        p = [Math.round(p[0] / s) * s, Math.round(p[1] / s) * s]
      }
      return p
    },
    [snap, settings],
  )

  // ── 포인터 ───────────────────────────────────────────
  const drag = useRef<{ x: number; y: number; tx: number; ty: number; moved: boolean } | null>(null)
  const downPt = useRef<Pt | null>(null)

  const onPointerDown = (e: React.PointerEvent) => {
    if (!(e.target as Element).closest?.('svg.cad-svg')) return
    const rect = hostRef.current!.getBoundingClientRect()
    const sp: Pt = [e.clientX - rect.left, e.clientY - rect.top]
    const wp = resolvePoint(toWorld(sp[0], sp[1]))

    // 가운데 버튼 = 화면 이동 (CAD 관례)
    if (e.button === 1) {
      e.preventDefault()
      setPanning(true)
      drag.current = { x: e.clientX, y: e.clientY, tx: view.tx, ty: view.ty, moved: false }
      ;(e.target as Element).setPointerCapture?.(e.pointerId)
      return
    }
    if (e.button !== 0) return
    ;(e.target as Element).setPointerCapture?.(e.pointerId)

    const p = pending.current

    // 훑어서 자르는 명령이면 자취를 모으기 시작한다
    if (p?.req.kind === 'point' && p.req.preview?.kind === 'trimpath') {
      setTrimPath([wp])
      return
    }
    // 점을 묻는 중이면 좌표를 준다
    if (p?.req.kind === 'point') {
      pending.current = null
      p.resolve({ pt: wp })
      return
    }
    // 숫자를 묻는 중이어도 클릭으로 줄 수 있다. 반지름·각도를 매번 타이핑할 수는 없다.
    if (p?.req.kind === 'num' && p.req.numFrom && p.req.base) {
      const b = p.req.base
      pending.current = null
      const d = Math.hypot(wp[0] - b[0], wp[1] - b[1])
      if (p.req.numFrom === 'angle') p.resolve({ num: deg(Math.atan2(wp[1] - b[1], wp[0] - b[0])) })
      else if (p.req.numFrom === 'factor') p.resolve({ num: d / (refLen.current || d || 1) })
      else p.resolve({ num: d })
      return
    }

    // 그립 잡기 (명령이 없을 때만)
    if (!p && sel.length > 0) {
      const tol = px(settings.gripSize)
      for (const id of sel) {
        const ent = doc.entities.find((x) => x.id === id)
        if (!ent) continue
        const gi = gripsOf(ent).findIndex((g) => dist(g, wp) <= tol)
        if (gi >= 0) {
          // 끌기 시작 직전 상태를 들고 있다가 놓을 때 되돌리기 한 단계로 만든다.
          setGripDrag({ id, index: gi, before: doc.entities })
          return
        }
      }
    }

    // 선택
    const tol = px(settings.pickbox)
    const cands = pickAllAt(pickable, wp, tol)
    if (cands.length > 1 && !e.shiftKey) {
      // 겹쳐 있으면 무엇을 집을지 사람이 고르게 한다. 자동으로 하나 고르면 늘 틀린 걸 집는다.
      setCycle({ at: sp, items: cands })
      return
    }
    const hit = cands[0] ?? null
    if (hit) {
      const next = e.shiftKey
        ? selBuf.current.filter((x) => x !== hit.id)
        : selBuf.current.includes(hit.id)
          ? selBuf.current
          : [...selBuf.current, hit.id]
      selBuf.current = next
      setSel(next)
      // 고른 개수를 프롬프트에 바로 보여준다. 골라졌는지 아닌지가 눈에 보여야 한다.
      if (pending.current?.req.kind === 'select') {
        setPrompt(`${promptText(pending.current.req)} — ${next.length}개`)
      }
      return
    }
    // 첫 클릭으로 구석이 찍혀 있으면 이번 클릭이 두 번째 구석이다
    if (band?.mode === 'armed') {
      finishBand(band.a, wp)
      return
    }
    // 빈 곳 → 윈도우/걸침 선택 시작
    downPt.current = wp
    setBand({ a: wp, b: wp, mode: 'drag' })
  }

  const onPointerMove = (e: React.PointerEvent) => {
    const rect = hostRef.current!.getBoundingClientRect()
    const sp: Pt = [e.clientX - rect.left, e.clientY - rect.top]
    setScreenPt(sp)
    const raw = toWorld(sp[0], sp[1])

    if (drag.current) {
      const d = drag.current
      setView((v) => ({ ...v, tx: d.tx + (e.clientX - d.x), ty: d.ty + (e.clientY - d.y) }))
      return
    }

    // 오스냅 탐색
    if (settings.osnapOn && !band) {
      const base = pending.current?.req.kind === 'point' ? pending.current.req.base : undefined
      setSnap(findSnap(doc.entities, raw, px(settings.osnapSize + 4), settings.osnapModes, base))
    } else {
      setSnap(null)
    }

    setCursor(resolvePoint(raw))
    // 축척을 클릭으로 줄 때, 처음 잡힌 거리를 1배로 삼는다
    const pr = pending.current?.req
    if (pr?.kind === 'num' && pr.numFrom === 'factor' && pr.base && !refLen.current) {
      const d0 = dist(pr.base, raw)
      if (d0 > 1) refLen.current = d0
    }
    if (!band && !gripDrag && !pending.current) {
      setHover(pickAt(pickable, raw, px(settings.pickbox)) ?? null)
    }

    if (trimPath) {
      const last = trimPath[trimPath.length - 1]
      // 너무 촘촘하면 점이 폭발한다. 화면 4px 마다 하나씩만 남긴다.
      if (dist(last, raw) > px(4)) setTrimPath([...trimPath, raw])
    }
    if (band) setBand({ a: band.a, b: raw, mode: band.mode })
    if (gripDrag) {
      const ent = doc.entities.find((x) => x.id === gripDrag.id)
      if (ent) {
        const moved = moveGrip(ent, gripDrag.index, resolvePoint(raw))
        setDoc({ ...doc, entities: doc.entities.map((x) => (x.id === ent.id ? moved : x)) })
      }
    }
  }

  const onPointerUp = () => {
    if (trimPath) {
      const p = pending.current
      const path = trimPath
      setTrimPath(null)
      if (p) {
        pending.current = null
        p.resolve(path.length > 1 ? { path } : { pt: path[0] })
      }
      return
    }
    if (drag.current) {
      drag.current = null
      setPanning(false)
      return
    }
    if (gripDrag) {
      setDoc({
        entities: doc.entities,
        undo: [...doc.undo.slice(-49), gripDrag.before],
        redo: [],
      })
      setGripDrag(null)
      return
    }
    if (band && band.mode === 'drag') {
      const a = band.a
      const b = band.b
      if (dist(a, b) > px(4)) {
        // 끌어서 놓은 경우. 여기서 확정한다.
        finishBand(a, b)
      } else {
        // 누르고 바로 뗀 경우. 첫 구석만 찍고 두 번째 클릭을 기다린다.
        setBand({ a, b, mode: 'armed' })
      }
      downPt.current = null
    }
  }

  /** 두 구석이 정해졌을 때 실제로 선택을 확정한다. */
  const finishBand = (a: Pt, b: Pt) => {
    const crossing = b[0] < a[0]
    const min: Pt = [Math.min(a[0], b[0]), Math.min(a[1], b[1])]
    const max: Pt = [Math.max(a[0], b[0]), Math.max(a[1], b[1])]
    const hits = pickable.filter((e) => inWindow(e, min, max, crossing)).map((e) => e.id)
    // 이어서 고르는 경우 기존 선택에 더한다. CAD 에서 선택은 쌓인다.
    const merged = [...new Set([...selBuf.current, ...hits])]
    selBuf.current = merged
    if (pending.current?.req.kind === 'select') {
      setPrompt(`${promptText(pending.current.req)} — ${merged.length}개`)
    }
    setSel(merged)
    say(`${hits.length}개를 찾았다 (${crossing ? '걸침' : '윈도우'}). 모두 ${merged.length}개`)
    setBand(null)
  }

  /** 화면 가운데를 기준으로 확대·축소. 탐색 막대 버튼이 쓴다. */
  const zoomBy = useCallback(
    (r: number) => {
      const cx = size.w / 2
      const cy = size.h / 2
      setView((v) => ({ k: v.k * r, tx: cx - (cx - v.tx) * r, ty: cy - (cy - v.ty) * r }))
    },
    [size],
  )

  const onWheel = (e: React.WheelEvent) => {
    if (!(e.target as Element).closest?.('svg.cad-svg')) return
    setWheeling(true)
    window.clearTimeout(wheelTimer.current)
    // 마지막 굴림에서 120ms 지나면 멈춘 것으로 본다. 그때 제대로 다시 그린다.
    wheelTimer.current = window.setTimeout(() => setWheeling(false), 120)
    const rect = hostRef.current!.getBoundingClientRect()
    const cx = e.clientX - rect.left
    const cy = e.clientY - rect.top
    setView((v) => {
      const k = Math.max(1e-5, v.k * Math.exp(-e.deltaY * 0.0015))
      const r = k / v.k
      return { k, tx: cx - (cx - v.tx) * r, ty: cy - (cy - v.ty) * r }
    })
  }

  // 오른쪽 버튼 = Enter (CAD 기본값)
  /**
   * 우클릭 상황별 메뉴를 만든다.
   * 명령 중이면 그 명령의 옵션, 선택이 있으면 편집, 아무것도 없으면 기본.
   */
  const onContextMenu = (e: React.MouseEvent) => {
    e.preventDefault()
    const at: [number, number] = [e.clientX, e.clientY]
    const p = pending.current
    const items: MenuItem[] = []

    if (p) {
      items.push({ kind: 'item', label: '확인', hint: 'Enter', run: accept })
      const opts = parseOptions(p.req.msg)
      if (opts.length > 0) {
        items.push({ kind: 'sep' })
        for (const o of opts)
          items.push({
            kind: 'item',
            label: o.label,
            hint: o.key,
            run: () => {
              const q = pending.current
              if (!q) return
              pending.current = null
              q.resolve({ key: o.key })
            },
          })
      }
      items.push({ kind: 'sep' })
      items.push({ kind: 'item', label: '취소', hint: 'Esc', run: cancel })
    } else if (sel.length > 0) {
      const go = (c: string) => () => void runCommand(c)
      items.push({ kind: 'item', label: `반복 ${lastCmd || ''}`.trim(), hint: 'Enter', run: () => { if (lastCmd) void runCommand(lastCmd) }, disabled: !lastCmd })
      items.push({ kind: 'sep' })
      items.push({ kind: 'item', label: '이동', hint: 'M', run: go('MOVE') })
      items.push({ kind: 'item', label: '복사 선택', hint: 'CO', run: go('COPY') })
      items.push({ kind: 'item', label: '축척', hint: 'SC', run: go('SCALE') })
      items.push({ kind: 'item', label: '회전', hint: 'RO', run: go('ROTATE') })
      items.push({ kind: 'item', label: '대칭', hint: 'MI', run: go('MIRROR') })
      items.push({ kind: 'sep' })
      items.push({ kind: 'item', label: '지우기', hint: 'Delete', run: go('ERASE') })
      items.push({ kind: 'item', label: '유사 선택', run: go('SELECTSIMILAR') })
      items.push({ kind: 'sep' })
      items.push({ kind: 'item', label: '선택 취소', hint: 'Esc', run: () => { setSel([]); selBuf.current = [] } })
      items.push({ kind: 'item', label: '특성', hint: 'Ctrl+1', run: go('PROPERTIES') })
    } else {
      items.push({ kind: 'item', label: `반복 ${lastCmd || ''}`.trim(), hint: 'Enter', run: () => { if (lastCmd) void runCommand(lastCmd) }, disabled: !lastCmd })
      items.push({ kind: 'sep' })
      items.push({ kind: 'item', label: '명령 취소', hint: 'Ctrl+Z', run: () => void runCommand('UNDO') })
      items.push({ kind: 'item', label: '명령 복구', hint: 'Ctrl+Y', run: () => void runCommand('REDO') })
      items.push({ kind: 'sep' })
      items.push({ kind: 'item', label: '초점이동', run: () => void runCommand('PAN') })
      items.push({ kind: 'item', label: '줌', run: () => void runCommand('ZOOM') })
      items.push({ kind: 'item', label: '범위 줌', run: () => void runCommand('ZOOM E') })
      items.push({ kind: 'sep' })
      items.push({ kind: 'item', label: '옵션', hint: 'OP', run: onOpenOptions })
    }
    setMenu({ at, items })
  }

  // ── 키보드 ───────────────────────────────────────────
  useEffect(() => {
    const el = inputRef.current
    if (!el) return
    const focus = () => el.focus()
    focus()
    const t = setInterval(() => {
      if (document.activeElement !== el && !document.querySelector('.modal')) focus()
    }, 400)
    return () => clearInterval(t)
  }, [])

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    /*
     * F 키 토글.
     * ★F9 는 그리드가 아니라 **스냅**이다. 전에 F7 과 같은 데 물려 있었다.
     *   오토캐드를 쓰던 사람은 F9 를 누르고 스냅이 켜지길 기다린다.
     *   엉뚱한 게 켜지면 "비슷한데 다른 프로그램" 이라는 인상이 그때 굳는다.
     */
    const fkeys: Record<string, [keyof CadSettings, string]> = {
      F3: ['osnapOn', '객체스냅'],
      F7: ['gridOn', '그리드'],
      F8: ['orthoOn', '직교'],
      F9: ['snapOn', '스냅'],
      F10: ['polarOn', '극좌표'],
      F11: ['otrackOn', '객체스냅추적'],
      F12: ['dynOn', '동적입력'],
    }
    if (fkeys[e.key]) {
      e.preventDefault()
      const [key, label] = fkeys[e.key]
      const next = { ...settings, [key]: !settings[key] } as CadSettings
      setSettings(next)
      say(`<${label} ${next[key] ? '켜기' : '끄기'}>`)
      return
    }
    // ── 자동완성 목록 조작 ──
    if (suggestions.length > 0 && !pending.current) {
      if (e.key === 'ArrowDown') {
        e.preventDefault()
        setSugIdx((i) => (i + 1) % suggestions.length)
        return
      }
      if (e.key === 'ArrowUp') {
        e.preventDefault()
        setSugIdx((i) => (i <= 0 ? suggestions.length - 1 : i - 1))
        return
      }
      if (e.key === 'Tab') {
        // Tab 은 고른 것을 명령행에 채워 넣기만 한다. 실행은 Enter 가 한다.
        e.preventDefault()
        const c = suggestions[Math.max(0, sugIdx)]
        if (c) setLine(c.aliases[0] ?? c.name)
        return
      }
      if ((e.key === 'Enter' || e.key === ' ') && sugIdx >= 0) {
        e.preventDefault()
        const c = suggestions[sugIdx]
        setLine('')
        setSugIdx(-1)
        if (c) void runCommand(c.aliases[0] ?? c.name)
        return
      }
    }

    // 자동완성 목록이 없을 때 화살표는 명령 이력을 거슬러 간다
    if (suggestions.length === 0 && !pending.current && (e.key === 'ArrowUp' || e.key === 'ArrowDown')) {
      const h = history.current
      if (h.length === 0) return
      e.preventDefault()
      if (e.key === 'ArrowUp') {
        histIdx.current = histIdx.current < 0 ? h.length - 1 : Math.max(0, histIdx.current - 1)
      } else {
        if (histIdx.current < 0) return
        histIdx.current = histIdx.current + 1
        if (histIdx.current >= h.length) {
          histIdx.current = -1
          setLine('')
          return
        }
      }
      setLine(h[histIdx.current])
      return
    }

    if (e.key === 'Escape') {
      e.preventDefault()
      if (suggestions.length > 0 && sugIdx >= 0) {
        setSugIdx(-1)
        return
      }
      if (cycle) {
        setCycle(null)
        return
      }
      if (band) {
        setBand(null)
        return
      }
      say('*취소*')
      cancel()
      return
    }
    // Ctrl+P 플롯. CTB 를 고르는 자리가 여기다.
    if (e.ctrlKey && e.key.toLowerCase() === 'p') {
      e.preventDefault()
      setPlotOpen(true)
      return
    }
    // Ctrl+1 특성 팔레트. 오토캐드에서 제일 많이 쓰는 단축키 축에 든다.
    if (e.ctrlKey && e.key === '1') {
      e.preventDefault()
      setPropsOpen((v) => !v)
      return
    }
    // Ctrl+A 전체 선택 (공식 표)
    if (e.ctrlKey && e.key.toLowerCase() === 'a') {
      e.preventDefault()
      const all = doc.entities.map((x) => x.id)
      selBuf.current = all
      setSel(all)
      say(`${all.length}개를 선택했다.`)
      return
    }
    /*
     * F2 문자 윈도우.
     * ★전에는 명령행 줄 수만 늘렸다. 검수 결과가 수십 줄이면 그래도 위로 흘러간다.
     *   오토캐드처럼 이력 전체를 담은 창을 연다. 거기서 골라 복사할 수 있어야 한다.
     */
    if (e.key === 'F2') {
      e.preventDefault()
      setTextWin((v) => !v)
      return
    }
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      submitTyped()
      return
    }
    if (e.key === 'Delete' && !pending.current && sel.length > 0) {
      e.preventDefault()
      const s = new Set(sel)
      const d = commit(doc, doc.entities.filter((x) => !s.has(x.id)))
      docRef.current = d
      setDoc(d)
      setSel([])
      selBuf.current = []
      say(`${s.size}개를 지웠다.`)
      return
    }
    if (e.key === '?' && !line) {
      e.preventDefault()
      COMMANDS.forEach((c) => say(`  ${c.aliases.join(', ').padEnd(8)} ${c.name.padEnd(14)} ${c.desc}`))
      return
    }
    if (e.ctrlKey && e.key.toLowerCase() === 'z') {
      e.preventDefault()
      ctx.ui('undo')
      return
    }
    if (e.ctrlKey && e.key.toLowerCase() === 'y') {
      e.preventDefault()
      ctx.ui('redo')
    }
  }

  // ── 그리기 ───────────────────────────────────────────
  const gridStep = useMemo(() => {
    const steps = [10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000]
    return steps.find((s) => s * view.k >= 12) ?? steps[steps.length - 1]
  }, [view.k])

  const selSet = useMemo(() => new Set(sel), [sel])

  const suggestions = useMemo(() => (pending.current ? [] : suggestCommands(line)), [line])
  /**
   * 자동완성 목록에서 화살표로 고르는 자리.
   * ★오토캐드는 목록이 뜨면 아래 화살표로 내려가 Enter 로 고른다. Tab 이면 채워 넣는다.
   *   마우스로만 고를 수 있으면 명령행에 손을 얹은 채로 못 쓴다.
   *   그 순간 사람들은 명령행을 안 쓰고 리본만 누르게 된다. 그러면 CAD 가 아니다.
   */
  const [sugIdx, setSugIdx] = useState(-1)
  // 글자를 고치면 고르던 자리는 뜻이 없어진다
  useEffect(() => setSugIdx(-1), [line])
  const req = pending.current?.req
  const previewSpec: Preview | undefined =
    req && (req.kind === 'point' || req.kind === 'num') ? req.preview : undefined
  const previewBase =
    req && (req.kind === 'point' || req.kind === 'num') ? req.base : undefined

  /** 드래그 중에 무엇이 걸리는지 실시간으로 보여준다. 놓고 나서 알면 늦다. */
  const bandHits = useMemo(() => {
    if (!band) return new Set<string>()
    const crossing = band.b[0] < band.a[0]
    const min: Pt = [Math.min(band.a[0], band.b[0]), Math.min(band.a[1], band.b[1])]
    const max: Pt = [Math.max(band.a[0], band.b[0]), Math.max(band.a[1], band.b[1])]
    return new Set(pickable.filter((e) => inWindow(e, min, max, crossing)).map((e) => e.id))
  }, [band, doc.entities])

  /** 커서 옆에 뜨는 길이·각도. AutoCAD 의 동적 입력이다. */
  const dyn = useMemo(() => {
    if (!previewBase || !cursor) return null
    const dx = cursor[0] - previewBase[0]
    const dy = cursor[1] - previewBase[1]
    const d = Math.hypot(dx, dy)
    if (d < 1e-9) return null
    let a = deg(Math.atan2(dy, dx))
    if (a < 0) a += 360
    return { d, a }
  }, [previewBase, cursor])
  const options = pending.current ? parseOptions(pending.current.req.msg) : []
  const hoverLen = useMemo(() => {
    if (!hover) return null
    if (hover.type === 'LINE') return dist(hover.a, hover.b)
    if (hover.type === 'CIRCLE') return 2 * Math.PI * hover.r
    if (hover.type === 'PLINE') {
      let l = 0
      for (let i = 0; i < hover.pts.length - 1; i++) l += dist(hover.pts[i], hover.pts[i + 1])
      if (hover.closed && hover.pts.length > 2) l += dist(hover.pts[hover.pts.length - 1], hover.pts[0])
      return l
    }
    return null
  }, [hover])
  const rubberBase =
    pending.current?.req.kind === 'point' ? pending.current.req.base : undefined

  return (
    <div className="acad">
      {/* 제목줄 + 빠른 실행 도구막대. 오토캐드 창의 맨 위 줄이다. */}
      <div className="acad-title">
        <QuickAccess onCommand={(c) => void runCommand(c)} />
        <span className="acad-title-text">
          GXPAI &nbsp;-&nbsp; {docName}
        </span>
        <span className="acad-title-right">
          <input className="acad-search" placeholder="명령 검색" readOnly />
        </span>
      </div>

      <Ribbon
        tab={ribTab}
        onTab={setRibTab}
        collapsed={ribCollapsed}
        onCollapse={setRibCollapsed}
        onCommand={(c) => void runCommand(c)}
        slots={{
          도면층: (
            <LayerControl
              layers={layerStates}
              current={curLayer}
              onCurrent={(n) => {
                setCurLayer(n)
                say(`현재 도면층: ${n}`)
              }}
              onToggle={(n, key) =>
                setLayerFlags((f) => {
                  const cur = f[n] ?? { on: true, frozen: false, locked: false }
                  return { ...f, [n]: { ...cur, [key]: !cur[key] } }
                })
              }
              selCount={sel.length}
              onMoveSelection={(n) => {
                const ids = new Set(sel)
                setDoc(
                  commit(
                    docRef.current,
                    docRef.current.entities.map((e) => (ids.has(e.id) ? { ...e, layer: n } : e)),
                  ),
                )
                say(`${ids.size}개를 도면층 ${n} 으로 옮겼다.`)
              }}
            />
          ),
        }}
      />

      {/* 도면 파일 탭 */}
      <div className="acad-doctabs">
        <button className="dtab on">{docName}</button>
        <button className="dtab dtab-add" title="새 도면" onClick={() => fileRef.current?.click()}>
          +
        </button>
      </div>

    <div
      className="canvas-wrap dark has-cmd"
      ref={hostRef}
      onWheel={onWheel}
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onPointerUp={onPointerUp}
      onPointerLeave={() => {
        setCursor(null)
        setScreenPt(null)
        setSnap(null)
      }}
      onContextMenu={onContextMenu}
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault()
        const f = e.dataTransfer.files?.[0]
        if (f) void openDxf(f)
      }}
    >
      {/* 도면 본체. 수십만 개를 SVG 로 만들면 브라우저가 죽어서 캔버스로 그린다. */}
      <CadCanvas2D
        /* 끌거나 굴리는 동안에는 도형을 다시 안 그린다. 직전 그림을 옮기기만 한다. */
        interacting={panning || wheeling}
        gridStep={settings.gridOn ? gridStep : 0}
        layerAci={layerAci}
        layerLtype={layerLtype}
        ltScale={ltScale}
        /* 선가중치는 켰을 때만 준다. 안 주면 전부 가는 선으로 그린다. */
        penFor={settings.lwtOn ? lwFor : undefined}
        hiddenLayers={hiddenLayers}
        entities={doc.entities}
        layerColors={layerColors}
        view={view}
        size={size}
        selected={selSet}
        hoverId={hover?.id ?? null}
        bandHits={bandHits}
        bg={settings.bg}
        onStats={setDrawnCount}
      />

      <svg className="cad-svg canvas-svg" style={{ cursor: panning ? 'grabbing' : 'none' }}>
        {/* ★격자를 여기서 그리면 안 된다. 이 SVG 는 캔버스 위에 있어서
             격자선이 도형을 덮어쓴다. 선이 격자와 만나는 자리마다 한 칸씩 파여
             **실선이 점선처럼 보였다.** 이제 캔버스가 도형보다 먼저 그린다. */}

        <g transform={`translate(${view.tx},${view.ty}) scale(${view.k})`}>
          {/* 그립 */}
          {sel.map((id) => {
            const e = doc.entities.find((x) => x.id === id)
            if (!e) return null
            return gripsOf(e).map((g, i) => (
              <rect
                key={`${id}-${i}`}
                x={g[0] - px(settings.gripSize / 2)}
                y={flip(g[1]) - px(settings.gripSize / 2)}
                width={px(settings.gripSize)}
                height={px(settings.gripSize)}
                fill={gripDrag?.id === id && gripDrag.index === i ? '#ff4d4d' : '#4a9eff'}
                stroke="#ffffff"
                strokeWidth={px(0.8)}
              />
            ))
          })}

          {/* 직교·극좌표가 걸렸을 때 어느 축에 물렸는지 보여준다 */}
          {previewBase && cursor && (settings.orthoOn || settings.polarOn) && (
            <line
              x1={previewBase[0] - (cursor[0] - previewBase[0]) * 40}
              y1={flip(previewBase[1] - (cursor[1] - previewBase[1]) * 40)}
              x2={previewBase[0] + (cursor[0] - previewBase[0]) * 40}
              y2={flip(previewBase[1] + (cursor[1] - previewBase[1]) * 40)}
              stroke="#7fd4a0"
              strokeWidth={px(0.6)}
              strokeDasharray={`${px(3)} ${px(5)}`}
              opacity={0.55}
            />
          )}

          {/* 훑고 지나간 자취. 지나간 자리가 흐리게 남는다. */}
          {trimPath && trimPath.length > 1 && (
            <polyline
              points={trimPath.map((q) => `${q[0]},${flip(q[1])}`).join(' ')}
              fill="none"
              stroke="#ff6b6b"
              strokeWidth={px(2.5)}
              strokeOpacity={0.45}
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          )}

          {/* 지금 그리는 도형을 실제 모양으로 따라 그린다 */}
          <DrawPreview
            spec={previewSpec}
            base={previewBase}
            cursor={cursor}
            px={px}
            ents={doc.entities}
          />

          {!previewSpec && rubberBase && cursor && (
            <line
              x1={rubberBase[0]}
              y1={flip(rubberBase[1])}
              x2={cursor[0]}
              y2={flip(cursor[1])}
              stroke="#ffffff"
              strokeWidth={px(1)}
              strokeDasharray={`${px(6)} ${px(4)}`}
            />
          )}
        </g>

        {/* 선택 상자. armed 면 커서를 따라 계속 그려진다. */}
        {band && screenPt && (
          <SelectBand a={toScreen(band.a)} b={toScreen(band.mode === 'armed' && cursor ? cursor : band.b)} />
        )}

        {/* 오스냅 표식 */}
        {snap && <SnapMarker hit={snap} at={toScreen(snap.pt)} size={settings.osnapSize} />}

        {/* 십자 커서 */}
        {screenPt && !panning && (
          <Crosshair
            at={screenPt}
            size={size}
            pct={settings.crosshairPct}
            pickbox={settings.pickbox}
            /* 점을 찍는 중에는 픽박스를 안 그린다. 오토캐드가 그렇게 한다.
               고를 게 없는데 선택 상자가 떠 있으면 무엇을 하는 중인지 헷갈린다. */
            showPickbox={!req || req.kind === 'select'}
          />
        )}

        <UcsIcon x={26} y={size.h - 150} />
      </svg>

      {/* 동적 입력: 기준점에서 커서까지 길이와 각도. F12 로 끈다. */}
      {settings.dynOn && dyn && screenPt && (
        <div className="dyn" style={{ left: screenPt[0] + 20, top: screenPt[1] - 34 }}>
          <span className="dyn-box">
            {dyn.d.toFixed(1)}
            <em>mm</em>
          </span>
          <span className="dyn-box">
            {dyn.a.toFixed(1)}
            <em>deg</em>
          </span>
        </div>
      )}

      {/* 빠른 측정: 올려둔 객체의 길이를 바로 보여준다 (공식 팁 5) */}
      {hover && hoverLen !== null && screenPt && !cycle && !dyn && (
        <div
          className="qmeasure"
          style={{ left: screenPt[0] + 18, top: screenPt[1] + 18 }}
        >
          {hover.type} · {hoverLen.toFixed(1)} mm
          <em>{hover.layer}</em>
        </div>
      )}

      {/* 선택 순환: 겹친 객체 후보를 고른다 (공식 팁 6) */}
      {cycle && (
        <div className="cyclebox" style={{ left: cycle.at[0] + 14, top: cycle.at[1] + 14 }}>
          <div className="cyclebox-head">겹친 객체 {cycle.items.length}개</div>
          {cycle.items.map((it) => (
            <button
              key={it.id}
              className="cyclebox-row"
              onMouseEnter={() => setHover(it)}
              onMouseLeave={() => setHover(null)}
              onClick={() => {
                selBuf.current = [it.id]
                setSel([it.id])
                setCycle(null)
              }}
            >
              <i style={{ background: colorOf(it) }} />
              <b>{it.type}</b>
              <span>{it.layer}</span>
            </button>
          ))}
        </div>
      )}

      <input
        ref={fileRef}
        type="file"
        accept=".dxf"
        style={{ display: 'none' }}
        onChange={(e) => {
          const f = e.target.files?.[0]
          if (f) void openDxf(f)
          e.target.value = ''
        }}
      />

      {loading && (
        <div className="cad-loading">
          <b>{loading}</b>
          <span>큰 도면은 몇 초 걸린다. 블록 안까지 전부 편다.</span>
        </div>
      )}

      <NavBar
        onZoomExtents={zoomExtents}
        onPan={() => void runCommand('PAN')}
        onZoomIn={() => zoomBy(1.3)}
        onZoomOut={() => zoomBy(1 / 1.3)}
      />

      {/*
        ★도구 안쪽에만 붙는 공급사 마크.
          아키스케치가 planner 화면에서 자기 마크를 구석에 붙이는 것과 같은 자리다.
          앞단(로그인·검토 화면)은 GXPAI 가 주인이고, 엔진이 도는 이 화면에서만
          누가 만든 엔진인지 조용히 밝힌다. 크게 쓰면 그 순간 주인이 바뀐다.
      */}
      <div className="engine-mark" aria-hidden>
        <span>Engine</span>
        <img src="/quorate-w.png" alt="" />
      </div>

      {/* 모드 전환은 상단바에 있다. 여기 두면 리본 높이만큼 아래로 밀려 자리가 바뀐다. */}

      <HudPanel id="cadlayers" title="레이어" className="hud-dark cad-layers">
        {ALL_LAYERS.slice(0, 9).map((l) => (
          <div className="lg" key={l.name}>
            <i style={{ background: aciToHex(l.color), borderColor: aciToHex(l.color) }} />
            {l.name}
          </div>
        ))}
      </HudPanel>

      <div className="cmdline">
        <div className="cmd-log" style={{ maxHeight: settings.cmdLines * 20 }}>
          {log.slice(-settings.cmdLines).map((l, i) => (
            <div key={i}>{l}</div>
          ))}
        </div>
        {/* 명령 옵션을 눌러서 고를 수 있게 한다 (공식 팁 10) */}
        {options.length > 0 && (
          <div className="cmd-opts">
            {options.map((o) => (
              <button
                key={o.key}
                onClick={() => {
                  const p = pending.current
                  if (!p) return
                  pending.current = null
                  p.resolve({ key: o.key })
                }}
              >
                <kbd>{o.key}</kbd>
                {o.label}
              </button>
            ))}
          </div>
        )}

        {/* 부분 문자열로 명령을 찾아준다 (공식 팁 3) */}
        {suggestions.length > 0 && (
          <div className="cmd-sug">
            {suggestions.map((c, i) => (
              <button
                key={c.name}
                className={i === sugIdx ? 'on' : ''}
                onClick={() => {
                  setLine('')
                  void runCommand(c.aliases[0] ?? c.name)
                }}
              >
                <b>{c.aliases[0] ?? c.name}</b>
                <i>{c.name}</i>
                <span>{c.desc}</span>
              </button>
            ))}
          </div>
        )}

        <div className="cmd-in">
          <span>{prompt}:</span>
          <input
            ref={inputRef}
            value={line}
            onChange={(e) => setLine(e.target.value)}
            onKeyDown={onKeyDown}
            spellCheck={false}
            autoComplete="off"
          />
        </div>
        {/* 예전 하단 줄. 상태막대(StatusBar)로 옮겼고 여기엔 파일 관련만 남긴다. */}
        <div className="cmd-status">
          <button className="tog" onClick={() => fileRef.current?.click()} title="DXF 열기 (OPEN)">
            DXF 열기
          </button>
          <button className="tog" onClick={onOpenDimStyle} title="DIMSTYLE (D)">
            치수 스타일
          </button>
        </div>
      </div>
    </div>

      {menu && <ContextMenu at={menu.at} items={menu.items} onClose={() => setMenu(null)} />}

      {textWin && <TextWindow log={log} onClose={() => setTextWin(false)} />}

      {plotOpen && (
        <PlotDialog
          ctbId={ctbId}
          onCtb={(id) => {
            setCtbId(id)
            say(`플롯 스타일 테이블: ${id}`)
          }}
          onClose={() => setPlotOpen(false)}
        />
      )}

      {layManOpen && (
        <LayerManager
          layers={layerStates}
          counts={layerCounts}
          current={curLayer}
          onCurrent={(n) => {
            setCurLayer(n)
            say(`현재 도면층: ${n}`)
          }}
          onToggle={(n, key) =>
            setLayerFlags((f) => {
              const cur = f[n] ?? { on: true, frozen: false, locked: false }
              return { ...f, [n]: { ...cur, [key]: !cur[key] } }
            })
          }
          onToggleMany={(ns, key, value) =>
            setLayerFlags((f) => {
              const next = { ...f }
              for (const n of ns) {
                const cur = next[n] ?? { on: true, frozen: false, locked: false }
                next[n] = { ...cur, [key]: value }
              }
              return next
            })
          }
          onClose={() => setLayManOpen(false)}
        />
      )}

      {propsOpen && (
        <PropertiesPalette
          sel={sel}
          entities={doc.entities}
          layers={layerNames}
          onChange={(next) => setDoc(commit(docRef.current, next))}
          onClose={() => setPropsOpen(false)}
        />
      )}

      <StatusBar
        settings={settings}
        onSettings={setSettings}
        cursor={cursor}
        zoom={view.k}
        sel={sel.length}
        total={doc.entities.length}
        drawn={drawnCount}
        onOptions={onOpenOptions}
        space={space}
        onSpace={setSpace}
      />
    </div>
  )
}

/** 작도 중인 도형을 실제 모양으로 따라 그린다. 이게 CAD 느낌의 절반이다. */
function DrawPreview({
  spec,
  base,
  cursor,
  px,
  ents,
}: {
  spec?: Preview
  base?: Pt
  cursor: Pt | null
  px: (v: number) => number
  ents: Entity[]
}) {
  if (!spec || !cursor) return null
  const c = '#ffffff'
  const w = px(1.1)
  const dash = `${px(6)} ${px(4)}`

  if (spec.kind === 'rect' && base) {
    return (
      <rect
        x={Math.min(base[0], cursor[0])}
        y={flip(Math.max(base[1], cursor[1]))}
        width={Math.abs(cursor[0] - base[0])}
        height={Math.abs(cursor[1] - base[1])}
        fill="rgba(255,255,255,0.05)"
        stroke={c}
        strokeWidth={w}
        strokeDasharray={dash}
      />
    )
  }
  if (spec.kind === 'circle' && base) {
    const r = dist(base, cursor)
    return (
      <g>
        <circle
          cx={base[0]}
          cy={flip(base[1])}
          r={r}
          fill="none"
          stroke={c}
          strokeWidth={w}
          strokeDasharray={dash}
        />
        <line
          x1={base[0]}
          y1={flip(base[1])}
          x2={cursor[0]}
          y2={flip(cursor[1])}
          stroke={c}
          strokeWidth={px(0.7)}
          opacity={0.6}
        />
      </g>
    )
  }
  if (spec.kind === 'arc' && spec.pts && spec.pts.length >= 2) {
    const cc = spec.pts[0]
    const s0 = spec.pts[1]
    const r = dist(cc, s0)
    const a0 = Math.atan2(s0[1] - cc[1], s0[0] - cc[0])
    const a1 = Math.atan2(cursor[1] - cc[1], cursor[0] - cc[0])
    const p1: Pt = [cc[0] + r * Math.cos(a1), cc[1] + r * Math.sin(a1)]
    let sweep = ((a1 - a0) * 180) / Math.PI
    while (sweep < 0) sweep += 360
    return (
      <path
        d={`M ${s0[0]} ${flip(s0[1])} A ${r} ${r} 0 ${sweep > 180 ? 1 : 0} 0 ${p1[0]} ${flip(p1[1])}`}
        fill="none"
        stroke={c}
        strokeWidth={w}
        strokeDasharray={dash}
      />
    )
  }
  if (spec.kind === 'poly' && spec.pts) {
    const pts = [...spec.pts, cursor]
    return (
      <polyline
        points={pts.map((p) => `${p[0]},${flip(p[1])}`).join(' ')}
        fill="none"
        stroke={c}
        strokeWidth={w}
        strokeDasharray={dash}
      />
    )
  }
  if (spec.kind === 'mirror' && base && spec.ids) {
    const set = new Set(spec.ids)
    return (
      <g opacity={0.6}>
        <line
          x1={base[0] - (cursor[0] - base[0]) * 20}
          y1={flip(base[1] - (cursor[1] - base[1]) * 20)}
          x2={base[0] + (cursor[0] - base[0]) * 20}
          y2={flip(base[1] + (cursor[1] - base[1]) * 20)}
          stroke="#7fd4a0"
          strokeWidth={px(0.8)}
          strokeDasharray={dash}
        />
        {ents
          .filter((e) => set.has(e.id))
          .map((e) => (
            <EntityShape
              key={`m-${e.id}`}
              e={mirrorEnt(e, base, cursor)}
              color="#7fd4a0"
              selected={false}
              px={px}
              ents={ents}
            />
          ))}
      </g>
    )
  }
  if (spec.kind === 'ghost' && base && spec.ids) {
    const d: Pt = [cursor[0] - base[0], cursor[1] - base[1]]
    const set = new Set(spec.ids)
    return (
      <g opacity={0.65}>
        {ents
          .filter((e) => set.has(e.id))
          .map((e) => (
            <EntityShape
              key={`g-${e.id}`}
              e={moveEnt(e, d)}
              color="#7fd4a0"
              selected={false}
              px={px}
            />
          ))}
        <line
          x1={base[0]}
          y1={flip(base[1])}
          x2={cursor[0]}
          y2={flip(cursor[1])}
          stroke={c}
          strokeWidth={px(0.8)}
          strokeDasharray={dash}
        />
      </g>
    )
  }
  if (base) {
    return (
      <line
        x1={base[0]}
        y1={flip(base[1])}
        x2={cursor[0]}
        y2={flip(cursor[1])}
        stroke={c}
        strokeWidth={w}
        strokeDasharray={dash}
      />
    )
  }
  return null
}

// -- 엔티티 그리기 --------------------------------------
function EntityShape({
  e,
  color,
  selected,
  hovered,
  banded,
  px,
  ents,
}: {
  e: Entity
  color: string
  selected: boolean
  hovered?: boolean
  banded?: boolean
  px: (v: number) => number
  /** 벽에 붙은 문을 찾으려면 전체 목록이 필요하다 */
  ents?: Entity[]
}) {
  // 선택 > 드래그로 걸린 것 > 마우스 올린 것 순으로 표시가 세다.
  const stroke = selected ? '#ffffff' : banded ? '#9fd4ff' : hovered ? '#ffffff' : color
  const w = px(selected ? 1.6 : banded ? 1.5 : hovered ? 1.5 : 1)
  const dash = selected ? `${px(7)} ${px(4)}` : banded ? `${px(5)} ${px(3)}` : undefined

  switch (e.type) {
    case 'LINE':
      return (
        <line
          x1={e.a[0]}
          y1={flip(e.a[1])}
          x2={e.b[0]}
          y2={flip(e.b[1])}
          stroke={stroke}
          strokeWidth={w}
          strokeDasharray={dash}
        />
      )
    case 'PLINE':
      return (
        <polyline
          points={[...e.pts, ...(e.closed ? [e.pts[0]] : [])]
            .map((p) => `${p[0]},${flip(p[1])}`)
            .join(' ')}
          fill="none"
          stroke={stroke}
          strokeWidth={w}
          strokeDasharray={dash}
        />
      )
    case 'CIRCLE':
      return (
        <circle
          cx={e.c[0]}
          cy={flip(e.c[1])}
          r={e.r}
          fill="none"
          stroke={stroke}
          strokeWidth={w}
          strokeDasharray={dash}
        />
      )
    case 'ARC': {
      const p0: Pt = [e.c[0] + e.r * Math.cos(rad(e.a0)), e.c[1] + e.r * Math.sin(rad(e.a0))]
      const p1: Pt = [e.c[0] + e.r * Math.cos(rad(e.a1)), e.c[1] + e.r * Math.sin(rad(e.a1))]
      let sweep = e.a1 - e.a0
      while (sweep < 0) sweep += 360
      const large = sweep > 180 ? 1 : 0
      return (
        <path
          d={`M ${p0[0]} ${flip(p0[1])} A ${e.r} ${e.r} 0 ${large} 0 ${p1[0]} ${flip(p1[1])}`}
          fill="none"
          stroke={stroke}
          strokeWidth={w}
          strokeDasharray={dash}
        />
      )
    }
    case 'WALL': {
      // 문이 뚫은 자리를 빼고 그린다. 문을 지우면 이 목록에서 빠져 벽이 저절로 메워진다.
      const faces = wallFaceSegments(e, ents ?? [])
      return (
        <g>
          {faces.map((f, i) => (
            <line
              key={i}
              x1={f[0][0]}
              y1={flip(f[0][1])}
              x2={f[1][0]}
              y2={flip(f[1][1])}
              stroke={stroke}
              strokeWidth={w}
              strokeDasharray={dash}
            />
          ))}
          <line
            x1={e.a[0]}
            y1={flip(e.a[1])}
            x2={e.b[0]}
            y2={flip(e.b[1])}
            stroke={stroke}
            strokeWidth={px(0.5)}
            strokeDasharray={`${px(14)} ${px(4)} ${px(3)} ${px(4)}`}
            opacity={0.55}
          />
        </g>
      )
    }
    case 'DOOR': {
      const pl = doorPlacement(e, ents ?? [])
      if (!pl) return null
      const { center, dir, normal } = pl
      const half = e.width / 2
      const hingeAt: Pt =
        e.hinge === 'start'
          ? [center[0] - dir[0] * half, center[1] - dir[1] * half]
          : [center[0] + dir[0] * half, center[1] + dir[1] * half]
      const other: Pt =
        e.hinge === 'start'
          ? [center[0] + dir[0] * half, center[1] + dir[1] * half]
          : [center[0] - dir[0] * half, center[1] - dir[1] * half]
      const leaf: Pt = [
        hingeAt[0] + normal[0] * e.swing * e.width,
        hingeAt[1] + normal[1] * e.swing * e.width,
      ]
      const sweepCcw = e.hinge === 'start' ? e.swing > 0 : e.swing < 0
      return (
        <g>
          <line
            x1={hingeAt[0]}
            y1={flip(hingeAt[1])}
            x2={leaf[0]}
            y2={flip(leaf[1])}
            stroke={stroke}
            strokeWidth={w}
            strokeDasharray={dash}
          />
          <path
            d={`M ${leaf[0]} ${flip(leaf[1])} A ${e.width} ${e.width} 0 0 ${sweepCcw ? 1 : 0} ${other[0]} ${flip(other[1])}`}
            fill="none"
            stroke={stroke}
            strokeWidth={px(0.8)}
            strokeDasharray={dash}
          />
          {e.interlock && (
            <rect
              x={center[0] - px(4)}
              y={flip(center[1]) - px(4)}
              width={px(8)}
              height={px(8)}
              fill="none"
              stroke={stroke}
              strokeWidth={px(0.9)}
            />
          )}
        </g>
      )
    }
    case 'SPACE':
      return (
        <g>
          <polygon
            points={e.poly.map((p) => `${p[0]},${flip(p[1])}`).join(' ')}
            fill={selected ? 'rgba(122,196,255,0.14)' : 'rgba(122,196,255,0.06)'}
            stroke={stroke}
            strokeWidth={w}
            strokeDasharray={dash ?? `${px(9)} ${px(5)}`}
          />
        </g>
      )
    case 'TEXT':
      return (
        <text
          x={e.p[0]}
          y={flip(e.p[1])}
          fontSize={e.h}
          fill={stroke}
          textAnchor={e.align === 'center' ? 'middle' : e.align === 'right' ? 'end' : 'start'}
          transform={e.rot ? `rotate(${-e.rot} ${e.p[0]} ${flip(e.p[1])})` : undefined}
          style={{ userSelect: 'none' }}
        >
          {e.s}
        </text>
      )
  }
}

// Grid 함수는 지웠다. 격자는 CadCanvas2D 가 도형보다 먼저 그린다.
// SVG 겹판에 그리면 캔버스 위에 얹혀 도형을 덮어쓴다.

function Crosshair({
  at,
  size,
  pct,
  pickbox,
  showPickbox,
}: {
  at: Pt
  size: { w: number; h: number }
  pct: number
  pickbox: number
  showPickbox: boolean
}) {
  const half = ((pct / 100) * Math.max(size.w, size.h)) / 2
  return (
    <g pointerEvents="none" stroke="#c8ccd2" strokeWidth={0.8}>
      <line x1={at[0] - half} y1={at[1]} x2={at[0] + half} y2={at[1]} />
      <line x1={at[0]} y1={at[1] - half} x2={at[0]} y2={at[1] + half} />
      {showPickbox && (
        <rect
          x={at[0] - pickbox}
          y={at[1] - pickbox}
          width={pickbox * 2}
          height={pickbox * 2}
          fill="none"
          strokeWidth={1}
        />
      )}
    </g>
  )
}

function SelectBand({ a, b }: { a: Pt; b: Pt }) {
  const crossing = b[0] < a[0]
  return (
    <rect
      x={Math.min(a[0], b[0])}
      y={Math.min(a[1], b[1])}
      width={Math.abs(b[0] - a[0])}
      height={Math.abs(b[1] - a[1])}
      fill={crossing ? 'rgba(90,220,140,0.14)' : 'rgba(80,150,255,0.14)'}
      stroke={crossing ? '#5adc8c' : '#5096ff'}
      strokeWidth={1}
      strokeDasharray={crossing ? '6 4' : undefined}
      pointerEvents="none"
    />
  )
}

function SnapMarker({ hit, at, size }: { hit: SnapHit; at: Pt; size: number }) {
  const s = size
  const c = '#39e07a'
  const common = { fill: 'none', stroke: c, strokeWidth: 1.6 }
  let shape: ReactNode
  switch (hit.mode) {
    case 'end':
      shape = <rect x={at[0] - s / 2} y={at[1] - s / 2} width={s} height={s} {...common} />
      break
    case 'mid':
      shape = (
        <polygon
          points={`${at[0]},${at[1] - s / 2} ${at[0] + s / 2},${at[1] + s / 2} ${at[0] - s / 2},${at[1] + s / 2}`}
          {...common}
        />
      )
      break
    case 'cen':
      shape = <circle cx={at[0]} cy={at[1]} r={s / 2} {...common} />
      break
    case 'qua':
      shape = (
        <polygon
          points={`${at[0]},${at[1] - s / 2} ${at[0] + s / 2},${at[1]} ${at[0]},${at[1] + s / 2} ${at[0] - s / 2},${at[1]}`}
          {...common}
        />
      )
      break
    case 'int':
      shape = (
        <g {...common}>
          <line x1={at[0] - s / 2} y1={at[1] - s / 2} x2={at[0] + s / 2} y2={at[1] + s / 2} />
          <line x1={at[0] + s / 2} y1={at[1] - s / 2} x2={at[0] - s / 2} y2={at[1] + s / 2} />
        </g>
      )
      break
    case 'per':
      shape = (
        <g {...common}>
          <path d={`M ${at[0] - s / 2} ${at[1] - s / 2} V ${at[1] + s / 2} H ${at[0] + s / 2}`} />
          <path d={`M ${at[0] - s / 2} ${at[1]} H ${at[0]} V ${at[1] + s / 2}`} />
        </g>
      )
      break
    default:
      shape = (
        <g {...common}>
          <line x1={at[0] - s / 2} y1={at[1] - s / 2} x2={at[0] + s / 2} y2={at[1] + s / 2} />
          <line x1={at[0] + s / 2} y1={at[1] - s / 2} x2={at[0] - s / 2} y2={at[1] + s / 2} />
          <circle cx={at[0]} cy={at[1]} r={s / 2} />
        </g>
      )
  }
  return (
    <g pointerEvents="none">
      {shape}
      <text x={at[0] + s} y={at[1] - s} fontSize={11} fill={c} fontFamily="monospace">
        {OSNAP_LABEL[hit.mode]}
      </text>
    </g>
  )
}

function UcsIcon({ x, y }: { x: number; y: number }) {
  const len = 44
  return (
    <g pointerEvents="none" stroke="#7fd4a0" fill="#7fd4a0" strokeWidth={1.4}>
      <line x1={x} y1={y} x2={x + len} y2={y} />
      <polygon points={`${x + len},${y} ${x + len - 7},${y - 3.5} ${x + len - 7},${y + 3.5}`} />
      <line x1={x} y1={y} x2={x} y2={y - len} />
      <polygon points={`${x},${y - len} ${x - 3.5},${y - len + 7} ${x + 3.5},${y - len + 7}`} />
      <text x={x + len + 5} y={y + 4} fontSize={11} stroke="none" fontFamily="monospace">
        X
      </text>
      <text x={x - 4} y={y - len - 5} fontSize={11} stroke="none" fontFamily="monospace">
        Y
      </text>
      <rect x={x} y={y - 9} width={9} height={9} fill="none" strokeWidth={1} />
    </g>
  )
}
