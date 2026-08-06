import { useEffect, useMemo, useState } from 'react'
import { COMMANDS } from '../cad/commands'

/**
 * 단축키 도움말.
 *
 * Figma 것을 참고했다. 목록만 나열하지 않고 **누르는 키가 실제로 불이 들어온다.**
 * 그래야 "이게 그 키였구나"를 화면 보면서 익힌다. 한 번이라도 눌러본 키는
 * 표시가 남아서 아직 안 써본 기능이 눈에 띈다.
 */
interface Shortcut {
  /** 화면에 그릴 키캡들 */
  keys: string[]
  label: string
  /** 눌림 판정에 쓸 키 (KeyboardEvent.key 소문자 또는 code) */
  match?: string
}

interface Group {
  id: string
  title: string
  items: Shortcut[]
}

const BASE_GROUPS: Group[] = [
  {
    id: 'essential',
    title: '기본',
    items: [
      { keys: ['Space'], label: '명령 확정 · 직전 명령 반복', match: ' ' },
      { keys: ['Enter'], label: '명령 확정', match: 'enter' },
      { keys: ['Esc'], label: '명령 취소 · 선택 해제', match: 'escape' },
      { keys: ['우클릭'], label: 'Enter 와 같음' },
      { keys: ['Delete'], label: '선택 객체 지우기', match: 'delete' },
      { keys: ['Ctrl', 'Z'], label: '되돌리기', match: 'z' },
      { keys: ['Ctrl', 'Y'], label: '다시 실행', match: 'y' },
      { keys: ['F1'], label: '이 도움말 열고 닫기', match: 'f1' },
    ],
  },
  {
    id: 'toggle',
    title: '제도 보조 (상태막대)',
    items: [
      { keys: ['F3'], label: '객체스냅 켜기 끄기', match: 'f3' },
      { keys: ['F7'], label: '그리드 켜기 끄기', match: 'f7' },
      { keys: ['F8'], label: '직교 켜기 끄기', match: 'f8' },
      { keys: ['F10'], label: '극좌표 추적 켜기 끄기', match: 'f10' },
    ],
  },
  {
    id: 'view',
    title: '화면',
    items: [
      { keys: ['휠'], label: '커서 기준 확대 축소' },
      { keys: ['휠 드래그'], label: '화면 이동' },
      { keys: ['Z', 'Enter'], label: '전체 보기 (ZOOM)', match: 'z' },
      { keys: ['V'], label: '선택 도구', match: 'v' },
      { keys: ['H'], label: '화면 이동 도구', match: 'h' },
      { keys: ['M'], label: '거리 측정 도구', match: 'm' },
      { keys: ['N'], label: '검토 의견 핀', match: 'n' },
    ],
  },
  {
    id: 'input',
    title: '좌표 입력',
    items: [
      { keys: ['1200,3000'], label: '절대좌표' },
      { keys: ['@5000,0'], label: '직전 점 기준 상대좌표' },
      { keys: ['5000'], label: '커서 방향으로 그 거리' },
    ],
  },
  {
    id: 'select',
    title: '선택',
    items: [
      { keys: ['클릭'], label: '하나 고르기 (누적)' },
      { keys: ['Shift', '클릭'], label: '선택에서 빼기' },
      { keys: ['좌 → 우 드래그'], label: '윈도우. 완전히 들어온 것만' },
      { keys: ['우 → 좌 드래그'], label: '걸침. 스치기만 해도' },
      { keys: ['그립 드래그'], label: '꼭짓점 옮겨 형상 바꾸기' },
    ],
  },
]

export function ShortcutsPanel({ onClose }: { onClose: () => void }) {
  const [tab, setTab] = useState('essential')
  const [live, setLive] = useState<string | null>(null)
  const [used, setUsed] = useState<Set<string>>(new Set())

  // 명령 별칭은 등록된 명령에서 그대로 뽑는다. 명령이 늘면 도움말도 같이 는다.
  const groups = useMemo<Group[]>(() => {
    const draw = ['L', 'PL', 'REC', 'C', 'A', 'DT', 'WA', 'XX', 'REVB']
    const edit = ['M', 'CO', 'E', 'RO', 'MI', 'SC', 'O', 'LC', 'PJ', 'TH', 'TC', 'CTL']
    const query = ['DI', 'AA', 'LI', 'SR', 'DS', 'NP', 'QN', 'ARCH']
    const pick = (list: string[]): Shortcut[] =>
      list
        .map((a) => {
          const c = COMMANDS.find((x) => x.aliases.includes(a))
          return c ? { keys: [a], label: c.desc } : null
        })
        .filter((x): x is Shortcut => !!x)
    return [
      ...BASE_GROUPS,
      { id: 'draw', title: '작성 명령', items: pick(draw) },
      { id: 'edit', title: '편집 명령', items: pick(edit) },
      { id: 'query', title: '조회 · 기타', items: pick(query) },
    ]
  }, [])

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      // F1 은 App 에서 토글한다. 여기서 또 처리하면 두 번 뒤집혀 안 열린다.
      if (e.key === 'F1') return
      if (e.key === 'Escape') {
        onClose()
        return
      }
      const k = e.key.toLowerCase()
      setLive(k)
      setUsed((s) => new Set(s).add(k))
    }
    const up = () => setLive(null)
    window.addEventListener('keydown', down)
    window.addEventListener('keyup', up)
    return () => {
      window.removeEventListener('keydown', down)
      window.removeEventListener('keyup', up)
    }
  }, [onClose])

  const current = groups.find((g) => g.id === tab) ?? groups[0]
  const totalUsed = groups
    .flatMap((g) => g.items)
    .filter((i) => i.match && used.has(i.match)).length
  const totalMatchable = groups.flatMap((g) => g.items).filter((i) => i.match).length

  return (
    <div className="sc">
      <div className="sc-head">
        <b>단축키</b>
        <span className="sc-progress">
          눌러본 키 {totalUsed} / {totalMatchable}
        </span>
        <button className="icon-btn" onClick={onClose} title="닫기 (F1)">
          ✕
        </button>
      </div>

      <div className="sc-body">
        <nav className="sc-nav">
          {groups.map((g) => (
            <button
              key={g.id}
              className={`sc-tab${tab === g.id ? ' on' : ''}`}
              onClick={() => setTab(g.id)}
            >
              {g.title}
              <em>{g.items.length}</em>
            </button>
          ))}
        </nav>

        <div className="sc-list">
          {current.items.map((it, i) => {
            const hit = it.match && live === it.match
            const seen = it.match && used.has(it.match)
            return (
              <div key={i} className={`sc-row${hit ? ' hit' : ''}${seen ? ' seen' : ''}`}>
                <span className="sc-keys">
                  {it.keys.map((k, j) => (
                    <kbd key={j}>{k}</kbd>
                  ))}
                </span>
                <span className="sc-label">{it.label}</span>
              </div>
            )
          })}
        </div>
      </div>

      <div className="sc-foot">
        키를 눌러보면 해당 줄에 불이 들어온다. 명령은 작업 화면 명령행에 그대로 쳐도 된다.
      </div>
    </div>
  )
}
