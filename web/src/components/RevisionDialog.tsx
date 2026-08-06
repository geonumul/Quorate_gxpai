import { useMemo, useState } from 'react'
import {
  CHANGE_COLOR,
  CHANGE_LABEL,
  PLAN_TYPES,
  compareRevisions,
  makePreviousRevision,
  summarize,
  type PlanType,
  type RoomDiff,
} from '../cad/revision'
import type { Room } from '../data/demoPlan'

/**
 * 개정 대조.
 *
 * ACA 도면 비교의 화면 구성을 따랐다.
 *   객체 보고서 리스트 + 객체 특성 3열 비교 + 요약
 *   미정은 굵게, 열람한 것은 보통 글씨 (734쪽)
 *   "변경된 특성만 보기" 가 기본값 (735쪽)
 */
export function RevisionDialog({
  rooms,
  onSelectRoomNo,
  onClose,
}: {
  rooms: Room[]
  onSelectRoomNo: (no: string) => void
  onClose: () => void
}) {
  const prev = useMemo(() => makePreviousRevision(rooms), [rooms])
  const [diffs, setDiffs] = useState<RoomDiff[]>(() => compareRevisions(prev, rooms))
  const [plan, setPlan] = useState<PlanType>('all')
  const [sel, setSel] = useState<string | null>(null)
  const [onlyChanged, setOnlyChanged] = useState(true)

  const preset = PLAN_TYPES.find((p) => p.id === plan)!
  const shown = diffs.filter((d) => preset.show.includes(d.kind))
  const sum = summarize(diffs)
  const cur = diffs.find((d) => d.key === sel) ?? null

  const markSeen = (key: string) =>
    setDiffs((ds) => ds.map((d) => (d.key === key ? { ...d, seen: true } : d)))

  return (
    <div className="modal-bg" onMouseDown={onClose}>
      <div className="modal modal-lg" onMouseDown={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h3>개정 대조</h3>
          <button className="icon-btn" onClick={onClose}>
            ✕
          </button>
        </div>

        <div className="rev-top">
          <div className="rev-sum">
            <b>{sum.changed}</b>개 변경 · 검토 {sum.seen} · 남은 것 {sum.pending}
            <span>
              신설 {sum.added} · 삭제 {sum.removed} · 수정 {sum.modified}
            </span>
          </div>
          <div className="theme-pick">
            {PLAN_TYPES.map((p) => (
              <button
                key={p.id}
                className={plan === p.id ? 'on' : ''}
                onClick={() => setPlan(p.id)}
                title={p.desc}
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>

        {sum.weakMatch > 0 && (
          <p className="rev-warn">
            실번호가 안 맞아 기하로 짝지은 것이 {sum.weakMatch}건 있다. 같은 방이 맞는지 사람이
            확인해야 한다.
          </p>
        )}

        <div className="modal-body rev-body">
          <div className="rev-list">
            {shown.map((d) => {
              const c = CHANGE_COLOR[d.kind]
              const r = d.after ?? d.before!
              return (
                <button
                  key={d.key}
                  className={`rev-row${sel === d.key ? ' on' : ''}${d.seen ? ' seen' : ''}`}
                  onClick={() => {
                    setSel(d.key)
                    markSeen(d.key)
                    onSelectRoomNo(r.no)
                  }}
                >
                  <i style={{ background: d.seen ? c.seen : c.pending }} />
                  <span className="rev-kind">{CHANGE_LABEL[d.kind]}</span>
                  <b>
                    {r.no} {r.name}
                  </b>
                  {d.matchBy === '기하' && <em title={`신뢰도 ${d.confidence}`}>기하 매칭</em>}
                  {d.diffs.length > 0 && <span className="rev-n">{d.diffs.length}</span>}
                </button>
              )
            })}
            {shown.length === 0 && <div className="empty">이 계획 유형에 표시할 것이 없다.</div>}
          </div>

          <div className="rev-detail">
            {!cur && <div className="empty">왼쪽에서 항목을 고르면 무엇이 바뀌었는지 나온다.</div>}
            {cur && (
              <>
                <div className="rev-detail-head">
                  <span
                    className="pill"
                    style={{
                      background: CHANGE_COLOR[cur.kind].fill,
                      color: CHANGE_COLOR[cur.kind].seen,
                    }}
                  >
                    {CHANGE_LABEL[cur.kind]}
                  </span>
                  <b>
                    {(cur.after ?? cur.before)!.no} {(cur.after ?? cur.before)!.name}
                  </b>
                  <span className="rev-match">
                    짝짓기 {cur.matchBy}
                    {cur.matchBy === '기하' && ` · 신뢰도 ${cur.confidence}`}
                  </span>
                </div>

                {cur.kind === 'modified' && (
                  <>
                    <label className="rev-toggle">
                      <input
                        type="checkbox"
                        checked={onlyChanged}
                        onChange={(e) => setOnlyChanged(e.target.checked)}
                      />
                      변경된 특성만 보기
                    </label>
                    <table className="rev-table">
                      <thead>
                        <tr>
                          <th>특성</th>
                          <th>이전 (Rev.B)</th>
                          <th>이후 (Rev.C)</th>
                        </tr>
                      </thead>
                      <tbody>
                        {cur.diffs.map((p) => (
                          <tr key={p.propId}>
                            <td>{p.label}</td>
                            <td className="was">
                              {p.before}
                              {p.unit}
                            </td>
                            <td className="now">
                              {p.after}
                              {p.unit}
                            </td>
                          </tr>
                        ))}
                        {!onlyChanged && (
                          <tr>
                            <td colSpan={3} className="rev-note">
                              나머지 특성은 두 개정본이 같다.
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </>
                )}

                {cur.kind === 'added' && (
                  <p className="rev-note">이번 개정에서 새로 생긴 실이다. 검수 규칙을 새로 태워야 한다.</p>
                )}
                {cur.kind === 'removed' && (
                  <p className="rev-note">
                    이전 개정에 있었으나 지금은 없다. 없어진 것이 맞는지, 실번호만 바뀐 것인지
                    확인해야 한다.
                  </p>
                )}
              </>
            )}
          </div>
        </div>

        <div className="modal-foot">
          <span className="modal-hint">
            Rev.B → Rev.C · 실번호로 먼저 짝짓고 안 맞으면 기하로 본다
          </span>
          <button className="btn btn-quiet" onClick={onClose}>
            닫기
          </button>
        </div>
      </div>
    </div>
  )
}
