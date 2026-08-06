import type { CadSettings } from '../cad/settings'

/**
 * 상태막대와 모형/배치 탭.
 *
 * ★오토캐드 화면의 맨 아래 두 줄이다.
 *   위: 모형 / 배치1 / 배치2 탭
 *   아래: 좌표 · 스냅 토글들 · 주석 축척 · 작업공간
 *
 * ★토글은 글자가 아니라 **아이콘**이다.
 *   실무자는 글자를 읽고 누르지 않는다. 모양과 자리로 누른다.
 *   그리고 켜져 있으면 파랗게 칠해진다. 이게 있고 없고가 체감 차이가 크다.
 *
 * ★F 키를 툴팁에 적는다.
 *   오토캐드를 쓰는 사람은 F8 로 직교를 켠다. 어디에도 안 적혀 있으면
 *   이 프로그램에는 그 기능이 없다고 생각한다.
 */

type Toggle = {
  key: keyof CadSettings
  label: string
  fk: string
  icon: JSX.Element
}

const gi = (d: string, extra?: JSX.Element) => (
  <svg viewBox="0 0 16 16" width={15} height={15} fill="none" stroke="currentColor" strokeWidth={1.3}>
    <path d={d} />
    {extra}
  </svg>
)

const TOGGLES: Toggle[] = [
  {
    key: 'gridOn',
    label: '그리드 표시',
    fk: 'F7',
    icon: gi('M2 6h12M2 10h12M6 2v12M10 2v12'),
  },
  {
    key: 'snapOn',
    label: '스냅 모드',
    fk: 'F9',
    icon: gi('M3 13L13 3', <circle cx={8} cy={8} r={2.2} />),
  },
  {
    key: 'orthoOn',
    label: '직교 모드',
    fk: 'F8',
    icon: gi('M3 13V3h10'),
  },
  {
    key: 'polarOn',
    label: '극좌표 추적',
    fk: 'F10',
    icon: gi('M3 13L13 5M3 13h11', <path d="M6 13a4 4 0 0 1 1.2-2.9" strokeDasharray="1.5 1.2" />),
  },
  {
    key: 'osnapOn',
    label: '객체 스냅',
    fk: 'F3',
    icon: gi('M2 12h12', <rect x={5.5} y={5.5} width={5} height={5} />),
  },
  {
    key: 'otrackOn',
    label: '객체 스냅 추적',
    fk: 'F11',
    icon: gi('M2 12h12M8 12V3', <path d="M8 3h6" strokeDasharray="1.5 1.2" />),
  },
  {
    key: 'dynOn',
    label: '동적 입력',
    fk: 'F12',
    icon: gi('M2 4h9v5H6l-3 3V9H2z'),
  },
  {
    key: 'lwtOn',
    label: '선가중치 표시',
    fk: '',
    icon: gi('M2 5h12M2 9h12', <path d="M2 12.5h12" strokeWidth={2.4} />),
  },
]

export function StatusBar({
  settings,
  onSettings,
  cursor,
  zoom,
  sel,
  total,
  drawn,
  onOptions,
  space,
  onSpace,
}: {
  settings: CadSettings
  onSettings: (s: CadSettings) => void
  cursor: [number, number] | null
  zoom: number
  sel: number
  total: number
  drawn: number
  onOptions: () => void
  space: string
  onSpace: (s: string) => void
}) {
  return (
    <>
      <div className="layout-tabs">
        {['모형', '배치1', '배치2'].map((t) => (
          <button
            key={t}
            className={`ltab${space === t ? ' on' : ''}`}
            onClick={() => onSpace(t)}
            title={t === '모형' ? '모형 공간 (실척으로 그리는 곳)' : '배치 (도곽에 앉혀 출력하는 곳)'}
          >
            {t}
          </button>
        ))}
        <button className="ltab ltab-add" title="배치 추가">
          +
        </button>
      </div>

      <div className="statusbar">
        <span className="sb-coord" title="커서 좌표">
          {cursor ? `${cursor[0].toFixed(2)}, ${cursor[1].toFixed(2)}, 0.00` : '0.00, 0.00, 0.00'}
        </span>

        <span className="sb-sep" />

        {TOGGLES.map((t) => {
          const on = Boolean(settings[t.key])
          return (
            <button
              key={String(t.key)}
              className={`sb-tog${on ? ' on' : ''}`}
              title={t.fk ? `${t.label}  ${t.fk}` : t.label}
              onClick={() => onSettings({ ...settings, [t.key]: !on })}
            >
              {t.icon}
            </button>
          )
        })}

        <span className="sb-sep" />

        <span className="sb-info">
          {sel > 0 ? `${sel}개 선택됨` : `객체 ${total.toLocaleString()} · 화면 ${drawn.toLocaleString()}`}
        </span>

        <span className="sb-spring" />

        <span className="sb-scale" title="주석 축척">
          1:{zoom > 0 ? Math.max(1, Math.round(1 / zoom)) : 1}
        </span>
        <span className="sb-sep" />
        <span className="sb-ws" title="작업공간">
          제도 및 주석
        </span>
        <button className="sb-tog" title="사용자화 (OPTIONS)" onClick={onOptions}>
          {gi('M8 5.5A2.5 2.5 0 1 0 8 10.5A2.5 2.5 0 1 0 8 5.5M8 1.5v2M8 12.5v2M1.5 8h2M12.5 8h2M3.4 3.4l1.4 1.4M11.2 11.2l1.4 1.4M12.6 3.4l-1.4 1.4M4.8 11.2l-1.4 1.4')}
        </button>
      </div>
    </>
  )
}
