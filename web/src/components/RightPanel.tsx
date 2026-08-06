import { GRADE_ORDER, GRADE_STYLE, type Grade, type Room, type Violation } from '../data/demoPlan'
import { ARTICLE_BY_ID } from '../data/regulations'
import { ArticleCiteList } from './ArticleCite'
import { IconAlert, IconChevronLeft, IconChevronRight } from './Icons'

export type RightTab = 'props' | 'audit'

interface Props {
  open: boolean
  onToggle: () => void
  tab: RightTab
  onTab: (t: RightTab) => void
  room: Room | null
  rooms: Room[]
  violations: Violation[]
  onPatch: (id: string, patch: Partial<Room>) => void
  onSelectRoomNo: (no: string) => void
}

export function RightPanel({
  open,
  onToggle,
  tab,
  onTab,
  room,
  rooms,
  violations,
  onPatch,
  onSelectRoomNo,
}: Props) {
  const openCount = violations.filter((v) => v.status !== 'waived').length

  if (!open) {
    return (
      <aside className="panel">
        <div className="rail">
          <button className="icon-btn" onClick={onToggle} title="패널 열기">
            <IconChevronLeft />
          </button>
          <IconAlert size={16} />
          <span className="rail-label">속성 · 검수</span>
        </div>
      </aside>
    )
  }

  return (
    <aside className="panel">
      <div className="panel-head">
        <button className="icon-btn" onClick={onToggle} title="패널 접기">
          <IconChevronRight />
        </button>
        <h2>검토</h2>
      </div>

      <div className="tabs">
        <button className={`tab${tab === 'props' ? ' on' : ''}`} onClick={() => onTab('props')}>
          속성
        </button>
        <button className={`tab${tab === 'audit' ? ' on' : ''}`} onClick={() => onTab('audit')}>
          검수
          {openCount > 0 && <em>{openCount}</em>}
        </button>
      </div>

      <div className="panel-body">
        {tab === 'props' ? (
          <PropsTab room={room} rooms={rooms} onPatch={onPatch} />
        ) : (
          <AuditTab
            violations={violations}
            selectedNo={room?.no ?? null}
            onSelectRoomNo={onSelectRoomNo}
          />
        )}
      </div>
    </aside>
  )
}

function PropsTab({
  room,
  rooms,
  onPatch,
}: {
  room: Room | null
  rooms: Room[]
  onPatch: (id: string, patch: Partial<Room>) => void
}) {
  if (!room) {
    const total = rooms.reduce((s, r) => s + r.areaM2, 0)
    const dist = GRADE_ORDER.map((g) => ({
      g,
      n: rooms.filter((r) => r.grade === g).length,
    })).filter((x) => x.n > 0)

    return (
      <>
        <div className="block">
          <div className="block-head" style={{ padding: '0 20px' }}>
            <h3>층 요약</h3>
          </div>
          <div className="stats">
            <div className="stat">
              <span>실 수</span>
              <b>
                {rooms.length}
                <i>개</i>
              </b>
            </div>
            <div className="stat">
              <span>연면적</span>
              <b>
                {total.toFixed(0)}
                <i>m²</i>
              </b>
            </div>
          </div>
        </div>

        <div className="block">
          <div className="block-head" style={{ padding: '0 20px' }}>
            <h3>청정등급 분포</h3>
          </div>
          <div className="dist">
            {dist.map(({ g, n }) => (
              <div className="dist-row" key={g}>
                <i
                  style={{
                    background: GRADE_STYLE[g].fill,
                    borderColor: GRADE_STYLE[g].stroke,
                  }}
                />
                {GRADE_STYLE[g].label}
                <b>{n}</b>
              </div>
            ))}
          </div>
        </div>

        <div className="empty">
          도면에서 실을 선택하면
          <br />
          상세 속성을 편집할 수 있다.
        </div>
      </>
    )
  }

  const st = GRADE_STYLE[room.grade]

  return (
    <>
      <div className="hero">
        <div className="hero-no">ROOM {room.no}</div>
        <h3>{room.name}</h3>
        <span className="pill" style={{ background: st.fill, color: st.text }}>
          {room.grade} 등급
        </span>
      </div>

      <div className="fields">
        <div className="fld">
          <label>실명</label>
          <div className="inp">
            <input value={room.name} onChange={(e) => onPatch(room.id, { name: e.target.value })} />
          </div>
        </div>

        <div className="fld fld-row">
          <div>
            <label>실번호</label>
            <div className="inp ro">{room.no}</div>
          </div>
          <div>
            <label>면적</label>
            <div className="inp ro">
              {room.areaM2.toFixed(1)}
              <span className="unit">m²</span>
            </div>
          </div>
        </div>

        <div className="fld">
          <label>청정등급</label>
          <div className="inp">
            <select
              value={room.grade}
              onChange={(e) => onPatch(room.id, { grade: e.target.value as Grade })}
            >
              {GRADE_ORDER.map((g) => (
                <option key={g} value={g}>
                  {GRADE_STYLE[g].label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="fld">
          <label>실양압</label>
          <div className="inp">
            <input
              type="number"
              value={room.pressure}
              onChange={(e) => onPatch(room.id, { pressure: Number(e.target.value) })}
            />
            <span className="unit">Pa</span>
          </div>
          <input
            className="range"
            type="range"
            min={0}
            max={45}
            value={room.pressure}
            onChange={(e) => onPatch(room.id, { pressure: Number(e.target.value) })}
          />
        </div>

        <div className="fld">
          <label>환기 횟수</label>
          <div className="inp">
            <input
              type="number"
              value={room.ach}
              onChange={(e) => onPatch(room.id, { ach: Number(e.target.value) })}
            />
            <span className="unit">회/h</span>
          </div>
          <input
            className="range"
            type="range"
            min={0}
            max={70}
            value={room.ach}
            onChange={(e) => onPatch(room.id, { ach: Number(e.target.value) })}
          />
        </div>

        <p className="note">
          이 값은 엔진이 제안한 초안이다. 확정 전 발주처 확인이 필요하다.
        </p>
      </div>
    </>
  )
}

function AuditTab({
  violations,
  selectedNo,
  onSelectRoomNo,
}: {
  violations: Violation[]
  selectedNo: string | null
  onSelectRoomNo: (no: string) => void
}) {
  const sevLabel = { high: '중대', medium: '보통', low: '경미' } as const
  const stateLabel = { open: '미조치', review: '검토 중', waived: '예외 승인' } as const

  if (violations.length === 0) {
    return <div className="empty">이 층에서 검출된 지적 사항이 없다.</div>
  }

  return (
    <div className="block" style={{ padding: '10px 12px 18px' }}>
      {violations.map((v) => {
        const arts = v.articleIds.map((id) => ARTICLE_BY_ID.get(id)).filter(Boolean)
        const hasHard = arts.some((a) => a!.strength === 'hard')
        return (
          <div key={v.id} className={`vio${selectedNo === v.roomNo ? ' on' : ''}`}>
            <button className="vio-hit" onClick={() => onSelectRoomNo(v.roomNo)}>
              <div className="vio-top">
                <span className={`sev ${v.severity}`}>{sevLabel[v.severity]}</span>
                <span className="vio-code">{v.code}</span>
                <span className="vio-state">{stateLabel[v.status]}</span>
              </div>
              <h4>{v.title}</h4>
              <p>{v.detail}</p>
            </button>

            <div className="vio-law">
              <div className="vio-law-head">
                근거 조문 {v.articleIds.length}건
                {!hasHard && <em>수치를 정한 조문은 없다</em>}
              </div>
              <ArticleCiteList ids={v.articleIds} compact />
            </div>
          </div>
        )
      })}
    </div>
  )
}
