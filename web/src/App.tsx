import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { CanvasView } from './components/CanvasView'
import { CadWorkspace } from './components/CadWorkspace'
import { type ViewMode } from './components/ModeSwitcher'
import { DimStyleDialog, OptionsDialog } from './components/OptionsDialog'
import { commit, emptyDoc, type DocState } from './cad/doc'
import { seedEntities } from './cad/seed'
import {
  DEFAULT_DIMSTYLE,
  DEFAULT_FLOW,
  DEFAULT_SETTINGS,
  type CadSettings,
  type DimStyle,
  type FlowArrowStyle,
} from './cad/settings'
import { ExportDialog } from './components/ExportDialog'
import { LawSearchDialog } from './components/LawSearchDialog'
import { ShortcutsPanel } from './components/ShortcutsPanel'
import { RevisionDialog } from './components/RevisionDialog'
import { FirstRunTip } from './components/FirstRunTip'
import { LeftPanel, type LayerState } from './components/LeftPanel'
import { LoginScreen } from './components/LoginScreen'
import { RightPanel, type RightTab } from './components/RightPanel'
import { TopBar, type Tool } from './components/TopBar'
import { ROOMS, VIOLATIONS, type FloorId, type Room } from './data/demoPlan'

const SESSION_KEY = 'gxpai.signedIn'
const FACILITY = '코루제약 오송 신축 · 완제의약품동'
const REVISION = 'Rev.C · 2026-07-31 자동 검수본'

export default function App() {
  // 탭을 닫기 전까지만 유지한다. 화면 손보는 중에 새로고침마다 막히지 않게.
  const [signedIn, setSignedIn] = useState(() => sessionStorage.getItem(SESSION_KEY) === '1')
  const [rooms, setRooms] = useState<Room[]>(ROOMS)
  const [floor, setFloor] = useState<FloorId>('3F')
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [tool, setTool] = useState<Tool>('select')
  const [mode, setMode] = useState<ViewMode>('review')
  const [leftOpen, setLeftOpen] = useState(true)
  // 패널 폭. CAD 는 팔레트 폭을 사용자가 잡아 끈다. localStorage 에 남긴다.
  const [leftW, setLeftW] = useState(() => Number(localStorage.getItem('gxpai.leftW')) || 296)
  const [rightW, setRightW] = useState(() => Number(localStorage.getItem('gxpai.rightW')) || 340)
  const dragSide = useRef<'left' | 'right' | null>(null)
  const [rightOpen, setRightOpen] = useState(true)
  const [tab, setTab] = useState<RightTab>('props')
  const [exportOpen, setExportOpen] = useState(false)
  const [lawOpen, setLawOpen] = useState(false)
  const [scOpen, setScOpen] = useState(false)
  const [revOpen, setRevOpen] = useState(false)
  const [optOpen, setOptOpen] = useState(false)
  const [dimOpen, setDimOpen] = useState(false)
  const [settings, setSettings] = useState<CadSettings>(DEFAULT_SETTINGS)
  const [dimStyle, setDimStyle] = useState<DimStyle>(DEFAULT_DIMSTYLE)
  const [flowStyle, setFlowStyle] = useState<FlowArrowStyle>(DEFAULT_FLOW)
  const [doc, setDoc] = useState<DocState>(emptyDoc())
  const [layers, setLayers] = useState<LayerState>({
    rooms: true,
    labels: true,
    area: true,
    gradeColor: true,
    doors: true,
    pressure: true,
    dims: true,
    violations: true,
  })

  const floorRooms = useMemo(() => rooms.filter((r) => r.floor === floor), [rooms, floor])
  const floorViolations = useMemo(
    () => VIOLATIONS.filter((v) => floorRooms.some((r) => r.no === v.roomNo)),
    [floorRooms],
  )
  const violationRoomNos = useMemo(
    () => new Set(floorViolations.filter((v) => v.status !== 'waived').map((v) => v.roomNo)),
    [floorViolations],
  )
  const selected = floorRooms.find((r) => r.id === selectedId) ?? null
  const drawingNo = `A-${floor === '3F' ? '203' : '204'}`

  // 패널 경계를 끌어 폭을 바꾼다
  const startResize = useCallback((side: 'left' | 'right') => {
    dragSide.current = side
    document.body.style.cursor = 'col-resize'
    document.body.style.userSelect = 'none'
  }, [])

  useEffect(() => {
    const move = (e: MouseEvent) => {
      if (!dragSide.current) return
      if (dragSide.current === 'left') {
        setLeftW(Math.max(200, Math.min(560, e.clientX)))
      } else {
        setRightW(Math.max(240, Math.min(640, window.innerWidth - e.clientX)))
      }
    }
    const up = () => {
      if (!dragSide.current) return
      dragSide.current = null
      document.body.style.cursor = ''
      document.body.style.userSelect = ''
    }
    window.addEventListener('mousemove', move)
    window.addEventListener('mouseup', up)
    return () => {
      window.removeEventListener('mousemove', move)
      window.removeEventListener('mouseup', up)
    }
  }, [])

  useEffect(() => {
    localStorage.setItem('gxpai.leftW', String(leftW))
    localStorage.setItem('gxpai.rightW', String(rightW))
  }, [leftW, rightW])

  // F1 은 어디서든 단축키 도움말을 연다. 입력 칸에 있어도 동작해야 한다.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'F1') {
        e.preventDefault()
        setScOpen((v) => !v)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  // 층이 바뀌면 작업 화면의 도면을 다시 편다. 편집한 것은 층을 옮기면 사라진다.
  useEffect(() => {
    setDoc(commit(emptyDoc(), seedEntities(floorRooms, floor)))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [floor])

  const patchRoom = (id: string, patch: Partial<Room>) =>
    setRooms((prev) => prev.map((r) => (r.id === id ? { ...r, ...patch } : r)))

  const selectByNo = (no: string) => {
    const hit = floorRooms.find((r) => r.no === no)
    if (hit) setSelectedId(hit.id)
  }

  if (!signedIn) {
    return (
      <LoginScreen
        onEnter={() => {
          sessionStorage.setItem(SESSION_KEY, '1')
          setSignedIn(true)
        }}
      />
    )
  }

  return (
    <div className="app">
      <TopBar
        facility={FACILITY}
        revision={REVISION}
        tool={tool}
        onTool={setTool}
        onExport={() => setExportOpen(true)}
        onLaw={() => setLawOpen(true)}
        onRevision={() => setRevOpen(true)}
        onShortcuts={() => setScOpen((v) => !v)}
        mode={mode}
        onMode={setMode}
        onSignOut={() => {
          sessionStorage.removeItem(SESSION_KEY)
          setSignedIn(false)
        }}
      />

      <div
        className={
          mode === 'model'
            ? 'workspace cad-full'
            : `workspace${leftOpen ? '' : ' left-closed'}${rightOpen ? '' : ' right-closed'}`
        }
        style={
          {
            '--left-w': `${leftW}px`,
            '--right-w': `${rightW}px`,
          } as React.CSSProperties
        }
      >
        {mode !== 'model' && (
        <LeftPanel
          open={leftOpen}
          onToggle={() => setLeftOpen((v) => !v)}
          floor={floor}
          onFloor={(f) => {
            setFloor(f)
            setSelectedId(null)
          }}
          rooms={floorRooms}
          selectedId={selectedId}
          onSelect={(id) => {
            setSelectedId(id)
            setTab('props')
          }}
          layers={layers}
          onLayer={(k) => setLayers((v) => ({ ...v, [k]: !v[k] }))}
          violationRoomNos={violationRoomNos}
        />
        )}

        {mode !== 'model' && leftOpen && (
          <div
            className="splitter"
            onMouseDown={() => startResize('left')}
            onDoubleClick={() => setLeftW(296)}
            title="끌어서 폭 조절 · 두 번 누르면 기본값"
          />
        )}

        {mode === 'model' ? (
          <CadWorkspace
            doc={doc}
            setDoc={setDoc}
            settings={settings}
            setSettings={setSettings}
            onOpenOptions={() => setOptOpen(true)}
            onOpenDimStyle={() => setDimOpen(true)}
          />
        ) : (
          <CanvasView
            floor={floor}
            rooms={floorRooms}
            selectedId={selectedId}
            onSelect={setSelectedId}
            layers={layers}
            violationRoomNos={violationRoomNos}
            tool={tool}
            onTool={setTool}
            mode={mode}
            facility={FACILITY}
            drawingNo={drawingNo}
            dimStyle={dimStyle}
            flowStyle={flowStyle}
          />
        )}

        {mode !== 'model' && rightOpen && (
          <div
            className="splitter"
            onMouseDown={() => startResize('right')}
            onDoubleClick={() => setRightW(340)}
            title="끌어서 폭 조절 · 두 번 누르면 기본값"
          />
        )}

        {mode !== 'model' && (
        <RightPanel
          open={rightOpen}
          onToggle={() => setRightOpen((v) => !v)}
          tab={tab}
          onTab={setTab}
          room={selected}
          rooms={floorRooms}
          violations={floorViolations}
          onPatch={patchRoom}
          onSelectRoomNo={selectByNo}
        />
        )}
      </div>

      {exportOpen && (
        <ExportDialog
          rooms={floorRooms}
          floor={floor}
          facility={FACILITY}
          drawingNo={drawingNo}
          violationRoomNos={violationRoomNos}
          entities={doc.entities}
          onClose={() => setExportOpen(false)}
        />
      )}

      {lawOpen && <LawSearchDialog onClose={() => setLawOpen(false)} />}

      {scOpen && <ShortcutsPanel onClose={() => setScOpen(false)} />}

      {revOpen && (
        <RevisionDialog
          rooms={floorRooms}
          onSelectRoomNo={selectByNo}
          onClose={() => setRevOpen(false)}
        />
      )}

      {!scOpen && <FirstRunTip onOpen={() => setScOpen(true)} />}

      {optOpen && (
        <OptionsDialog
          settings={settings}
          onChange={setSettings}
          onClose={() => setOptOpen(false)}
        />
      )}

      {dimOpen && (
        <DimStyleDialog
          dim={dimStyle}
          flow={flowStyle}
          onDim={setDimStyle}
          onFlow={setFlowStyle}
          onClose={() => setDimOpen(false)}
        />
      )}
    </div>
  )
}
