import { useState } from 'react'
import * as I from './CadIcons'
import { useRibbonTip } from './RibbonTip'

/**
 * 리본.
 *
 * ★오토캐드를 오토캐드로 알아보게 하는 건 리본이다.
 *   사람들은 명령 이름을 외워서 쓰지 않는다. 늘 있던 자리에 늘 있던 버튼을 누른다.
 *   그래서 탭 순서, 패널 순서, 패널 안 버튼 배치를 실제와 같게 맞춘다.
 *   임의로 예쁘게 재배치하면 그 순간 "비슷하지만 다른 프로그램"이 된다.
 *
 * ★리본의 생김새에는 규칙이 있다
 *   - 패널마다 아래에 회색 제목띠가 있고 거기 패널 이름이 적힌다
 *   - 왼쪽에 큰 버튼(아이콘 위, 글자 아래), 오른쪽에 작은 버튼이 격자로 붙는다
 *   - 패널 사이는 세로 실선 하나로 나눈다
 *   이 세 가지가 리본을 리본처럼 보이게 한다.
 */

export type RibbonItem = {
  /** 실행할 명령. 명령행에 그대로 넣는 것과 같다. */
  cmd: string
  label: string
  icon?: (p: { size?: number }) => JSX.Element
  /** 큰 버튼인가. 패널 왼쪽에 세로로 놓인다. */
  big?: boolean
  /** 단축키(명령 별칭). 툴팁 오른쪽에 붙는다. */
  tip?: string
  /** 한 문장 설명. 이름을 되풀이하지 말 것. */
  desc?: string
  /** 커서를 더 오래 두면 나오는 긴 설명 */
  more?: string
}

export type RibbonPanel = { title: string; items: RibbonItem[] }
export type RibbonTab = { name: string; panels: RibbonPanel[] }

export const RIBBON: RibbonTab[] = [
  {
    name: '홈',
    panels: [
      {
        title: '그리기',
        items: [
          { cmd: 'LINE', label: '선', icon: I.IcLine, big: true, tip: 'L', desc: '선분을 그린다', more: '찍을 때마다 선분이 하나씩 생긴다. 폴리선과 달리 낱개라 하나씩 지울 수 있다.\nEnter 로 끝내고, 닫기(C)를 고르면 첫 점까지 이어 닫는다.' },
          { cmd: 'PLINE', label: '폴리선', icon: I.IcPline, big: true, tip: 'PL', desc: '이어진 선', more: '낱개 선분이 아니라 하나의 객체라 한 번에 고르고 간격띄우기도 통째로 된다.\n벽선이나 실 경계처럼 이어져야 하는 것에 쓴다.' },
          { cmd: 'CIRCLE', label: '원', icon: I.IcCircle, big: true, tip: 'C', desc: '중심과 반지름으로 원을 그린다.', more: '반지름은 숫자로 쳐도 되고 화면을 한 번 더 클릭해도 된다.\n지름(D)으로 바꿔 넣을 수도 있다.' },
          { cmd: 'ARC', label: '호', icon: I.IcArc, tip: 'A', desc: '세 점으로 호를 그린다.', more: '시작점, 지나는 점, 끝점 순서다.' },
          { cmd: 'RECTANG', label: '직사각형', icon: I.IcRect, tip: 'REC', desc: '맞은편 두 구석으로 직사각형을 그린다.', more: '결과는 닫힌 폴리선 하나다. 네 선분이 아니다.' },
          { cmd: 'TEXT', label: '문자', icon: I.IcText, tip: 'DT', desc: '도면에 글자를 넣는다.', more: '높이를 정하고 한 줄씩 넣는다. 실명·주기에 쓴다.' },
        ],
      },
      {
        title: '수정',
        items: [
          { cmd: 'MOVE', label: '이동', icon: I.IcMove, big: true, tip: 'M', desc: '고른 것을 옮긴다.', more: '기준점을 찍고 갈 곳을 찍는다. 원본은 남지 않는다.' },
          { cmd: 'COPY', label: '복사', icon: I.IcCopy, big: true, tip: 'CO', desc: '고른 것을 복사해 둔다.', more: '이동과 같은데 원본이 남는다. Enter 전까지 여러 벌을 놓을 수 있다.' },
          { cmd: 'ERASE', label: '지우기', icon: I.IcErase, big: true, tip: 'E', desc: 'Delete 키도 된다', more: '먼저 고르고 Delete 를 눌러도 같다.\n실수로 지웠으면 Ctrl+Z.' },
          { cmd: 'ROTATE', label: '회전', icon: I.IcRotate, tip: 'RO', desc: '기준점을 중심으로 돌린다.', more: '각도는 반시계가 양수다.' },
          { cmd: 'MIRROR', label: '대칭', icon: I.IcMirror, tip: 'MI', desc: '대칭축을 기준으로 뒤집어 만든다.', more: '원본을 지울지 남길지 마지막에 묻는다.' },
          { cmd: 'SCALE', label: '축척', icon: I.IcScale, tip: 'SC', desc: '기준점을 중심으로 크기를 바꾼다.', more: '배율 1 보다 크면 커지고 작으면 줄어든다.' },
          { cmd: 'OFFSET', label: '간격띄우기', icon: I.IcOffset, tip: 'O', desc: '나란한 도형을 지정한 거리만큼 떨어뜨려 만든다.', more: '벽 두께만큼 안쪽 선을 뽑을 때 쓴다. 폴리선은 모양을 유지한 채 통째로 밀린다.' },
          { cmd: 'TRIM', label: '자르기', icon: I.IcTrim, tip: 'TR', desc: '경계까지 남는 부분을 잘라 낸다.', more: '자를 선 위를 끌고 지나가면 지나간 자리가 잘린다.\n무엇을 경계로 볼지 먼저 고를 수도 있다.' },
          { cmd: 'EXTEND', label: '연장', icon: I.IcExtend, tip: 'EX', desc: '경계에 닿을 때까지 늘린다.', more: '자르기의 반대다. 경계가 없으면 늘어나지 않는다.' },
          { cmd: 'FILLET', label: '모깎기', icon: I.IcFillet, tip: 'F', desc: '두 선이 만나는 구석을 둥글게 깎는다.', more: '반지름을 0 으로 두면 두 선을 딱 맞물리게 만든다.' },
          { cmd: 'EXPLODE', label: '분해', icon: I.IcExplode, tip: 'X', desc: '묶인 것을 낱개로 푼다.', more: '폴리선은 선분들로, 블록은 안에 든 것들로 흩어진다.' },
          { cmd: 'BREAK', label: '끊기', icon: I.IcBreak, tip: 'BR', desc: '선의 일부를 끊어 낸다.', more: '끊을 두 점을 찍는다.' },
          { cmd: 'JOIN', label: '결합', icon: I.IcJoin, tip: 'J', desc: '따로 놀던 선들을 하나로 잇는다.', more: '끝점이 맞닿아 있어야 붙는다.' },
          { cmd: 'MATCHPROP', label: '특성일치', icon: I.IcMatch, tip: 'MA', desc: '한 객체의 도면층·색을 다른 것에 옮겨 바른다.', more: '기준이 될 것을 먼저 고르고 바를 것들을 고른다.' },
        ],
      },
      {
        title: '주석',
        items: [
          { cmd: 'TEXT', label: '문자', icon: I.IcText, tip: 'DT', desc: '도면에 글자를 넣는다.', more: '높이를 정하고 한 줄씩 넣는다. 실명·주기에 쓴다.' },
        ],
      },
      {
        title: '도면층',
        items: [
          { cmd: 'LAYER', label: '도면층 특성', icon: I.IcLayer, big: true, tip: 'LA', desc: '도면층을 만들고 색·상태를 정한다.', more: '무엇을 어느 층에 둘지가 도면 관리의 절반이다.' },
          { cmd: 'LAYERSTATE', label: '도면층 상태', icon: I.IcLayer },
          { cmd: 'MATCHPROP', label: '특성 일치', icon: I.IcMatch, desc: '한 객체의 도면층·색을 다른 것에 옮겨 바른다.', more: '기준이 될 것을 먼저 고르고 바를 것들을 고른다.' },
        ],
      },
      {
        title: '특성',
        items: [
          { cmd: 'PROPERTIES', label: '특성', icon: I.IcProps, big: true, tip: 'Ctrl+1', desc: '고른 것의 값을 보고 고친다.', more: '도면층·색은 물론 반지름·좌표·문자 내용까지 여기서 바로 바꾼다.\n여럿을 골라 한꺼번에 바꿀 수도 있다.' },
          { cmd: 'LIST', label: '조회', icon: I.IcList, tip: 'LI' },
          { cmd: 'QSELECT', label: '신속선택', icon: I.IcCount },
          { cmd: 'SELECTSIMILAR', label: '유사선택', icon: I.IcCopy },
        ],
      },
      {
        title: '유틸리티',
        items: [
          { cmd: 'DIST', label: '거리', icon: I.IcDist, big: true, tip: 'DI', desc: '두 점 사이 거리를 잰다.', more: '도면을 안 바꾸고 값만 알려 준다.' },
          { cmd: 'AREA', label: '면적', icon: I.IcArea, tip: 'AA', desc: '영역의 면적을 잰다.', more: '구석을 차례로 찍거나 닫힌 객체를 고른다.' },
          { cmd: 'COUNT', label: '개수', icon: I.IcCount },
          { cmd: 'PURGE', label: '소거', icon: I.IcErase, tip: 'PU' },
        ],
      },
    ],
  },
  {
    name: '건축',
    panels: [
      {
        title: '벽·문',
        items: [
          { cmd: 'WALLDRAW', label: '벽 그리기', icon: I.IcWall, big: true },
          { cmd: 'DOORINSERT', label: '문 넣기', icon: I.IcDoor, big: true },
          { cmd: 'WALLCLEAN', label: '벽 정리', icon: I.IcJoin },
          { cmd: 'ARCHREF', label: '기준선', icon: I.IcOffset },
        ],
      },
      {
        title: '실',
        items: [
          { cmd: 'SPACEAUTO', label: '실 자동생성', icon: I.IcSpace, big: true },
          { cmd: 'SPACEUPDATE', label: '실 갱신', icon: I.IcRevision },
          { cmd: 'QNUMBER', label: '실번호 매기기', icon: I.IcCount },
          { cmd: 'ANCHORCHECK', label: '앵커 점검', icon: I.IcInspect },
        ],
      },
      {
        title: '문자',
        items: [
          { cmd: 'TEXTHEIGHT', label: '문자 높이', icon: I.IcText, big: true },
          { cmd: 'TEXTCOPY', label: '문자 복사', icon: I.IcCopy },
          { cmd: 'LENTEXT', label: '길이 기입', icon: I.IcDist },
          { cmd: 'NUMSUM', label: '숫자 합계', icon: I.IcCount },
        ],
      },
      {
        title: '정리',
        items: [
          { cmd: 'CLEANDUP', label: '중복 정리', icon: I.IcErase, big: true },
          { cmd: 'PEDITJOIN', label: '폴리선 결합', icon: I.IcJoin },
          { cmd: 'LENGTHEN300', label: '길이 조정', icon: I.IcExtend },
          { cmd: 'BOUNDINGBOX', label: '경계 상자', icon: I.IcRect },
        ],
      },
    ],
  },
  {
    name: '주석',
    panels: [
      {
        title: '문자',
        items: [
          { cmd: 'TEXT', label: '문자', icon: I.IcText, big: true, tip: 'DT', desc: '도면에 글자를 넣는다.', more: '높이를 정하고 한 줄씩 넣는다. 실명·주기에 쓴다.' },
          { cmd: 'TEXTHEIGHT', label: '높이 맞추기', icon: I.IcText },
        ],
      },
      {
        title: '치수',
        items: [
          { cmd: 'DIMSTYLE', label: '치수 스타일', icon: I.IcTable, tip: 'D' },
        ],
      },
      {
        title: '표식',
        items: [
          { cmd: 'REVCLOUD', label: '구름형 리비전', icon: I.IcRevcloud, big: true, desc: '고친 자리를 구름선으로 둘러 표시한다.', more: '개정 대조에서 달라진 곳을 알릴 때 쓴다.' },
          { cmd: 'OPENMARK', label: '개구부 표시', icon: I.IcDoor },
        ],
      },
    ],
  },
  {
    name: '뷰',
    panels: [
      {
        title: '탐색',
        items: [
          { cmd: 'ZOOM E', label: '범위 줌', icon: I.IcZoomExtents, big: true, tip: 'Z 다음 E', desc: '도면 전체가 화면에 들어오게 맞춘다.', more: '어디에 있는지 잃어버렸을 때 이걸 누른다.' },
          { cmd: 'PAN', label: '초점이동', icon: I.IcPan, big: true, tip: '가운데 버튼 끌기', desc: '화면을 끌어 옮긴다.', more: '가운데 버튼을 누른 채 끌어도 같다.' },
          { cmd: 'ZOOM', label: '줌', icon: I.IcZoomExtents, tip: 'Z' },
        ],
      },
      {
        title: '팔레트',
        items: [
          { cmd: 'PROPERTIES', label: '특성', icon: I.IcProps, big: true, tip: 'Ctrl+1', desc: '고른 것의 값을 보고 고친다.', more: '도면층·색은 물론 반지름·좌표·문자 내용까지 여기서 바로 바꾼다.\n여럿을 골라 한꺼번에 바꿀 수도 있다.' },
          { cmd: 'LAYER', label: '도면층', icon: I.IcLayer, tip: 'LA', desc: '도면층을 만들고 색·상태를 정한다.', more: '무엇을 어느 층에 둘지가 도면 관리의 절반이다.' },
        ],
      },
      {
        title: '도면 설정',
        items: [
          { cmd: 'DSETTINGS', label: '제도 설정', icon: I.IcProps, big: true, tip: 'SE' },
          { cmd: 'OPTIONS', label: '옵션', icon: I.IcProps, tip: 'OP' },
        ],
      },
    ],
  },
  {
    name: '출력',
    panels: [
      {
        title: '내보내기',
        items: [
          { cmd: 'PLOT', label: '플롯', icon: I.IcPlot, big: true, tip: 'Ctrl+P' },
        ],
      },
    ],
  },
  {
    name: 'GXPAI',
    panels: [
      {
        title: '리비전',
        items: [
          { cmd: 'REVCLOUD', label: '구름형', icon: I.IcRevcloud, desc: '고친 자리를 구름선으로 둘러 표시한다.', more: '개정 대조에서 달라진 곳을 알릴 때 쓴다.' },
        ],
      },
    ],
  },
]

export function Ribbon({
  onCommand,
  tab,
  onTab,
  collapsed,
  onCollapse,
  slots,
}: {
  onCommand: (cmd: string) => void
  tab: string
  onTab: (t: string) => void
  collapsed: boolean
  onCollapse: (v: boolean) => void
  /**
   * 패널 이름 → 그 패널 맨 앞에 끼워 넣을 것.
   * 도면층 콤보처럼 버튼이 아닌 물건을 리본에 넣으려고 둔다.
   * 리본 정의는 그대로 두고 화면 쪽에서만 채운다.
   */
  slots?: Record<string, JSX.Element>
}) {
  const active = RIBBON.find((t) => t.name === tab) ?? RIBBON[0]
  const tip = useRibbonTip()

  return (
    <div className={`ribbon${collapsed ? ' collapsed' : ''}`}>
      {tip.node}
      <div className="ribbon-tabs">
        {RIBBON.map((t) => (
          <button
            key={t.name}
            className={`ribbon-tab${t.name === tab ? ' on' : ''}`}
            onClick={() => {
              // 이미 열린 탭을 다시 누르면 접힌다. 오토캐드가 그렇게 동작한다.
              if (t.name === tab) onCollapse(!collapsed)
              else {
                onTab(t.name)
                onCollapse(false)
              }
            }}
          >
            {t.name}
          </button>
        ))}
        <button
          className="ribbon-collapse"
          title={collapsed ? '리본 펴기' : '리본 접기'}
          onClick={() => onCollapse(!collapsed)}
        >
          {collapsed ? '▾' : '▴'}
        </button>
      </div>

      {!collapsed && (
        <div className="ribbon-body">
          {active.panels.map((p) => (
            <Panel key={p.title} panel={p} onCommand={onCommand} slot={slots?.[p.title]} tip={tip} />
          ))}
        </div>
      )}
    </div>
  )
}

function Panel({
  panel,
  onCommand,
  slot,
  tip,
}: {
  panel: RibbonPanel
  onCommand: (c: string) => void
  slot?: JSX.Element
  tip: ReturnType<typeof useRibbonTip>
}) {
  const big = panel.items.filter((i) => i.big)
  const small = panel.items.filter((i) => !i.big)

  return (
    <div className="rpanel">
      <div className="rpanel-body">
        {slot}
        {big.map((it) => (
          <button
            key={it.cmd + it.label}
            className="rbtn rbtn-big"
            onMouseEnter={(e) => tip.show(toTip(it), e.currentTarget)}
            onMouseLeave={tip.hide}
            onClick={() => {
              tip.hide()
              onCommand(it.cmd)
            }}
          >
            {it.icon ? <it.icon size={30} /> : null}
            <span>{it.label}</span>
          </button>
        ))}
        {small.length > 0 && (
          <div className="rpanel-small">
            {small.map((it) => (
              <button
                key={it.cmd + it.label}
                className="rbtn rbtn-sm"
                onMouseEnter={(e) => tip.show(toTip(it), e.currentTarget)}
                onMouseLeave={tip.hide}
                onClick={() => {
                  tip.hide()
                  onCommand(it.cmd)
                }}
              >
                {it.icon ? <it.icon size={17} /> : null}
                <span>{it.label}</span>
              </button>
            ))}
          </div>
        )}
      </div>
      <div className="rpanel-title">{panel.title}</div>
    </div>
  )
}

const toTip = (it: RibbonItem) => ({
  title: it.label,
  key: it.tip,
  desc: it.desc,
  more: it.more,
})

/** 빠른 실행 도구막대. 리본 위 제목줄 왼쪽에 붙는다. */
export function QuickAccess({ onCommand }: { onCommand: (c: string) => void }) {
  const items: [string, string, (p: { size?: number }) => JSX.Element][] = [
    ['OPEN', '열기', I.IcOpen],
    ['EXPORTDXF', '저장', I.IcSave],
    ['PLOT', '플롯', I.IcPlot],
    ['UNDO', '명령 취소', I.IcUndoBig],
    ['REDO', '명령 복구', I.IcRedoBig],
  ]
  return (
    <div className="qat">
      {items.map(([cmd, label, Icon]) => (
        <button key={cmd + label} title={label} onClick={() => onCommand(cmd)}>
          <Icon size={16} />
        </button>
      ))}
    </div>
  )
}

/** 리본 탭 상태를 들고 있는 훅. 접힘 여부까지 한 곳에 둔다. */
export function useRibbon() {
  const [tab, setTab] = useState('홈')
  const [collapsed, setCollapsed] = useState(false)
  return { tab, setTab, collapsed, setCollapsed }
}
