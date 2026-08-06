import { useEffect, useRef, useState, type ReactNode } from 'react'
import { useAutoFit } from './useAutoFit'
import { ModeSwitcher, type ViewMode } from './ModeSwitcher'
import { BrandLockup } from './BrandMark'
import {
  IconBook,
  IconComment,
  IconCursor,
  IconExport,
  IconHand,
  IconRedo,
  IconRuler,
  IconUndo,
} from './Icons'

export type Tool = 'select' | 'pan' | 'measure' | 'note'

interface Props {
  facility: string
  revision: string
  tool: Tool
  onTool: (t: Tool) => void
  onExport: () => void
  onLaw: () => void
  onRevision: () => void
  onShortcuts: () => void
  onSignOut: () => void
  mode: ViewMode
  onMode: (m: ViewMode) => void
}

const TOOLS: { id: Tool; label: string; key: string; icon: ReactNode }[] = [
  { id: 'select', label: '선택', key: 'V', icon: <IconCursor /> },
  { id: 'pan', label: '화면 이동', key: 'H', icon: <IconHand /> },
  { id: 'measure', label: '거리 측정', key: 'M', icon: <IconRuler /> },
  { id: 'note', label: '검토 의견', key: 'N', icon: <IconComment /> },
]

export function TopBar({ facility, revision, tool, onTool, onExport, onLaw, onRevision, onShortcuts, onSignOut, mode, onMode }: Props) {
  const barRef = useRef<HTMLElement>(null)
  /*
   * 창이 좁아지면 단계적으로 줄인다. 줄이는 순서는 덜 중요한 것부터다.
   *   1  "자동 검수 켜짐" 글자를 지운다 (점만 남는다)
   *   2  도면 이름을 줄인다
   *   3  버튼 글자를 지우고 아이콘만 남긴다
   *   4  덜 쓰는 버튼을 더보기 메뉴로 넣는다
   * 글자가 "내보내 / 기" 로 갈리는 건 이 단계가 없어서 생겼던 일이다.
   */
  const fit = useAutoFit(barRef, 4)
  // 글자 숨김은 CSS(.fit-3) 가 맡는다. 여기서는 접어 넣을지만 정한다.
  const overflow = fit >= 4

  return (
    <header className={`topbar fit-${fit}`} ref={barRef}>
      <div className="brand">
        <BrandLockup height={20} />
      </div>

      <div className="doc">
        <b>{facility}</b>
        <span>{revision}</span>
      </div>

      <div className="spacer" />

      <button className="icon-btn" title="실행 취소 (Ctrl+Z)" disabled>
        <IconUndo />
      </button>
      <button className="icon-btn" title="다시 실행 (Ctrl+Shift+Z)" disabled>
        <IconRedo />
      </button>

      <div className="toolgroup">
        {TOOLS.map((t) => (
          <button
            key={t.id}
            className={`icon-btn keyed${tool === t.id ? ' on' : ''}`}
            title={`${t.label} (${t.key})`}
            onClick={() => onTool(t.id)}
          >
            {t.icon}
            {/* 단축키를 아이콘 위에 그대로 새긴다. 눌러보기 전에 알아야 쓴다. */}
            <em className="keycap">{t.key}</em>
          </button>
        ))}
      </div>

      <div className="spacer" />

      {/*
        ★모드 전환은 여기 한 자리에만 둔다.
          전에는 화면마다 캔버스 안에 따로 얹혀 있었다. 그런데 라이트 화면은
          top:16 right:16, 작업 화면은 top:0 right:0 이고, 작업 화면은 위에 리본까지
          얹혀서 캔버스가 아래로 내려간다. 그래서 모드를 바꿀 때마다 단추가 튀었다.
          상단바는 모든 모드에 늘 있으니 여기 두면 절대 안 움직인다.
      */}
      <div className="modeswitch">
        <ModeSwitcher mode={mode} onMode={onMode} />
      </div>

      <span className="live" title="자동 검수 켜짐">
        <i />
        <span className="live-txt">자동 검수 켜짐</span>
      </span>

      <button className="btn btn-hint" onClick={onShortcuts} title="단축키 목록 (F1)">
        <span className="btn-txt">단축키</span>
        <kbd>F1</kbd>
      </button>

      {!overflow && (
        <>
          <button className="btn btn-quiet" onClick={onRevision} title="개정 대조 (Rev.B ↔ Rev.C)">
            <IconRuler size={16} />
            <span className="btn-txt">개정 대조</span>
          </button>
          <button className="btn btn-quiet" onClick={onLaw} title="법규 찾기 (조문 근거 검색)">
            <IconBook size={16} />
            <span className="btn-txt">법규</span>
          </button>
          <button className="btn btn-quiet" onClick={onExport} title="내보내기">
            <IconExport />
            <span className="btn-txt">내보내기</span>
          </button>
        </>
      )}

      {overflow && <MoreMenu onRevision={onRevision} onLaw={onLaw} onExport={onExport} />}

      <button className="btn btn-primary" title="저장">
        저장
      </button>

      <AccountMenu onSignOut={onSignOut} />
    </header>
  )
}

/**
 * 자리가 모자랄 때 덜 쓰는 버튼을 담는다.
 * ★버튼을 그냥 지우면 그 기능이 사라진 것처럼 보인다. 접어서 넣는 것과 다르다.
 */
function MoreMenu({
  onRevision,
  onLaw,
  onExport,
}: {
  onRevision: () => void
  onLaw: () => void
  onExport: () => void
}) {
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!open) return
    const close = (e: MouseEvent) => {
      if (!ref.current?.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', close)
    return () => document.removeEventListener('mousedown', close)
  }, [open])

  return (
    <div className="account" ref={ref}>
      <button className="btn btn-quiet" onClick={() => setOpen((v) => !v)} title="더보기">
        ⋯
      </button>
      {open && (
        <div className="menu">
          <button className="menu-item" onClick={() => { setOpen(false); onRevision() }}>개정 대조</button>
          <button className="menu-item" onClick={() => { setOpen(false); onLaw() }}>법규 찾기</button>
          <button className="menu-item" onClick={() => { setOpen(false); onExport() }}>내보내기</button>
        </div>
      )}
    </div>
  )
}

function AccountMenu({ onSignOut }: { onSignOut: () => void }) {
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    const close = (e: MouseEvent) => {
      if (!ref.current?.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', close)
    return () => document.removeEventListener('mousedown', close)
  }, [open])

  return (
    <div className="account" ref={ref}>
      <button className="avatar" onClick={() => setOpen((v) => !v)} title="계정">
        김
      </button>

      {open && (
        <div className="menu">
          <div className="menu-user">
            <b>김건우</b>
            <span>sub@quorate.tech</span>
          </div>
          <button className="menu-item">계정 설정</button>
          <button className="menu-item">팀 관리</button>
          <div className="menu-line" />
          {/*
            ★서비스와 공급사를 구분해 적는다.
              오늘의집·아키스케치와 같은 구조다. 앞에 서는 이름은 GXPAI 고,
              엔진과 운영은 QUORATE 다. 둘을 같은 무게로 적으면 관계가 안 읽힌다.
          */}
          <div className="menu-about">
            <div>
              <span>서비스</span>
              <b>GXPAI 0.1.0</b>
            </div>
            <div>
              <span>기술 · 운영</span>
              <img className="menu-logo" src="/quorate.png" alt="QUORATE" />
            </div>
          </div>
          <div className="menu-line" />
          <button className="menu-item" onClick={onSignOut}>
            로그아웃
          </button>
        </div>
      )}
    </div>
  )
}
