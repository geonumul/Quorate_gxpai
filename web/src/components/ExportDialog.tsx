import { useState } from 'react'
import { buildDxf, type DxfReport } from '../cad/dxf'
import { DEFAULT_PROFILE, PROFILES, ROLE_LABEL } from '../cad/profiles'
import type { FloorId, Room } from '../data/demoPlan'
import type { Entity } from '../cad/doc'

interface Props {
  rooms: Room[]
  floor: FloorId
  facility: string
  drawingNo: string
  violationRoomNos: Set<string>
  /** 작업 화면에서 편집한 객체. 있으면 이쪽이 나간다. */
  entities?: Entity[]
  onClose: () => void
}

const SCALES = [50, 100, 200]

export function ExportDialog({
  rooms,
  floor,
  facility,
  drawingNo,
  violationRoomNos,
  entities,
  onClose,
}: Props) {
  const [profileId, setProfileId] = useState(DEFAULT_PROFILE.id)
  const [scale, setScale] = useState(100)
  const [report, setReport] = useState<DxfReport | null>(null)
  const [useEdited, setUseEdited] = useState(true)
  const profile = PROFILES.find((p) => p.id === profileId)!

  const run = () => {
    const { bytes, report } = buildDxf({
      rooms,
      floor,
      facility,
      drawingNo,
      violationRoomNos,
      profile,
      scale,
      entities: useEdited ? entities : undefined,
    })
    const url = URL.createObjectURL(new Blob([bytes], { type: 'application/dxf' }))
    const a = document.createElement('a')
    a.href = url
    a.download = report.fileName
    a.click()
    URL.revokeObjectURL(url)
    setReport(report)
  }

  return (
    <div className="modal-bg" onMouseDown={onClose}>
      <div className="modal" onMouseDown={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h3>CAD 내보내기</h3>
          <button className="icon-btn" onClick={onClose}>
            ✕
          </button>
        </div>

        <div className="modal-body">
          <div className="fld">
            <label>내보내기 방식</label>
            {PROFILES.map((p) => (
              <button
                key={p.id}
                className={`pick${profileId === p.id ? ' on' : ''}`}
                onClick={() => {
                  setProfileId(p.id)
                  setReport(null)
                }}
              >
                <b>
                  {p.name}
                  <i className={`role ${p.role}`}>{ROLE_LABEL[p.role]}</i>
                </b>
                <span>{p.desc}</span>
              </button>
            ))}
          </div>

          <div className="fld">
            <label>출력 축척 (문자·기호 크기 기준)</label>
            <div className="segrow">
              {SCALES.map((s) => (
                <button
                  key={s}
                  className={`segbtn${scale === s ? ' on' : ''}`}
                  onClick={() => {
                    setScale(s)
                    setReport(null)
                  }}
                >
                  1 : {s}
                </button>
              ))}
            </div>
          </div>

          {entities && entities.length > 0 && (
            <div className="fld">
              <label>내보낼 내용</label>
              <button
                className={`pick${useEdited ? ' on' : ''}`}
                onClick={() => {
                  setUseEdited(true)
                  setReport(null)
                }}
              >
                <b>작업 화면 편집본</b>
                <span>작업 모드에서 그리고 고친 객체 {entities.length}개를 그대로 내보낸다.</span>
              </button>
              <button
                className={`pick${!useEdited ? ' on' : ''}`}
                onClick={() => {
                  setUseEdited(false)
                  setReport(null)
                }}
              >
                <b>원본 도면 데이터</b>
                <span>편집 전 상태. 실 경계와 검수 표기를 다시 생성한다.</span>
              </button>
            </div>
          )}

          {report && (
            <div className="rep">
              <div className="rep-head">
                <b>{report.fileName}</b>
                <span>객체 {report.entities.toLocaleString()}개</span>
              </div>
              <table className="rep-table">
                <thead>
                  <tr>
                    <th>레이어</th>
                    <th>색</th>
                    <th>출처</th>
                    <th>내용</th>
                  </tr>
                </thead>
                <tbody>
                  {report.layers.map((l) => (
                    <tr key={l.name}>
                      <td className="mono">{l.name}</td>
                      <td className="mono">{l.color}</td>
                      <td>{l.source}</td>
                      <td>{l.desc}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <ul className="rep-notes">
                {report.notes.map((n, i) => (
                  <li key={i}>{n}</li>
                ))}
              </ul>
            </div>
          )}
        </div>

        <div className="modal-foot">
          <span className="modal-hint">
            DXF R12 · 밀리미터 · 모델공간 1:1
          </span>
          <button className="btn btn-quiet" onClick={onClose}>
            닫기
          </button>
          <button className="btn btn-primary" onClick={run}>
            DXF 내려받기
          </button>
        </div>
      </div>
    </div>
  )
}
